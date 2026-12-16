// Vocabulário do contrato de Chat (`chat.openapi.yaml`, SPEC-022 e SPEC-024):
// tipos de conversa, tipos de canal, papéis, ações do histórico, códigos de
// erro, o tamanho padrão das páginas, o limite das mensagens e os eventos do
// Contrato WebSocket do Chat (`chat.asyncapi.yaml`).

import { MESSAGE_CHANGE_ERROR_CODES } from "./message-change-types";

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
  // SPEC-024: o mesmo `clientMessageId` com texto ou conversa diferente.
  MESSAGE_CLIENT_ID_CONFLICT: "MESSAGE_CLIENT_ID_CONFLICT",
  // SPEC-032: prévia sem imagem ou que o colaborador não vê (`getLinkPreviewImage`).
  LINK_PREVIEW_NOT_FOUND: "LINK_PREVIEW_NOT_FOUND",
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

/** Máximo de `body` em `SendMessageInput`, contado por ponto de código (FR-006, pesquisa R10). */
export const CHAT_MESSAGE_MAX_LENGTH = 4000;
/** Tamanho máximo de `MessagePreview.body`, cortado pelo servidor. */
export const CHAT_MESSAGE_PREVIEW_MAX_LENGTH = 200;
/** Padrão do parâmetro `limit` de `listConversationMessages`. */
export const CHAT_MESSAGES_LIMIT = 50;

/** Nome dos eventos que o servidor envia pela conexão em tempo real (`EventEnvelope.type`). */
export const REALTIME_EVENT = Object.freeze({
  MESSAGE_CREATED: "message.created",
  CONNECTION_CLOSING: "connection.closing",
  PONG: "pong",
});

/** `ConnectionClosingEvent.data.reason`. */
export const REALTIME_CLOSE_REASON = Object.freeze({
  EXPIRED: "expired",
  USER_INACTIVATED: "userInactivated",
});

/** `LinkPreviewResult.status` (SPEC-032, `createLinkPreview`). */
export const LINK_PREVIEW_STATUS = Object.freeze({
  READY: "ready",
  UNAVAILABLE: "unavailable",
});

// --- SPEC-034: mensagens fixadas, favoritas e categorias ----------------------

/** `PinDuration`: 24 horas, 7 dias ou até alguém desafixar (DEC-018 q3). */
export const PIN_DURATION = Object.freeze({
  ONE_DAY: "oneDay",
  SEVEN_DAYS: "sevenDays",
  ALWAYS: "always",
});

/**
 * Códigos de erro das mensagens fixadas e salvas. `MESSAGE_NOT_FOUND` é o da
 * SPEC-031 (`MESSAGE_CHANGE_ERROR_CODES`), uma cópia só (plano, N12).
 */
export const SAVED_MESSAGES_ERROR_CODES = Object.freeze({
  MESSAGE_NOT_FOUND: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND,
  PINNED_MESSAGES_LIMIT_REACHED: "PINNED_MESSAGES_LIMIT_REACHED",
  MESSAGE_CATEGORY_NOT_FOUND: "MESSAGE_CATEGORY_NOT_FOUND",
  MESSAGE_CATEGORY_NAME_TAKEN: "MESSAGE_CATEGORY_NAME_TAKEN",
  MESSAGE_CATEGORY_LIMIT_REACHED: "MESSAGE_CATEGORY_LIMIT_REACHED",
});

/** Evento do Contrato WebSocket do Chat 0.3.0 que esta spec acrescenta. */
export const SAVED_MESSAGES_REALTIME_EVENT = Object.freeze({
  PINNED_MESSAGES_UPDATED: "conversation.pinnedMessagesUpdated",
});
