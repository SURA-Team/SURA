import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { CHAT_CURSOR_LIMIT } from "./chat-types";

// Implementação real das 11 operações de mensagens fixadas, favoritas e
// categorias (SPEC-034) do contrato `chat.openapi.yaml` 0.3.0, tag "Mensagens
// fixadas e salvas".
//
// Como em `chat-service.api.js`, `context` só existe na assinatura para o mock:
// o servidor obtém o colaborador do token. O cliente HTTP abre o envelope
// `{ success, data }` e transforma `{ success: false, error }` em
// `ApiRequestError`, com o `code` do contrato. As operações sem corpo de
// resposta (HTTP 204) devolvem `null`.

const messagePath = (conversationId, messageId) =>
  `/chat/conversations/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(messageId)}`;

const categoryPath = (categoryId) => `/chat/categories/${encodeURIComponent(categoryId)}`;

/**
 * `pinMessage`: `input` é `{ duration }` (`PinDuration`). Devolve `{ items }`,
 * as fixadas da conversa como o colaborador as vê.
 */
export async function pinMessage(conversationId, messageId, { duration } = {}) {
  return apiRequest(`${messagePath(conversationId, messageId)}/pin`, {
    method: "PUT",
    authenticated: true,
    body: { duration },
  });
}

/** `unpinMessage`: sem corpo de resposta (HTTP 204), também sem fixação. */
export async function unpinMessage(conversationId, messageId) {
  return apiRequest(`${messagePath(conversationId, messageId)}/pin`, {
    method: "DELETE",
    authenticated: true,
  });
}

/** `favoriteMessage`: sem corpo de resposta (HTTP 204), também já favorita. */
export async function favoriteMessage(conversationId, messageId) {
  return apiRequest(`${messagePath(conversationId, messageId)}/favorite`, {
    method: "PUT",
    authenticated: true,
  });
}

/** `unfavoriteMessage`: sem corpo de resposta (HTTP 204), também sem marcação. */
export async function unfavoriteMessage(conversationId, messageId) {
  return apiRequest(`${messagePath(conversationId, messageId)}/favorite`, {
    method: "DELETE",
    authenticated: true,
  });
}

/**
 * `setMessageCategories`: `input` é `{ categoryIds }`, todas as categorias em
 * que a mensagem deve ficar; vazia tira de todas. Sem corpo de resposta.
 */
export async function setMessageCategories(conversationId, messageId, { categoryIds } = {}) {
  return apiRequest(`${messagePath(conversationId, messageId)}/categories`, {
    method: "PUT",
    authenticated: true,
    body: { categoryIds },
  });
}

/** `listFavoriteMessages`: `{ items, nextCursor, totalCount }`, com itens `SavedMessage`. */
export async function listFavoriteMessages({ cursor, limit = CHAT_CURSOR_LIMIT } = {}) {
  return apiRequest(`/chat/favorites${toQueryString({ cursor, limit })}`, {
    authenticated: true,
  });
}

/** `listMessageCategories`: `{ items, maxCategories }`, da mais antiga para a mais nova. */
export async function listMessageCategories() {
  return apiRequest("/chat/categories", { authenticated: true });
}

/** `createMessageCategory`: `input` é `{ name }`. Devolve a `MessageCategory` criada. */
export async function createMessageCategory({ name } = {}) {
  return apiRequest("/chat/categories", {
    method: "POST",
    authenticated: true,
    body: { name },
  });
}

/** `renameMessageCategory`: `input` é `{ name }`. Devolve a `MessageCategory` renomeada. */
export async function renameMessageCategory(categoryId, { name } = {}) {
  return apiRequest(categoryPath(categoryId), {
    method: "PATCH",
    authenticated: true,
    body: { name },
  });
}

/** `deleteMessageCategory`: sem corpo de resposta (HTTP 204). */
export async function deleteMessageCategory(categoryId) {
  return apiRequest(categoryPath(categoryId), { method: "DELETE", authenticated: true });
}

/** `listCategoryMessages`: `{ items, nextCursor, totalCount }`, com itens `SavedMessage`. */
export async function listCategoryMessages(categoryId, { cursor, limit = CHAT_CURSOR_LIMIT } = {}) {
  return apiRequest(`${categoryPath(categoryId)}/messages${toQueryString({ cursor, limit })}`, {
    authenticated: true,
  });
}
