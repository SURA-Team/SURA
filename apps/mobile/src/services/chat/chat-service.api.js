import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { CHAT_CURSOR_LIMIT, CHAT_PAGE_SIZE } from "./chat-types";

// Implementação real do contrato `chat.openapi.yaml` (SPEC-022): as 12 operações
// públicas do Serviço de Chat. A operação interna `syncChatMember` é chamada só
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
