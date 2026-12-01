import { CHANNEL_KIND, CONVERSATION_TYPE } from "@/services/chat/chat-types";

// Modelo de apresentação das conversas (SPEC-022, história 2): como cada tipo
// de conversa aparece na lista e na tela da conversa, e o que a tela mostra a
// partir de `viewer` e `readOnly`.
//
// O aplicativo só decide o que mostrar: quem publica, quem participa e quando a
// conversa fica só leitura são regras do Serviço de Chat (constituição,
// princípio VIII). Nada aqui é guardado no aparelho (DEC-017 q4).

/** Tipo de conversa como o colaborador o reconhece na lista. */
export const CONVERSATION_KIND = Object.freeze({
  GENERAL_CHANNEL: "general-channel",
  PROPERTY_CHANNEL: "property-channel",
  MANUAL_CHANNEL: "manual-channel",
  DIRECT: "direct",
  GROUP: "group",
});

const KIND_PRESENTATION = Object.freeze({
  [CONVERSATION_KIND.GENERAL_CHANNEL]: { typeLabel: "Canal geral", icon: "megaphone" },
  [CONVERSATION_KIND.PROPERTY_CHANNEL]: { typeLabel: "Canal da propriedade", icon: "building" },
  [CONVERSATION_KIND.MANUAL_CHANNEL]: { typeLabel: "Canal", icon: "hash" },
  [CONVERSATION_KIND.DIRECT]: { typeLabel: "Conversa 1 pra 1", icon: "chat" },
  [CONVERSATION_KIND.GROUP]: { typeLabel: "Grupo", icon: "users" },
});

/** Sufixo do colega inativado (DEC-007 q2). */
export const INACTIVE_SUFFIX = "(inativo)";

/** Tipo de conversa a partir de `type` e `channelKind` do contrato. */
export function conversationKindOf(conversation) {
  if (conversation?.type === CONVERSATION_TYPE.DIRECT) return CONVERSATION_KIND.DIRECT;
  if (conversation?.type === CONVERSATION_TYPE.GROUP) return CONVERSATION_KIND.GROUP;

  if (conversation?.channelKind === CHANNEL_KIND.GENERAL) return CONVERSATION_KIND.GENERAL_CHANNEL;
  if (conversation?.channelKind === CHANNEL_KIND.PROPERTY) return CONVERSATION_KIND.PROPERTY_CHANNEL;

  return CONVERSATION_KIND.MANUAL_CHANNEL;
}

/** Nome do colega, com "(inativo)" quando o cadastro foi inativado. */
export function counterpartNameOf(counterpart) {
  const name = counterpart?.name?.trim() || "Colega";

  return counterpart?.status === "inactive" ? `${name} ${INACTIVE_SUFFIX}` : name;
}

function titleOf(conversation, kind) {
  switch (kind) {
    case CONVERSATION_KIND.GENERAL_CHANNEL:
      return "Canal geral";
    case CONVERSATION_KIND.PROPERTY_CHANNEL:
      // O nome some quando Estrutura Organizacional não responde (`PropertyRef`).
      return conversation.property?.name?.trim() || "Canal da propriedade";
    case CONVERSATION_KIND.DIRECT:
      return counterpartNameOf(conversation.counterpart);
    default:
      return conversation.name?.trim() || KIND_PRESENTATION[kind].typeLabel;
  }
}

/** Cargo e propriedade do colega, nunca telefone nem e-mail (DEC-003 q3). */
function counterpartDetailOf(counterpart) {
  return [counterpart?.jobTitle?.name, counterpart?.property?.name].filter(Boolean).join(" • ");
}

/**
 * O que a busca de colegas mostra de um `ChatProfile` (cenário 1.1): o nome,
 * com "(inativo)" quando for o caso, o cargo e a propriedade e a foto. Lê só
 * esses campos: telefone e e-mail nunca aparecem, mesmo que viessem na
 * resposta (DEC-003 q3).
 */
export function describeColleague(profile) {
  return {
    name: counterpartNameOf(profile),
    detail: counterpartDetailOf(profile),
    avatar: { name: profile?.name ?? "", uri: profile?.photoUrl },
  };
}

/** Texto do leitor de tela da linha do colega: nome, cargo e propriedade. */
export function colleagueAccessibilityLabel(profile) {
  const { name, detail } = describeColleague(profile);

  return [name, detail].filter(Boolean).join(", ");
}

/**
 * O que a linha da lista e o cabeçalho da conversa mostram:
 * `{ kind, title, typeLabel, icon, detail, avatar }`.
 *
 * `avatar` só existe na conversa 1 pra 1: `{ name, uri }` do colega. Os demais
 * tipos mostram o ícone do tipo.
 */
