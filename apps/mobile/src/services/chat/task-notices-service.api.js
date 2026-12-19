import { apiRequest } from "../http/client";

// Implementação real do aviso de tarefa e da mensagem de origem (SPEC-030, T079 e
// T080) do contrato `chat.openapi.yaml`. `context` só existe na assinatura para o
// mock: o servidor obtém o colaborador do token.

const conversationPath = (id) => `/chat/conversations/${encodeURIComponent(id)}`;

/** `publishTaskNotice`: HTTP 201 com o aviso novo, ou 200 com o já gravado. */
export async function publishTaskNotice(conversationId, taskId) {
  return apiRequest(`${conversationPath(conversationId)}/task-notices`, {
    method: "POST",
    authenticated: true,
    body: { taskId },
  });
}

/** `getMessageReference`: a situação da mensagem para quem pergunta. */
export async function getMessageReference(conversationId, messageId) {
  return apiRequest(
    `${conversationPath(conversationId)}/messages/${encodeURIComponent(messageId)}/reference`,
    { method: "GET", authenticated: true },
  );
}
