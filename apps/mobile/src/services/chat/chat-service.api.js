import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { CHAT_CURSOR_LIMIT, CHAT_MESSAGES_LIMIT, CHAT_PAGE_SIZE } from "./chat-types";
export { loadLinkPreviewImage } from "./link-preview-image";

// Implementação real do contrato `chat.openapi.yaml` (SPEC-022 e SPEC-024): as
// 16 operações públicas do Serviço de Chat. A operação interna `syncChatMember` é chamada só
// pelo Serviço de Usuários e não existe no aplicativo.
//
// Quem pergunta não vai para o servidor: ele obtém o colaborador e as permissões
// do access token. Por isso `context` é ignorado aqui e só existe na assinatura
// para o mock. O cliente HTTP abre o envelope `{ success, data }` e transforma
// `{ success: false, error }` em `ApiRequestError`, com o `code` do contrato.
//
// As operações sem corpo de resposta (HTTP 204) devolvem `null`.

const conversationPath = (id) => `/chat/conversations/${encodeURIComponent(id)}`;

/**
 * `listConversations`: `{ items, nextCursor }`, da atividade mais recente para a
 * mais antiga. `nextCursor` nulo na última página; o cursor só vale com o mesmo
 * `limit`.
 */
export async function listConversations({ cursor, limit = CHAT_CURSOR_LIMIT } = {}) {
  return apiRequest(`/chat/conversations${toQueryString({ cursor, limit })}`, {
    authenticated: true,
  });
}

/** `getConversation`: a conversa no formato `Conversation`, com `viewer`. */
export async function getConversation(conversationId) {
  return apiRequest(conversationPath(conversationId), { authenticated: true });
}

/** `openDirectConversation`: a conversa 1 pra 1 com o colega, existente ou criada. */
export async function openDirectConversation({ userId } = {}) {
  return apiRequest("/chat/direct-conversations", {
    method: "POST",
    authenticated: true,
    body: { userId },
  });
}

/** `createGroup`: `{ name, participantIds }`; devolve o grupo criado. */
export async function createGroup({ name, participantIds } = {}) {
  return apiRequest("/chat/groups", {
    method: "POST",
    authenticated: true,
    body: { name, participantIds },
  });
}

/**
 * `createChannel` (`chat.channels.create`): `{ name, participantIds,
 * publisherIds? }`; devolve o canal criado.
 */
export async function createChannel({ name, participantIds, publisherIds } = {}) {
  return apiRequest("/chat/channels", {
    method: "POST",
    authenticated: true,
    body: { name, participantIds, ...(publisherIds ? { publisherIds } : {}) },
  });
}

/** `listConversationParticipants`: `{ items, pagination }`, com o dono primeiro. */
export async function listConversationParticipants(
  conversationId,
  { page = 1, pageSize = CHAT_PAGE_SIZE } = {},
) {
  return apiRequest(
    `${conversationPath(conversationId)}/participants${toQueryString({ page, pageSize })}`,
    { authenticated: true },
  );
}

/**
 * `addConversationParticipants`: `{ userIds, canPublish? }`. `canPublish` só vale
 * no canal manual; no grupo, o servidor o recusa.
 */
export async function addConversationParticipants(conversationId, { userIds, canPublish } = {}) {
  return apiRequest(`${conversationPath(conversationId)}/participants`, {
    method: "POST",
    authenticated: true,
    body: { userIds, ...(canPublish !== undefined ? { canPublish } : {}) },
  });
}

/** `updateConversationParticipant`: libera ou retira a publicação no canal manual. */
export async function updateConversationParticipant(conversationId, userId, { canPublish } = {}) {
  return apiRequest(
    `${conversationPath(conversationId)}/participants/${encodeURIComponent(userId)}`,
    { method: "PATCH", authenticated: true, body: { canPublish } },
  );
}

/** `removeConversationParticipant`: sem corpo. */
export async function removeConversationParticipant(conversationId, userId) {
  return apiRequest(
    `${conversationPath(conversationId)}/participants/${encodeURIComponent(userId)}`,
    { method: "DELETE", authenticated: true },
  );
}

/** `leaveConversation`: o dono indica `newOwnerId` enquanto restarem outros participantes. */
export async function leaveConversation(conversationId, { newOwnerId } = {}) {
  return apiRequest(`${conversationPath(conversationId)}/leave`, {
    method: "POST",
    authenticated: true,
    ...(newOwnerId ? { body: { newOwnerId } } : {}),
  });
}

/** `listConversationHistory`: `{ items, nextCursor }`, do mais recente ao mais antigo. */
export async function listConversationHistory(
  conversationId,
  { cursor, limit = CHAT_CURSOR_LIMIT } = {},
) {
  return apiRequest(
    `${conversationPath(conversationId)}/history${toQueryString({ cursor, limit })}`,
    { authenticated: true },
  );
}

