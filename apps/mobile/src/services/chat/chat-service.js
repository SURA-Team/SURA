import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./chat-service.api";
import * as mockImplementation from "./chat-service.mock";

// Fachada do Serviço de Chat (SPEC-022, SPEC-023, SPEC-024, SPEC-031 e
// SPEC-032): as 26 operações públicas do contrato `chat.openapi.yaml`, pela API
// ou pelo mock de cliente (ADR-021).
// A conexão em tempo real fica em `realtime/realtime-client.js`.
//
// O último argumento das operações é o contexto de quem pergunta
// (`{ roles, userId }`). No backend real ele sai do token; o mock o recebe por
// parâmetro porque não tem sessão para consultar.
//
// O aplicativo decide o que mostrar por `viewer` (`canPublish`,
// `canManageParticipants`, `canLeave`, `requestStatus`, `publishRestriction` e
// `canAuthorizeContinuation`), `readOnly` e `contactRestricted`; as regras ficam
// no servidor (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/** `{ items, nextCursor }`, com itens no formato `ConversationSummary`. */
export async function listConversations(params = {}, context = {}) {
  return implementation().listConversations(params, context);
}

/** A conversa no formato `Conversation`. */
export async function getConversation(conversationId, context = {}) {
  return implementation().getConversation(conversationId, context);
}

/** `input`: `{ userId }`. Devolve a conversa 1 pra 1, existente ou criada. */
export async function openDirectConversation(input, context = {}) {
  return implementation().openDirectConversation(input, context);
}

/** `input`: `{ name, participantIds }`. */
export async function createGroup(input, context = {}) {
  return implementation().createGroup(input, context);
}

/** `input`: `{ name, participantIds, publisherIds? }`. Exige `chat.channels.create`. */
export async function createChannel(input, context = {}) {
  return implementation().createChannel(input, context);
}

/** `{ items, pagination }`, com itens no formato `Participant`. */
export async function listConversationParticipants(conversationId, params = {}, context = {}) {
  return implementation().listConversationParticipants(conversationId, params, context);
}

/** `input`: `{ userIds, canPublish? }`. Sem retorno (HTTP 204). */
export async function addConversationParticipants(conversationId, input, context = {}) {
  return implementation().addConversationParticipants(conversationId, input, context);
}

/** `input`: `{ canPublish }`. Sem retorno (HTTP 204). */
export async function updateConversationParticipant(conversationId, userId, input, context = {}) {
  return implementation().updateConversationParticipant(conversationId, userId, input, context);
}

/** Sem retorno (HTTP 204). */
export async function removeConversationParticipant(conversationId, userId, context = {}) {
  return implementation().removeConversationParticipant(conversationId, userId, context);
}

/** `input`: `{ newOwnerId? }`. Sem retorno (HTTP 204). */
export async function leaveConversation(conversationId, input = {}, context = {}) {
  return implementation().leaveConversation(conversationId, input, context);
}

/** `{ items, nextCursor }`, com itens no formato `HistoryItem`. */
export async function listConversationHistory(conversationId, params = {}, context = {}) {
  return implementation().listConversationHistory(conversationId, params, context);
}

/**
 * `{ items, pagination }`, com itens no formato `ChatProfile`. `params`:
 * `{ search?, page?, pageSize?, excludeRestricted? }`.
 */
export async function searchChatDirectory(params = {}, context = {}) {
  return implementation().searchChatDirectory(params, context);
}

/**
 * `listConversationRequests` (SPEC-023): `{ items, nextCursor }`, com itens no
 * formato `ConversationRequest`. `params`: `{ folder?, search?, propertyType?,
 * cursor?, limit? }`.
 */
export async function listConversationRequests(params = {}, context = {}) {
  return implementation().listConversationRequests(params, context);
}

/** `getConversationRequestsSummary` (SPEC-023): `{ pendingCount }`. */
export async function getConversationRequestsSummary(context = {}) {
  return implementation().getConversationRequestsSummary(context);
}

