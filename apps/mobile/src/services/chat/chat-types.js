// Vocabulário do contrato de Chat (`chat.openapi.yaml`, SPEC-022): tipos de
// conversa, tipos de canal, papéis, ações do histórico, códigos de erro e o
// tamanho padrão das páginas.

/** `ConversationType`. */
export const CONVERSATION_TYPE = Object.freeze({
  DIRECT: "direct",
  GROUP: "group",
  CHANNEL: "channel",
});

/** `ChannelKind`: canal geral, canal da propriedade e canal manual (DEC-003 q1 e q4). */
export const CHANNEL_KIND = Object.freeze({
  GENERAL: "general",
  PROPERTY: "property",
  MANUAL: "manual",
});

/** `ParticipantRole`. */
export const PARTICIPANT_ROLE = Object.freeze({
  OWNER: "owner",
  MEMBER: "member",
});

/** `HistoryAction`: itens do histórico funcional da conversa (ADR-029). */
export const HISTORY_ACTION = Object.freeze({
  CONVERSATION_CREATED: "conversationCreated",
  PARTICIPANT_ADDED: "participantAdded",
  PARTICIPANT_REMOVED: "participantRemoved",
  PARTICIPANT_LEFT: "participantLeft",
  PARTICIPANT_JOINED: "participantJoined",
  PARTICIPANT_DEPARTED: "participantDeparted",
  OWNER_CHANGED: "ownerChanged",
  PUBLISHER_GRANTED: "publisherGranted",
  PUBLISHER_REVOKED: "publisherRevoked",
});

/** Códigos de erro próprios do Chat (contrato, respostas `ConversationNotFound` e `ConversationConflict`). */
export const CHAT_ERROR_CODES = Object.freeze({
  CONVERSATION_NOT_FOUND: "CONVERSATION_NOT_FOUND",
  CONVERSATION_ACTION_NOT_ALLOWED: "CONVERSATION_ACTION_NOT_ALLOWED",
  CONVERSATION_USER_UNAVAILABLE: "CONVERSATION_USER_UNAVAILABLE",
  CONVERSATION_OWNER_SUCCESSOR_REQUIRED: "CONVERSATION_OWNER_SUCCESSOR_REQUIRED",
});

/** Padrão do parâmetro `Limit` (lista de conversas e histórico). */
export const CHAT_CURSOR_LIMIT = 30;
/** Máximo de `Limit` e de `PageSize`. */
export const CHAT_MAX_PAGE_SIZE = 100;
/** Padrão do parâmetro `PageSize` (participantes e diretório). */
export const CHAT_PAGE_SIZE = 20;
/** Tamanho do parâmetro `search` de `searchChatDirectory`. */
export const CHAT_SEARCH_MIN_LENGTH = 2;
export const CHAT_SEARCH_MAX_LENGTH = 100;
