import { MOCK_ACCOUNT_STATUS, MOCK_ACCOUNTS } from "./auth-fixtures";
import { findPermissionsByRoles } from "./permissions-fixtures";
import { MOCK_PROPERTIES } from "./properties-fixtures";
import { buildInitialUsers } from "./users-fixtures";
import { USER_STATUS } from "../../users/user-status";
import {
  CHANNEL_KIND,
  CONVERSATION_TYPE,
  HISTORY_ACTION,
  PARTICIPANT_ROLE,
} from "../../chat/chat-types";

// Dados do Serviço de Chat no modo mock (SPEC-022), no formato do contrato de
// Chat. O mock monta a cópia mutável a partir de `buildInitialChatState`.
//
// Colegas: as contas de teste ativas do login e os colaboradores ativos e
// inativos das fixtures de Usuários, com o cargo e a propriedade da lotação.
// Os demais (convites, autocadastro pendente) não existem para o Chat, como no
// contrato: só `active` e `inactive` chegam por `syncChatMember`.
//
// Conversas de exemplo, vistas por `admin@sura.test`: o canal geral, o canal da
// propriedade dele, duas conversas 1 pra 1 (uma com colega inativo, só
// leitura), um grupo de que é dono, um grupo de outro dono e um canal manual.
//
// Mensagens de exemplo (SPEC-024): a conversa 1 pra 1 com Carlos e o grupo de
// Manaus chegam com mensagem não lida para `admin@sura.test`; o canal geral
// fica sem mensagens, para mostrar a conversa vazia.
//
// Solicitações e perfil restrito (SPEC-023): `admin@sura.test` tem as duas
// permissões do perfil restrito, como todo `admin` (ADR-045), e recebe
// solicitações pendentes de Marina (Sede) e Beatriz (hotel), uma de Bruno, que
// está inativo, e uma arquivada de Larissa (hotel). Camila, do RH, e a conta
// `rh@sura.test` têm perfil restrito, sem a permissão de contato.

const FIXTURE_NOW = Date.now();
const MINUTE = 60 * 1000;

function minutesAgo(minutes) {
  return new Date(FIXTURE_NOW - minutes * MINUTE).toISOString();
}

function accountIdOf(email) {
  return MOCK_ACCOUNTS.find((account) => account.email === email)?.id;
}

export const MOCK_CHAT_ACCOUNT_IDS = Object.freeze({
  admin: accountIdOf("admin@sura.test"),
  hr: accountIdOf("rh@sura.test"),
  manager: accountIdOf("gestor@sura.test"),
  sectorManager: accountIdOf("gestor-setor@sura.test"),
});

const propertyById = new Map(MOCK_PROPERTIES.map((property) => [property.id, property]));

/** `PropertyType` da propriedade (`headquarters` ou `hotel`), para o filtro de Solicitações. */
export function propertyTypeOf(propertyId) {
  return propertyById.get(propertyId)?.type;
}

const CHAT_PERMISSION_PREFIX = "chat.";

// Permissões do Chat dos colaboradores das fixtures de Usuários, que não têm
// papel no mock (SPEC-023).
const USER_CHAT_PERMISSIONS = Object.freeze({
  // Camila Barbosa, do RH, lotada na Sede: perfil restrito.
  "user-11": Object.freeze(["chat.restrictedProfile.apply"]),
});

/** `NamedRef` da propriedade da lotação, para o `ChatProfile`. */
export function namedPropertyOf(propertyId) {
  const property = propertyById.get(propertyId);

  return property ? { id: property.id, name: property.name } : undefined;
}

// Nome, cargo e propriedade das contas de teste. Os nomes são os de
// `invitation.invitedBy` nas fixtures de Usuários.
const ACCOUNT_PROFILES = Object.freeze({
  "admin@sura.test": ["Administrador SURA", "Analista de Sistemas", "property-1"],
  "rh@sura.test": ["Recursos Humanos", "Analista de RH", "property-1"],
  "gestor@sura.test": ["Gestor Manaus", "Supervisor de Recepção", "property-4"],
  "gestor-setor@sura.test": ["Gestora Financeiro", "Gerente Financeiro", "property-1"],
});

