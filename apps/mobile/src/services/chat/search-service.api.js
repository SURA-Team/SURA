import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { CHAT_CURSOR_LIMIT } from "./chat-types";

// Implementação real das 2 operações da busca no histórico (SPEC-033) do
// contrato `chat.openapi.yaml` 0.6.0, tag "Busca".
//
// Como em `saved-messages-service.api.js`, `context` só existe na assinatura
// para o mock: o servidor obtém o colaborador do token. O cliente HTTP abre o
// envelope `{ success, data }` e transforma `{ success: false, error }` em
// `ApiRequestError`, com o `code` do contrato (400 `VALIDATION_ERROR` e 404
// `MESSAGE_CATEGORY_NOT_FOUND`). Os parâmetros vazios não vão na URL.

/** `searchMessages`: `{ items, nextCursor }`, com itens `MessageSearchResult`. */
export async function searchMessages({
  q,
  senderId,
  createdFrom,
  createdTo,
  conversationId,
  categoryId,
  cursor,
  limit = CHAT_CURSOR_LIMIT,
} = {}) {
  const query = toQueryString({
    q,
    senderId,
    createdFrom,
    createdTo,
    conversationId,
    categoryId,
    cursor,
    limit,
  });

  return apiRequest(`/chat/search/messages${query}`, { authenticated: true });
}

/** `listSearchPeople`: `{ items, nextCursor }`, com itens `ChatProfile`. */
export async function listSearchPeople({ search, cursor, limit = CHAT_CURSOR_LIMIT } = {}) {
  return apiRequest(`/chat/search/people${toQueryString({ search, cursor, limit })}`, {
    authenticated: true,
  });
}