/** `acceptConversationRequest` (SPEC-023). Sem retorno (HTTP 204). */
export async function acceptConversationRequest(conversationId, context = {}) {
  return implementation().acceptConversationRequest(conversationId, context);
}

/** `archiveConversationRequest` (SPEC-023). Sem retorno (HTTP 204). */
export async function archiveConversationRequest(conversationId, context = {}) {
  return implementation().archiveConversationRequest(conversationId, context);
}

/** `deleteConversationRequest` (SPEC-023). Sem retorno (HTTP 204). */
export async function deleteConversationRequest(conversationId, context = {}) {
  return implementation().deleteConversationRequest(conversationId, context);
}

/** `authorizeConversationContinuation` (SPEC-023). Sem retorno (HTTP 204). */
export async function authorizeConversationContinuation(conversationId, context = {}) {
  return implementation().authorizeConversationContinuation(conversationId, context);
}

/**
 * `sendMessage` (SPEC-024). `input`: `{ clientMessageId, body, linkPreviewId?,
 * mentions?, replyToMessageId?, threadRootId? }` (`linkPreviewId`, SPEC-032; os
 * demais, SPEC-030), ou, com anexo (SPEC-029), `{ clientMessageId, kind,
 * attachments: [{ fileId, durationSeconds? }], body? }`. Devolve a
 * mensagem gravada (`Message`), com `seq` e `createdAt` do servidor. Repetir o
 * mesmo `clientMessageId` devolve a mesma mensagem, sem gravar de novo.
 */
export async function sendMessage(conversationId, input, context = {}) {
  return implementation().sendMessage(conversationId, input, context);
}

/**
 * `getMessageAttachmentUrl` (SPEC-029): `{ url, expiresAt }`, o acesso de 15
 * minutos ao conteúdo de um anexo, só a quem lê a mensagem. 409
 * `FILE_IN_QUARANTINE` com o anexo em verificação. A URL fica só na memória
 * (DEC-017 q4).
 */
export async function getMessageAttachmentUrl(conversationId, messageId, attachmentId, context = {}) {
  return implementation().getMessageAttachmentUrl(conversationId, messageId, attachmentId, context);
}

/**
 * `listConversationMessages` (SPEC-024): `{ items, hasMore }`, em ordem
 * crescente de `seq`. `params`: `{ afterSeq?, beforeSeq?, aroundSeq?, limit? }`,
 * no máximo um modo (SPEC-026), com `hasMoreBefore` e `hasMoreAfter` na resposta.
 */
export async function listConversationMessages(conversationId, params = {}, context = {}) {
  return implementation().listConversationMessages(conversationId, params, context);
}

/**
 * `listThreadMessages` (SPEC-030): a mensagem que abre a thread (`root`) e as
 * respostas, da mais antiga para a mais recente. `params`: `{ cursor?, limit? }`.
 */
export async function listThreadMessages(conversationId, messageId, params = {}, context = {}) {
  return implementation().listThreadMessages(conversationId, messageId, params, context);
}

/** `markConversationRead` (SPEC-024). `input`: `{ lastReadSeq }`. Sem retorno (HTTP 204). */
export async function markConversationRead(conversationId, input, context = {}) {
  return implementation().markConversationRead(conversationId, input, context);
}

/**
 * `createRealtimeTicket` (SPEC-024, ADR-043): `{ ticket, url, expiresAt,
 * connectionExpiresAt }`. O ticket vale 60 segundos e um uso.
 */
export async function createRealtimeTicket(context = {}) {
  return implementation().createRealtimeTicket(context);
}

/**
 * `createLinkPreview` (SPEC-032). `input`: `{ url }`, o primeiro link do texto.
 * Devolve `{ status, url, preview?, expiresAt? }`; `unavailable` não diz o motivo.
 */
