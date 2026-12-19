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
  // SPEC-025 (CHAT 25.09): o `admin` escreveu a Mariana Dias, que ainda não aceitou.
  directAwaitingAcceptance: "conv-direct-mariana",
  group: "conv-group-turno",
  otherOwnerGroup: "conv-group-manaus",
  manualChannel: "conv-channel-gerentes",
  // SPEC-023: solicitações recebidas por `admin@sura.test`.
  requestHeadquarters: "conv-request-marina",
  requestHotel: "conv-request-beatriz",
  requestInactive: "conv-request-bruno",
  requestArchived: "conv-request-larissa",
  // SPEC-026: conversas de que `gestor-setor@sura.test` não participa mais.
  formerLeftGroup: "conv-group-eventos",
  formerRemovedGroup: "conv-group-feriados",
});

// SPEC-026 (T013): a pessoa fixa de teste do histórico por períodos,
// `gestor-setor@sura.test`, lotada hoje na Sede Curitiba (`property-1`). Ela
// já participou de quatro conversas e não participa mais:
// - `formerLeftGroup`: dois períodos, o primeiro encerrado por remoção e o
//   segundo por saída, com mensagens no intervalo entre eles e depois da saída,
//   que ela não vê; o segundo período tem mensagens bastante para carregar as
//   antigas em mais de um trecho de 50;
// - `formerRemovedGroup`: um período encerrado por remoção;
// - `oldPropertyId`: o canal da propriedade antiga, deixado na transferência
//   para a Sede Curitiba, com mensagem de antes da entrada e de depois da saída;
// - `inactivePropertyId`: o canal de uma propriedade inativada (Goiânia),
//   deixado numa transferência anterior, com o aviso `propertyInactivated`.
export const MOCK_CHAT_HISTORY_FIXTURE = Object.freeze({
  oldPropertyId: "property-2",
  inactivePropertyId: "property-17",
  // Mensagens do segundo período de `formerLeftGroup`.
  formerLeftGroupLongPeriodMessages: 60,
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
// Colega que ainda não aceitou a conversa do `admin` (SPEC-025, CHAT 25.09).
const MARIANA = "user-23"; // Mariana Dias, ativa, hotel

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
      id: ids.directAwaitingAcceptance,
      type: CONVERSATION_TYPE.DIRECT,
      createdBy: admin,
      createdAt: minutesAgo(35),
      lastActivityAt: minutesAgo(29),
      lastMessageAt: minutesAgo(29),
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
    ...buildFormerConversations(),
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
    // SPEC-025 (CHAT 25.09): Mariana abriu sem aceitar; o `admin` vê só
    // "entregue" e o aviso de que a leitura aparece depois do aceite.
    period(ids.directAwaitingAcceptance, admin, MEMBER, 35, false, {
      ...ACCEPTED,
      authorizedAt: minutesAgo(30),
    }),
    period(ids.directAwaitingAcceptance, MARIANA, MEMBER, 35, false, pendingRequest),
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
    ...buildFormerPeriods(period),
  ];

  const historyItem = (id, conversationId, action, occurredMinutesAgo, extra = {}) => ({
    id,
    conversationId,
    action,
    occurredAt: minutesAgo(occurredMinutesAgo),
    actorId: extra.actorId ?? null,
    subjectId: extra.subjectId ?? null,
    reason: extra.reason ?? null,
    ...(extra.toPropertyId ? { toPropertyId: extra.toPropertyId } : {}),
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
    ...buildFormerHistory(historyItem),
  ];

  return { conversations, participants, history };
}

// --- SPEC-026: conversas de que a pessoa fixa de teste não participa mais ------

const DAY = 60 * 24;

function buildFormerConversations() {
  const ids = MOCK_CHAT_CONVERSATION_IDS;
  const { oldPropertyId, inactivePropertyId } = MOCK_CHAT_HISTORY_FIXTURE;
  const propertyChannel = (propertyId, createdDaysAgo) => ({
    id: propertyChannelIdOf(propertyId),
    type: CONVERSATION_TYPE.CHANNEL,
    channelKind: CHANNEL_KIND.PROPERTY,
    propertyId,
    createdAt: minutesAgo(createdDaysAgo * DAY),
    lastActivityAt: minutesAgo(createdDaysAgo * DAY),
  });

  return [
    {
      id: ids.formerLeftGroup,
      type: CONVERSATION_TYPE.GROUP,
      name: "Comissão de eventos",
      createdBy: RAFAEL,
      createdAt: minutesAgo(10 * DAY),
      lastActivityAt: minutesAgo(10 * DAY),
    },
    {
      id: ids.formerRemovedGroup,
      type: CONVERSATION_TYPE.GROUP,
      name: "Escala de feriados",
      createdBy: FERNANDA,
      createdAt: minutesAgo(4 * DAY),
      lastActivityAt: minutesAgo(4 * DAY),
    },
    propertyChannel(oldPropertyId, 120),
    propertyChannel(inactivePropertyId, 120),
  ];
}

/**
 * Períodos da pessoa fixa de teste e dos donos dos grupos. `leftReason` é o
 * `left_reason` do período (SPEC-022): `left`, `removed`, `transferred` ou
 * `inactivated` (o de João, inativado, no grupo de que a pessoa fixa foi
 * removida).
 */
function buildFormerPeriods(period) {
  const ids = MOCK_CHAT_CONVERSATION_IDS;
  const { sectorManager } = MOCK_CHAT_ACCOUNT_IDS;
  const { oldPropertyId, inactivePropertyId } = MOCK_CHAT_HISTORY_FIXTURE;
  const { OWNER, MEMBER } = PARTICIPANT_ROLE;
  const closed = (base, leftDaysAgo, leftReason) => ({
    ...base,
    leftAt: minutesAgo(leftDaysAgo * DAY),
    leftReason,
  });

  return [
    period(ids.formerLeftGroup, RAFAEL, OWNER, 10 * DAY),
    period(ids.formerLeftGroup, CARLOS, MEMBER, 10 * DAY),
    closed(period(ids.formerLeftGroup, sectorManager, MEMBER, 10 * DAY), 8, "removed"),
    closed(period(ids.formerLeftGroup, sectorManager, MEMBER, 6 * DAY), 2, "left"),
    period(ids.formerRemovedGroup, FERNANDA, OWNER, 4 * DAY),
    closed(period(ids.formerRemovedGroup, sectorManager, MEMBER, 4 * DAY), 1, "removed"),
    closed(period(ids.formerRemovedGroup, JOAO, MEMBER, 4 * DAY), 3, "inactivated"),
    closed(
      period(propertyChannelIdOf(inactivePropertyId), sectorManager, MEMBER, 120 * DAY),
      60,
      "transferred",
    ),
    closed(
      period(propertyChannelIdOf(oldPropertyId), sectorManager, MEMBER, 60 * DAY),
      20,
      "transferred",
    ),
  ];
}

function buildFormerHistory(historyItem) {
  const ids = MOCK_CHAT_CONVERSATION_IDS;
  const { sectorManager } = MOCK_CHAT_ACCOUNT_IDS;
  const { oldPropertyId, inactivePropertyId } = MOCK_CHAT_HISTORY_FIXTURE;
  const left = ids.formerLeftGroup;
  const removed = ids.formerRemovedGroup;

  return [
    historyItem("hist-eventos-1", left, HISTORY_ACTION.CONVERSATION_CREATED, 10 * DAY, {
      actorId: RAFAEL,
    }),
    historyItem("hist-eventos-2", left, HISTORY_ACTION.PARTICIPANT_REMOVED, 8 * DAY, {
      actorId: RAFAEL,
      subjectId: sectorManager,
    }),
    historyItem("hist-eventos-3", left, HISTORY_ACTION.PARTICIPANT_ADDED, 6 * DAY, {
      actorId: RAFAEL,
      subjectId: sectorManager,
    }),
    historyItem("hist-eventos-4", left, HISTORY_ACTION.PARTICIPANT_LEFT, 2 * DAY, {
      subjectId: sectorManager,
    }),
    historyItem("hist-feriados-1", removed, HISTORY_ACTION.CONVERSATION_CREATED, 4 * DAY, {
      actorId: FERNANDA,
    }),
    historyItem("hist-feriados-2", removed, HISTORY_ACTION.PARTICIPANT_REMOVED, 1 * DAY, {
      actorId: FERNANDA,
      subjectId: sectorManager,
    }),
    historyItem(
      "hist-goiania-1",
      propertyChannelIdOf(inactivePropertyId),
      HISTORY_ACTION.PARTICIPANT_DEPARTED,
      60 * DAY,
      { subjectId: sectorManager, reason: "transfer", toPropertyId: oldPropertyId },
    ),
    historyItem(
      "hist-goiania-2",
      propertyChannelIdOf(inactivePropertyId),
      HISTORY_ACTION.PROPERTY_INACTIVATED,
      45 * DAY,
    ),
    historyItem(
      "hist-sao-paulo-1",
      propertyChannelIdOf(oldPropertyId),
      HISTORY_ACTION.PARTICIPANT_DEPARTED,
      20 * DAY,
      { subjectId: sectorManager, reason: "transfer", toPropertyId: "property-1" },
    ),
  ];
}

function buildFormerMessages(message) {
  const ids = MOCK_CHAT_CONVERSATION_IDS;
  const { sectorManager } = MOCK_CHAT_ACCOUNT_IDS;
  const { oldPropertyId, inactivePropertyId, formerLeftGroupLongPeriodMessages } =
    MOCK_CHAT_HISTORY_FIXTURE;
  const left = ids.formerLeftGroup;
  const removed = ids.formerRemovedGroup;
  const oldChannel = propertyChannelIdOf(oldPropertyId);
  const inactiveChannel = propertyChannelIdOf(inactivePropertyId);

  // Segundo período de `formerLeftGroup`: de 5,9 a 2,1 dias atrás.
  const longPeriod = Array.from({ length: formerLeftGroupLongPeriodMessages }, (_, index) =>
    message(
      `msg-eventos-p2-${index + 1}`,
      left,
      index % 2 === 0 ? RAFAEL : sectorManager,
      `Planejamento da festa, item ${index + 1}.`,
      Math.round((5.9 - (index * 3.8) / formerLeftGroupLongPeriodMessages) * DAY),
    ),
  );

  return [
    message("msg-goiania-1", inactiveChannel, sectorManager, "Bom dia, equipe de Goiânia!", 100 * DAY),
    message("msg-goiania-2", inactiveChannel, CARLOS, "Bom dia! Escala da semana no mural.", 90 * DAY),
    message("msg-sao-paulo-1", oldChannel, CARLOS, "Treinamento da recepção na quinta.", 70 * DAY),
    message("msg-sao-paulo-2", oldChannel, sectorManager, "Cheguei hoje, prazer, equipe!", 50 * DAY),
    message("msg-sao-paulo-3", oldChannel, CARLOS, "Bem-vinda! A reunião é às 10h.", 30 * DAY),
    message("msg-sao-paulo-4", oldChannel, CARLOS, "Nova escala publicada.", 10 * DAY),
    message("msg-eventos-1", left, RAFAEL, "Vamos organizar a festa de fim de ano.", 9.5 * DAY),
    message("msg-eventos-2", left, sectorManager, "Posso cuidar da decoração.", 9 * DAY),
    message("msg-eventos-3", left, CARLOS, "Fico com o som.", 8.5 * DAY),
    message("msg-eventos-4", left, RAFAEL, "Orçamento aprovado pela diretoria.", 7 * DAY),
    message("msg-eventos-5", left, CARLOS, "Local reservado.", 7 * DAY - 60),
    ...longPeriod,
    message("msg-eventos-6", left, RAFAEL, "Convites enviados.", 1 * DAY),
    message("msg-eventos-7", left, CARLOS, "Confirmados 80 convidados.", 1 * DAY - 60),
    message("msg-feriados-1", removed, FERNANDA, "Quem pode trabalhar no feriado?", 3 * DAY),
    message("msg-feriados-2", removed, sectorManager, "Posso no dia 25.", 2 * DAY),
    message("msg-feriados-3", removed, FERNANDA, "Combinado, obrigada.", 1.5 * DAY),
    message("msg-feriados-4", removed, FERNANDA, "Escala fechada.", 0.5 * DAY),
  ];
}

/**
 * Mensagens de exemplo (SPEC-024): `{ messages, readMarks }`.
 *
 * `messages`: `{ id, conversationId, authorId, body, createdAt }`, na ordem em
 * que foram gravadas; o mock numera `seq` por conversa nessa ordem.
 * `readMarks`: `{ conversationId, userId, lastReadSeq }` de quem não leu tudo;
 * os demais participantes começam com a conversa lida.
 */
/**
 * Silêncios de exemplo (SPEC-028, T002; CHAT 28.01): o `admin` silenciou o
 * canal geral para sempre, e a linha dele mostra o sino cortado. O canal geral
 * segue sem mensagens (SPEC-024), por isso sem número cinza.
 * `{ conversationId, userId, duration }`, com `duration` do `MuteDuration`.
 */
export function buildInitialChatMutes() {
  return [
    {
      conversationId: MOCK_CHAT_CONVERSATION_IDS.general,
      userId: MOCK_CHAT_ACCOUNT_IDS.admin,
      duration: "always",
    },
  ];
}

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
      "msg-mariana-1",
      ids.directAwaitingAcceptance,
      admin,
      "Olá, Mariana! Sou gerente do Hotel Batel.",
      30,
    ),
    message(
      "msg-mariana-2",
      ids.directAwaitingAcceptance,
      admin,
      "Preciso alinhar a contratação de dois recepcionistas.",
      29,
    ),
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
    ...buildFormerMessages(message),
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