export function describeConversation(conversation) {
  const kind = conversationKindOf(conversation);
  const { typeLabel, icon } = KIND_PRESENTATION[kind];
  const isDirect = kind === CONVERSATION_KIND.DIRECT;

  return {
    kind,
    title: titleOf(conversation, kind),
    typeLabel,
    icon,
    detail: isDirect ? counterpartDetailOf(conversation.counterpart) : "",
    avatar: isDirect
      ? { name: conversation.counterpart?.name ?? "", uri: conversation.counterpart?.photoUrl }
      : null,
  };
}

/** Texto do leitor de tela da linha: nome, tipo e, se houver, só leitura. */
export function conversationAccessibilityLabel(conversation) {
  const { title, typeLabel } = describeConversation(conversation);

  return [title, typeLabel, conversation?.readOnly ? "só leitura" : null].filter(Boolean).join(", ");
}

/**
 * Quantidade de participantes no cabeçalho da conversa. A conversa 1 pra 1
 * mostra o cargo e a propriedade do colega no lugar.
 */
export function participantsLabelOf(conversation) {
  const count = conversation?.participantsCount;
  if (typeof count !== "number") return "";

  return count === 1 ? "1 participante" : `${count} participantes`;
}

/**
 * Aviso da conversa só leitura (`readOnly`): colega inativo (DEC-007 q2) ou
 * canal de propriedade inativada. `null` quando a conversa aceita mensagens.
 */
export function readOnlyNoticeOf(conversation) {
  if (!conversation?.readOnly) return null;

  const kind = conversationKindOf(conversation);

  if (kind === CONVERSATION_KIND.DIRECT) {
    return {
      title: "Conversa só leitura",
      description: "Este colega foi inativado. O histórico continua disponível, mas não há mensagens novas.",
    };
  }

  if (kind === CONVERSATION_KIND.PROPERTY_CHANNEL) {
    return {
      title: "Canal só leitura",
      description: "A propriedade foi inativada. O histórico continua disponível, sem participantes nem mensagens novas.",
    };
  }

  return {
    title: "Conversa só leitura",
    description: "O histórico continua disponível, mas não há mensagens novas.",
  };
}

/**
 * O que fica no rodapé da conversa: o campo de escrever, só com
 * `viewer.canPublish` (DEC-003 q2, cenários 2.6 a 2.8), e o aviso de só
 * leitura. Sem publicação e sem `readOnly` (canal geral sem a permissão, canal
 * manual sem liberação), o rodapé fica vazio e a leitura continua.
 */
export function composerStateOf(conversation) {
  const readOnlyNotice = readOnlyNoticeOf(conversation);

  return {
    canWrite: Boolean(conversation?.viewer?.canPublish) && !readOnlyNotice,
    readOnlyNotice,
  };
}

/** Situação de uma falha de carregamento. */
export const LOAD_FAILURE = Object.freeze({
  OFFLINE: "offline",
  NOT_FOUND: "not-found",
  ERROR: "error",
});

const NETWORK_FAILURE_CODES = new Set(["NETWORK_ERROR", "REQUEST_TIMEOUT"]);

/**
 * Sem conexão quando o pedido não chegou ao servidor (`status` 0, como o
 * cliente HTTP marca `NETWORK_ERROR` e `REQUEST_TIMEOUT`); conversa não
 * encontrada pelo `CONVERSATION_NOT_FOUND`, que também cobre quem não
 * participa mais; os demais, erro com "Tentar novamente".
 */
export function loadFailureOf(error) {
  if (!error) return null;
  if (NETWORK_FAILURE_CODES.has(error.code) || error.status === 0) return LOAD_FAILURE.OFFLINE;
  if (error.code === "CONVERSATION_NOT_FOUND") return LOAD_FAILURE.NOT_FOUND;

  return LOAD_FAILURE.ERROR;
}

/**
 * Junta as páginas da lista na ordem em que a API as devolve, sem repetir uma
 * conversa que já veio numa página anterior.
 */
export function mergeConversationPages(current, next) {
  const seen = new Set(current.map((item) => item.id));

  return [...current, ...next.filter((item) => !seen.has(item.id))];
}

/** "14:32" no dia, "Ontem" no dia anterior e "08/11" antes disso. */
export function formatLastActivity(isoDate, now = new Date()) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  const startOfDay = (value) =>
    new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  const days = Math.round((startOfDay(now) - startOfDay(date)) / 86400000);

  if (days <= 0) {
    return new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" }).format(date);
  }
  if (days === 1) return "Ontem";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" }).format(date);
}
