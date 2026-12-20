import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real das reações (SPEC-030, T025) do contrato
// `chat.openapi.yaml`, tag "Reações, respostas e tarefas". Como em
// `saved-messages-service.api.js`, `context` só existe na assinatura para o
// mock: o servidor obtém o colaborador do token.

const messagePath = (conversationId, messageId) =>
  `/chat/conversations/${encodeURIComponent(conversationId)}/messages/${encodeURIComponent(messageId)}`;

/** `setMessageReaction`: grava ou troca a reação; o mesmo emoji de novo não muda nada. */
export async function setMessageReaction(conversationId, messageId, emoji) {
  return apiRequest(`${messagePath(conversationId, messageId)}/reaction`, {
    method: "PUT",
    authenticated: true,
    body: { emoji },
  });
}

/** `removeMessageReaction`: sem corpo de resposta (HTTP 204), também sem reação. */
export async function removeMessageReaction(conversationId, messageId) {
  return apiRequest(`${messagePath(conversationId, messageId)}/reaction`, {
    method: "DELETE",
    authenticated: true,
  });
}

/** `listMessageReactions`: quem reagiu, da reação mais recente para a mais antiga. */
export async function listMessageReactions(conversationId, messageId, { emoji, cursor, limit } = {}) {
  const query = toQueryString({ emoji, cursor, limit });

  return apiRequest(`${messagePath(conversationId, messageId)}/reactions${query}`, {
    method: "GET",
    authenticated: true,
  });
}