function slugOf(name) {
  return String(name)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

function accountMember(account) {
  const [name, jobTitleName, propertyId] = ACCOUNT_PROFILES[account.email] ?? [
    `Conta de teste ${account.email.split("@")[0]}`,
    undefined,
    "property-1",
  ];

  return {
    id: account.id,
    name,
    status: account.status === MOCK_ACCOUNT_STATUS.ACTIVE ? "active" : "inactive",
    propertyId: account.status === MOCK_ACCOUNT_STATUS.ACTIVE ? propertyId : null,
    jobTitle: jobTitleName ? { id: `job-title-${slugOf(jobTitleName)}`, name: jobTitleName } : undefined,
    // Só o mock usa os papéis: mostram quem publica no canal geral na lista de
    // participantes.
    roles: [...account.roles],
    // Os códigos `chat.*` do papel, como `chatPermissions` do diretório (SPEC-023).
    chatPermissions: findPermissionsByRoles(account.roles).filter((code) =>
      code.startsWith(CHAT_PERMISSION_PREFIX),
    ),
  };
}

function userMember(user) {
  return {
    id: user.id,
    name: user.name,
    status: user.status === USER_STATUS.ACTIVE ? "active" : "inactive",
    propertyId: user.officialLink?.property?.id ?? null,
    jobTitle: user.officialLink?.jobTitle
      ? { id: user.officialLink.jobTitle.id, name: user.officialLink.jobTitle.name }
      : undefined,
    chatPermissions: [...(USER_CHAT_PERMISSIONS[user.id] ?? [])],
  };
}

/**
 * Colaboradores que o Chat conhece: `{ id, name, status, propertyId, jobTitle,
 * roles, chatPermissions }`; `roles` só nas contas de teste.
 * `status` é `active` ou `inactive`; a propriedade é a da lotação vigente.
 */
export function buildInitialChatMembers() {
  const fromUsers = buildInitialUsers()
    .filter((user) => user.status === USER_STATUS.ACTIVE || user.status === USER_STATUS.INACTIVE)
    .map(userMember);

  return [...MOCK_ACCOUNTS.map(accountMember), ...fromUsers];
}

/** `PropertyRef` do canal da propriedade, com a situação lida das fixtures. */
export function chatPropertyOf(propertyId) {
  const property = propertyById.get(propertyId);
  if (!property) return { id: propertyId };

  return {
    id: property.id,
    name: property.name,
    status: property.status === "inactive" ? "inactive" : "active",
  };
}

// Identificadores fixos das conversas de exemplo.
export const MOCK_CHAT_CONVERSATION_IDS = Object.freeze({
  general: "conv-geral",
  direct: "conv-direct-carlos",
  directInactive: "conv-direct-joao",
  group: "conv-group-turno",
  otherOwnerGroup: "conv-group-manaus",
  manualChannel: "conv-channel-gerentes",
  // SPEC-023: solicitações recebidas por `admin@sura.test`.
  requestHeadquarters: "conv-request-marina",
  requestHotel: "conv-request-beatriz",
  requestInactive: "conv-request-bruno",
  requestArchived: "conv-request-larissa",
});

/** Identificador do canal de uma propriedade no mock. */
export function propertyChannelIdOf(propertyId) {
  return `conv-property-${propertyId}`;
}

// Colegas usados nas conversas de exemplo (fixtures de Usuários).
const CARLOS = "user-2"; // Carlos Menezes, ativo, Hotel Manaus
const FERNANDA = "user-3"; // Fernanda Lima, ativa, Hotel Manaus
const JOAO = "user-4"; // João Pereira, inativo
const RAFAEL = "user-6"; // Rafael Costa, ativo, Hotel Manaus
// Remetentes das solicitações de exemplo (SPEC-023).
const MARINA = "user-1"; // Marina Souza, ativa, Sede Curitiba
const BEATRIZ = "user-7"; // Beatriz Rocha, ativa, hotel
const LARISSA = "user-9"; // Larissa Gomes, ativa, hotel
const BRUNO = "user-20"; // Bruno Mendes, inativo

/**
 * Estado inicial: `{ conversations, participants, history }`. As participações
 * nos canais automáticos são criadas pelo mock, a partir da lotação de cada
 * colaborador ativo (ADR-042).
 */
export function buildInitialChatConversations() {
  const ids = MOCK_CHAT_CONVERSATION_IDS;
  const { admin, hr, manager, sectorManager } = MOCK_CHAT_ACCOUNT_IDS;

  const conversations = [
    {
      id: ids.general,
      type: CONVERSATION_TYPE.CHANNEL,
      channelKind: CHANNEL_KIND.GENERAL,
      createdAt: minutesAgo(60 * 24 * 90),
      lastActivityAt: minutesAgo(15),
    },
    {
      id: ids.direct,
      type: CONVERSATION_TYPE.DIRECT,
      createdBy: admin,
      createdAt: minutesAgo(60 * 24 * 3),
      lastActivityAt: minutesAgo(40),
      lastMessageAt: minutesAgo(40),
    },
    {
      id: ids.directInactive,
      type: CONVERSATION_TYPE.DIRECT,
      createdBy: JOAO,
      createdAt: minutesAgo(60 * 24 * 60),
      lastActivityAt: minutesAgo(60 * 24 * 30),
      lastMessageAt: minutesAgo(60 * 24 * 30),
    },
    {
      id: ids.group,
      type: CONVERSATION_TYPE.GROUP,
      name: "Turno da noite",
      createdBy: admin,
      createdAt: minutesAgo(60 * 24 * 7),
      lastActivityAt: minutesAgo(90),
    },
    {
      id: ids.otherOwnerGroup,
      type: CONVERSATION_TYPE.GROUP,
      name: "Equipe de Manaus",
      createdBy: manager,
      createdAt: minutesAgo(60 * 24 * 5),
      lastActivityAt: minutesAgo(60 * 5),
    },
    {
      id: ids.manualChannel,
      type: CONVERSATION_TYPE.CHANNEL,
      channelKind: CHANNEL_KIND.MANUAL,
      name: "Gerentes regionais",
      createdBy: admin,
      createdAt: minutesAgo(60 * 24 * 10),
      lastActivityAt: minutesAgo(60 * 2),
    },
    ...[
      [ids.requestHeadquarters, MARINA, 25],
      [ids.requestHotel, BEATRIZ, 50],
      [ids.requestInactive, BRUNO, 60 * 24 * 2],
      [ids.requestArchived, LARISSA, 60 * 6],
    ].map(([id, sender, sentMinutesAgo]) => ({
      id,
      type: CONVERSATION_TYPE.DIRECT,
      createdBy: sender,
      createdAt: minutesAgo(sentMinutesAgo + 1),
      lastActivityAt: minutesAgo(sentMinutesAgo),
      lastMessageAt: minutesAgo(sentMinutesAgo),
    })),
  ];

  // Na conversa 1 pra 1, `requestStatus` é o estado da conversa para o
  // participante (SPEC-023): `accepted`, `pending`, `archived` ou `deleted`.
  // Nos grupos e canais, nulo.
  const period = (
    conversationId,
    userId,
    role,
    joinedMinutesAgo,
    canPublish = false,
    request = {},
  ) => ({
    conversationId,
    userId,
    role,
    canPublish,
    joinedAt: minutesAgo(joinedMinutesAgo),
    leftAt: null,
    requestStatus: request.status ?? null,
    requestFirstSeq: request.firstSeq ?? null,
    continuationAuthorizedAt: request.authorizedAt ?? null,
  });
  const ACCEPTED = { status: "accepted" };
  const pendingRequest = { status: "pending", firstSeq: 1 };
  const { OWNER, MEMBER } = PARTICIPANT_ROLE;

  const participants = [
    // O `admin` tem perfil restrito e já escreveu a Carlos: a continuação está
    // autorizada, e Carlos continua escrevendo (pesquisa da SPEC-023, R8).
    period(ids.direct, admin, MEMBER, 60 * 24 * 3, false, {
      ...ACCEPTED,
      authorizedAt: minutesAgo(120),
    }),
    period(ids.direct, CARLOS, MEMBER, 60 * 24 * 3, false, ACCEPTED),
    period(ids.directInactive, JOAO, MEMBER, 60 * 24 * 60, false, ACCEPTED),
    period(ids.directInactive, admin, MEMBER, 60 * 24 * 60, false, ACCEPTED),
    period(ids.requestHeadquarters, MARINA, MEMBER, 26, false, ACCEPTED),
    period(ids.requestHeadquarters, admin, MEMBER, 26, false, pendingRequest),
    period(ids.requestHotel, BEATRIZ, MEMBER, 51, false, ACCEPTED),
    period(ids.requestHotel, admin, MEMBER, 51, false, pendingRequest),
    period(ids.requestInactive, BRUNO, MEMBER, 60 * 24 * 2 + 1, false, ACCEPTED),
    period(ids.requestInactive, admin, MEMBER, 60 * 24 * 2 + 1, false, pendingRequest),
    period(ids.requestArchived, LARISSA, MEMBER, 60 * 6 + 1, false, ACCEPTED),
    period(ids.requestArchived, admin, MEMBER, 60 * 6 + 1, false, {
      status: "archived",
      firstSeq: 1,
    }),
    period(ids.group, admin, OWNER, 60 * 24 * 7),
    period(ids.group, CARLOS, MEMBER, 60 * 24 * 7),
    period(ids.group, FERNANDA, MEMBER, 60 * 24 * 7),
    period(ids.group, manager, MEMBER, 60 * 24 * 6),
    period(ids.otherOwnerGroup, manager, OWNER, 60 * 24 * 5),
    period(ids.otherOwnerGroup, admin, MEMBER, 60 * 24 * 5),
    period(ids.otherOwnerGroup, RAFAEL, MEMBER, 60 * 24 * 5),
    period(ids.manualChannel, admin, OWNER, 60 * 24 * 10, true),
    period(ids.manualChannel, hr, MEMBER, 60 * 24 * 10, true),
    period(ids.manualChannel, manager, MEMBER, 60 * 24 * 10),
    period(ids.manualChannel, sectorManager, MEMBER, 60 * 24 * 10),
  ];

  const historyItem = (id, conversationId, action, occurredMinutesAgo, extra = {}) => ({
    id,
    conversationId,
    action,
    occurredAt: minutesAgo(occurredMinutesAgo),
    actorId: extra.actorId ?? null,
    subjectId: extra.subjectId ?? null,
    reason: extra.reason ?? null,
  });

  const history = [
    historyItem("hist-group-1", ids.group, HISTORY_ACTION.CONVERSATION_CREATED, 60 * 24 * 7, {
      actorId: admin,
    }),
    historyItem("hist-group-2", ids.group, HISTORY_ACTION.PARTICIPANT_ADDED, 60 * 24 * 6, {
      actorId: admin,
      subjectId: manager,
    }),
    historyItem("hist-manaus-1", ids.otherOwnerGroup, HISTORY_ACTION.CONVERSATION_CREATED, 60 * 24 * 5, {
      actorId: manager,
    }),
    historyItem("hist-channel-1", ids.manualChannel, HISTORY_ACTION.CONVERSATION_CREATED, 60 * 24 * 10, {
      actorId: admin,
    }),
    historyItem("hist-channel-2", ids.manualChannel, HISTORY_ACTION.PUBLISHER_GRANTED, 60 * 24 * 10, {
      actorId: admin,
      subjectId: hr,
    }),
  ];

  return { conversations, participants, history };
}

/**
 * Mensagens de exemplo (SPEC-024): `{ messages, readMarks }`.
 *
 * `messages`: `{ id, conversationId, authorId, body, createdAt }`, na ordem em
 * que foram gravadas; o mock numera `seq` por conversa nessa ordem.
 * `readMarks`: `{ conversationId, userId, lastReadSeq }` de quem não leu tudo;
 * os demais participantes começam com a conversa lida.
 */
export function buildInitialChatMessages() {
  const ids = MOCK_CHAT_CONVERSATION_IDS;
  const { admin, manager } = MOCK_CHAT_ACCOUNT_IDS;
  const message = (id, conversationId, authorId, body, sentMinutesAgo) => ({
    id,
    conversationId,
    authorId,
    body,
    createdAt: minutesAgo(sentMinutesAgo),
  });

  const messages = [
    message("msg-direct-1", ids.direct, admin, "Bom dia, Carlos! Tudo certo para amanhã?", 120),
    message("msg-direct-2", ids.direct, CARLOS, "Bom dia! Tudo sim 😊", 110),
    message("msg-direct-3", ids.direct, CARLOS, "Pode me mandar a escala de amanhã?", 40),
    message(
      "msg-joao-1",
      ids.directInactive,
      JOAO,
      "Obrigado pela ajuda com o check-in!",
      60 * 24 * 30,
    ),
    message(
      "msg-group-1",
      ids.group,
      CARLOS,
      "Pessoal, o hóspede do 304 pediu late checkout.",
      100,
    ),
    message("msg-group-2", ids.group, admin, "Pode liberar até as 14h.", 95),
    message("msg-group-3", ids.group, FERNANDA, "Anotado ✅", 90),
    message(
      "msg-manaus-1",
      ids.otherOwnerGroup,
      manager,
      "Reunião da equipe amanhã às 9h.\nTragam a escala da semana.",
      60 * 5,
    ),
    // SPEC-032: os seis formatos, como o colaborador os digita (CHAT 32.01).
    message(
      "msg-manaus-2",
      ids.otherOwnerGroup,
      manager,
      "Lembretes da semana:\n- **uniforme** completo\n- _crachá_ visível\n- ~~folga na sexta~~ plantão na sexta\n1. conferir o `ramal 204`\n2. ler o manual em www.sura.test/manual",
      60 * 4 + 50,
    ),
    message(
      "msg-manaus-3",
      ids.otherOwnerGroup,
      RAFAEL,
      "**Combinado!** Já li o [manual](https://www.sura.test/manual).",
      60 * 4 + 40,
    ),
    message("msg-channel-1", ids.manualChannel, admin, "Fechamento do mês na sexta.", 60 * 2),
    // Solicitações (SPEC-023): a primeira mensagem de cada uma é o `excerpt`.
    message(
      "msg-request-marina-1",
      ids.requestHeadquarters,
      MARINA,
      "Olá! Preciso tirar uma dúvida sobre o fechamento da folha deste mês, pode me ajudar?",
      25,
    ),
    message(
      "msg-request-beatriz-1",
      ids.requestHotel,
      BEATRIZ,
      "Bom dia! Podemos conversar sobre a escala da recepção?",
      50,
    ),
    message(
      "msg-request-bruno-1",
      ids.requestInactive,
      BRUNO,
      "Oi, gostaria de saber sobre o meu último holerite.",
      60 * 24 * 2,
    ),
    message(
      "msg-request-larissa-1",
      ids.requestArchived,
      LARISSA,
      "Olá, tudo bem? Tenho uma sugestão para a governança.",
      60 * 6,
    ),
  ];

  const readMarks = [
    { conversationId: ids.direct, userId: admin, lastReadSeq: 2 },
    { conversationId: ids.otherOwnerGroup, userId: admin, lastReadSeq: 0 },
  ];

  return { messages, readMarks };
}
