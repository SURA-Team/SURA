// Vocabulário do contrato de Chat (`chat.openapi.yaml`, SPEC-022, SPEC-023 e SPEC-024):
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
  // SPEC-026: a propriedade do canal foi inativada (CHAT 22.19).
  PROPERTY_INACTIVATED: "propertyInactivated",
});

/**
 * `ConversationViewer.leftReason` (SPEC-026): como terminou o último período.
 * `inactivated`: pela inativação do colaborador (decisão da Tech Lead de
 * 2026-12-14).
 */
export const VIEWER_LEFT_REASON = Object.freeze({
  LEFT: "left",
  REMOVED: "removed",
  TRANSFERRED: "transferred",
  INACTIVATED: "inactivated",
});

/**
 * `RequestStatus` (SPEC-023): estado da conversa 1 pra 1 para quem consulta, em
 * `viewer.requestStatus`. A conversa aceita não tem estado.
 */
export const REQUEST_STATUS = Object.freeze({
  PENDING: "pending",
  ARCHIVED: "archived",
  DELETED: "deleted",
});

/** `folder` de `listConversationRequests`: Solicitações e Solicitações Arquivadas. */
export const REQUEST_FOLDER = Object.freeze({
  INBOX: "inbox",
  ARCHIVED: "archived",
});

/** `PropertyType` do filtro de Solicitações: Sede e Hotel (DEC-015 q7). */
export const PROPERTY_TYPE = Object.freeze({
  HEADQUARTERS: "headquarters",
  HOTEL: "hotel",
});

/** `viewer.publishRestriction` (SPEC-023): por que `canPublish` é falso pelo perfil restrito. */
export const PUBLISH_RESTRICTION = Object.freeze({
  RESTRICTED_COUNTERPART: "restrictedCounterpart",
});

/** Permissões do perfil restrito (SPEC-023, ADR-045), citadas em `details.requiredPermission`. */
export const CHAT_RESTRICTED_PERMISSIONS = Object.freeze({
  APPLY: "chat.restrictedProfile.apply",
  CONTACT: "chat.restrictedProfiles.contact",
});

/** Tamanho máximo de `ConversationRequest.excerpt`, cortado pelo servidor. */
export const CHAT_REQUEST_EXCERPT_MAX_LENGTH = 120;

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
  // SPEC-025: recibo de entrega e leitura, só às conexões do autor.
  RECEIPT_UPDATED: "receipt.updated",
  // SPEC-028: contador e silêncio de uma conversa, só às conexões da própria pessoa.
  NOTIFICATION_STATE_UPDATED: "notificationState.updated",
  CONNECTION_CLOSING: "connection.closing",
  PONG: "pong",
  // SPEC-027: estado visível dos colegas assinados, só às conexões que assinaram.
  PRESENCE_UPDATED: "presence.updated",
});

/**
 * `action` da assinatura de presença (SPEC-027; Contrato WebSocket do Chat,
 * `presenceSubscribe`): a lista substitui a anterior; vazia cancela.
 */
export const PRESENCE_SUBSCRIBE_ACTION = "presence.subscribe";

/** Colegas por assinatura (`userIds`, `maxItems`). */
export const PRESENCE_SUBSCRIPTION_MAX = 100;

/** `PresenceStatus` (SPEC-027): `hidden` é sem indicador. */
export const PRESENCE_STATUS = Object.freeze({
  ONLINE: "online",
  AWAY: "away",
  HIDDEN: "hidden",
});

/**
 * `action` da mensagem que o aparelho manda para confirmar a entrega de um
 * `message.created` de outro autor (SPEC-025; Contrato WebSocket do Chat,
 * `confirmDelivery`).
 */
export const CONFIRM_DELIVERY_ACTION = "confirmDelivery";

/** `MessageDeliveryStatus` (SPEC-025): o status da mensagem para o autor. */
export const MESSAGE_DELIVERY_STATUS = Object.freeze({
  SENT: "sent",
  DELIVERED: "delivered",
  READ: "read",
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

// --- SPEC-028: notificações e silenciar conversa --------------------------------

/** `MuteDuration`: 8 horas, 1 semana ou até tirar o silêncio (DEC-006 q3; CHAT 28.05). */
export const MUTE_DURATION = Object.freeze({
  EIGHT_HOURS: "eightHours",
  ONE_WEEK: "oneWeek",
  ALWAYS: "always",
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

// --- SPEC-030: reações -------------------------------------------------------

/** Evento do Contrato WebSocket do Chat que a SPEC-030 acrescenta para as reações (pesquisa, R2). */
export const REACTIONS_REALTIME_EVENT = Object.freeze({
  REACTIONS_UPDATED: "message.reactionsUpdated",
});

/** Tamanho máximo do emoji de `SetReactionInput`, em pontos de código (pesquisa, R1). */
export const REACTION_EMOJI_MAX_CODE_POINTS = 16;

// --- SPEC-033: busca no histórico ---------------------------------------------

/** Tamanho do parâmetro `q` de `searchMessages` (FR-001; decisão da PO de 2026-11-26). */
export const SEARCH_QUERY_MIN_LENGTH = 2;
export const SEARCH_QUERY_MAX_LENGTH = 100;

/** Tamanho máximo de `MessageSearchResult.excerpt`, cortado pelo servidor. */
export const SEARCH_EXCERPT_MAX_LENGTH = 160;

/**
 * `MessageSearchResult.requestStatus`: presente só na mensagem de uma
 * solicitação ainda não aceita (FR-001a). A excluída não aparece na busca.
 */
export const SEARCH_REQUEST_STATUS = Object.freeze({
  PENDING: "pending",
  ARCHIVED: "archived",
});

// --- SPEC-029: envio de arquivos ----------------------------------------------

/** `MessageAttachment.type` (SPEC-029). */
export const MESSAGE_ATTACHMENT_TYPE = Object.freeze({
  IMAGE: "image",
  DOCUMENT: "document",
  AUDIO: "audio",
});

/**
 * `MessageAttachment.status` (SPEC-029; ADR-023): em verificação, disponível ou
 * reprovado. O reprovado só chega ao autor.
 */
export const MESSAGE_ATTACHMENT_STATUS = Object.freeze({
  VERIFYING: "verifying",
  AVAILABLE: "available",
  REJECTED: "rejected",
});

/** Até 10 imagens por álbum, numa única mensagem (`SendMessageInput.attachments`; FR-001). */
export const CHAT_ALBUM_MAX_IMAGES = 10;

/** Duração máxima do áudio, em segundos (DEC-005 q3; `durationSeconds`). */
export const CHAT_AUDIO_MAX_SECONDS = 300;

/** Código da resposta 409 de `getMessageAttachmentUrl`: o anexo ainda está em verificação. */
export const FILE_IN_QUARANTINE = "FILE_IN_QUARANTINE";