export async function createLinkPreview(input, context = {}) {
  return implementation().createLinkPreview(input, context);
}

/**
 * Imagem da prévia (`getLinkPreviewImage`, SPEC-032): `{ source, cachePolicy,
 * release }` para o `Image` do `expo-image`. A imagem fica só na memória
 * (DEC-017 q4); `release` libera o endereço local no web. Sem imagem (HTTP 404
 * `LINK_PREVIEW_NOT_FOUND`), a promessa falha no web, e o `Image` avisa o erro
 * no Android e no iOS: a prévia aparece sem a imagem.
 */
export async function loadLinkPreviewImage(linkPreviewId, context = {}) {
  return implementation().loadLinkPreviewImage(linkPreviewId, context);
}

export {
  CHANNEL_KIND,
  CHAT_ERROR_CODES,
  CHAT_MESSAGE_MAX_LENGTH,
  CHAT_RESTRICTED_PERMISSIONS,
  CONVERSATION_TYPE,
  HISTORY_ACTION,
  LINK_PREVIEW_STATUS,
  MUTE_DURATION,
  PARTICIPANT_ROLE,
  PROPERTY_TYPE,
  PUBLISH_RESTRICTION,
  REALTIME_CLOSE_REASON,
  REALTIME_EVENT,
  REQUEST_FOLDER,
  REQUEST_STATUS,
} from "./chat-types";

// --- SPEC-031: edição e exclusão de mensagens -----------------------------------

/**
 * `editMessage` (SPEC-031). `input`: `{ body, linkPreviewId? }` (`linkPreviewId`,
 * SPEC-032: ausente, `null` ou o `id` novo, pela regra N12). Devolve a mensagem como ficou
 * (`Message`, com `editedAt`). Depois de `editableUntil`, HTTP 409
 * `MESSAGE_WINDOW_EXPIRED`.
 */
export async function editMessage(conversationId, messageId, input, context = {}) {
  return implementation().editMessage(conversationId, messageId, input, context);
}

/**
 * `deleteMessage` (SPEC-031): a própria mensagem, até `editableUntil`, ou a de
 * outra pessoa com `viewer.canModerateMessages`. Devolve o aviso (`Message` com
 * `deletion`). A repetição devolve o aviso como está.
 */
export async function deleteMessage(conversationId, messageId, context = {}) {
  return implementation().deleteMessage(conversationId, messageId, context);
}

// --- SPEC-025: status de entrega e leitura --------------------------------------

/**
 * `getMessageInfo` (SPEC-025): "Informações da mensagem", só para o autor.
 * Devolve `MessageInfo`, com `recipients[]` (`profile`, `deliveredAt?`,
 * `readAt?`, `leftAt?`) na ordem do contrato.
 */
export async function getMessageInfo(conversationId, messageId, context = {}) {
  return implementation().getMessageInfo(conversationId, messageId, context);
}

// --- SPEC-028: não lidas e silêncio ----------------------------------------------

/**
 * `getChatUnreadSummary` (SPEC-028): `{ unreadTotal }`, o número da aba de
 * conversas (CHAT 28.01), sem as silenciadas e sem Solicitações. `unreadCount`
 * e `mute` de cada conversa vêm em `listConversations` e `getConversation`.
 */
export async function getChatUnreadSummary(context = {}) {
  return implementation().getChatUnreadSummary(context);
}

/**
 * `muteConversation` (SPEC-028). `input`: `{ duration }` (`MUTE_DURATION`).
 * Devolve `{ duration, until? }`; silenciar de novo substitui o anterior.
 */
export async function muteConversation(conversationId, input, context = {}) {
  return implementation().muteConversation(conversationId, input, context);
}

/** `unmuteConversation` (SPEC-028), "Ativar avisos". Sem retorno (HTTP 204). */
export async function unmuteConversation(conversationId, context = {}) {
  return implementation().unmuteConversation(conversationId, context);
}