/**
 * `searchChatDirectory`: colegas ativos no formato `ChatProfile`, sem telefone
 * nem e-mail. Sem `search`, todos; a busca vazia ou só com espaços não vai.
 */
export async function searchChatDirectory({ search = "", page = 1, pageSize = CHAT_PAGE_SIZE } = {}) {
  return apiRequest(
    `/chat/directory${toQueryString({ search: search.trim(), page, pageSize })}`,
    { authenticated: true },
  );
}

/**
 * `sendMessage` (SPEC-024): grava a mensagem e devolve o `Message` do servidor.
 * O cliente HTTP repete a chamada uma vez depois de renovar o token num HTTP
 * 401 (ADR-005); a repetição leva o mesmo `clientMessageId`, e o servidor não
 * grava duas vezes (ADR-043, item 1).
 */
export async function sendMessage(conversationId, { clientMessageId, body, linkPreviewId } = {}) {
  return apiRequest(`${conversationPath(conversationId)}/messages`, {
    method: "POST",
    authenticated: true,
    // SPEC-032: `linkPreviewId` só vai quando há prévia pronta e não removida.
    body: { clientMessageId, body, ...(linkPreviewId ? { linkPreviewId } : {}) },
  });
}

/**
 * `createLinkPreview` (SPEC-032, ADR-051): `{ status, url, preview?,
 * expiresAt? }`, sempre HTTP 200. Só o servidor busca a página; o aparelho
 * manda o endereço e recebe a prévia guardada, com o identificador opaco.
 */
export async function createLinkPreview({ url } = {}) {
  return apiRequest("/chat/link-previews", {
    method: "POST",
    authenticated: true,
    body: { url },
  });
}

/**
 * `listConversationMessages` (SPEC-024): `{ items, hasMore }`, em ordem
 * crescente de `seq`. Sem `afterSeq`, as mais recentes; com ele, as que vieram
 * depois, para recuperar o que chegou sem conexão.
 */
export async function listConversationMessages(
  conversationId,
  { afterSeq, limit = CHAT_MESSAGES_LIMIT } = {},
) {
  return apiRequest(
    `${conversationPath(conversationId)}/messages${toQueryString({ afterSeq, limit })}`,
    { authenticated: true },
  );
}

/** `markConversationRead` (SPEC-024): sem corpo de resposta (HTTP 204). */
export async function markConversationRead(conversationId, { lastReadSeq } = {}) {
  return apiRequest(`${conversationPath(conversationId)}/read`, {
    method: "POST",
    authenticated: true,
    body: { lastReadSeq },
  });
}

/**
 * `createRealtimeTicket` (SPEC-024, ADR-043, item 2): o ticket de uso único e
 * o endereço completo da conexão. Num HTTP 401, o cliente HTTP segue o fluxo
 * de renovação do ADR-005 e pede de novo; o token nunca é renovado antes disso.
 */
export async function createRealtimeTicket() {
  return apiRequest("/chat/realtime/tickets", { method: "POST", authenticated: true });
}

// --- SPEC-031: edição e exclusão de mensagens -----------------------------------

const messagePath = (conversationId, messageId) =>
  `${conversationPath(conversationId)}/messages/${encodeURIComponent(messageId)}`;

/**
 * `editMessage` (SPEC-031): troca o texto da própria mensagem e devolve o
 * `Message` como ficou, com `editedAt`. O prazo é conferido pelo servidor
 * (HTTP 409 `MESSAGE_WINDOW_EXPIRED`, DEC-004 q1).
 *
 * SPEC-032 (N12): `linkPreviewId` só vai quando está em `input`; ausente,
 * mantém a prévia se o primeiro link não mudou, e `null` a tira.
 */
export async function editMessage(conversationId, messageId, input = {}) {
  const { body } = input;

  return apiRequest(messagePath(conversationId, messageId), {
    method: "PATCH",
    authenticated: true,
    body: "linkPreviewId" in input ? { body, linkPreviewId: input.linkPreviewId } : { body },
  });
}

/**
 * `deleteMessage` (SPEC-031): exclui a própria mensagem ou remove a de outra
 * pessoa pela moderação; o servidor decide qual pelo autor. Devolve o aviso
 * (`Message` com `deletion`, sem o texto).
 */
export async function deleteMessage(conversationId, messageId) {
  return apiRequest(messagePath(conversationId, messageId), {
    method: "DELETE",
    authenticated: true,
  });
}

// --- SPEC-025: status de entrega e leitura --------------------------------------

/**
 * `getMessageInfo` (SPEC-025, FR-007): quem recebeu e quem leu a mensagem, só
 * para o autor. Devolve `MessageInfo` (`{ messageId, conversationId, seq,
 * deliveryStatus, recipients }`); os demais recebem HTTP 409
 * `CONVERSATION_ACTION_NOT_ALLOWED`.
 */
export async function getMessageInfo(conversationId, messageId) {
  return apiRequest(`${messagePath(conversationId, messageId)}/info`, { authenticated: true });
}
