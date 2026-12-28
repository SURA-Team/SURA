import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./task-notices-service.api";
import * as mockImplementation from "./task-notices-service.mock";

// Fachada do aviso de tarefa criada e da mensagem de origem (SPEC-030, história 5):
// `publishTaskNotice` e `getMessageReference` da tag "Reações, respostas e tarefas"
// do contrato `chat.openapi.yaml`, pela API ou pelo mock de cliente (ADR-021).
//
// O último argumento é o contexto de quem pergunta (`{ roles, userId }`), usado só
// pelo mock. A conferência da tarefa (dona, 10 minutos e origem) vale no servidor
// (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `publishTaskNotice`: depois de `createTask`, publica o aviso "Fulano criou a tarefa
 * X" na conversa. Devolve a `Message` (`kind: taskCreated`); a repetição para a mesma
 * tarefa devolve o aviso já gravado.
 */
export async function publishTaskNotice(conversationId, taskId, context = {}) {
  return implementation().publishTaskNotice(conversationId, taskId, context);
}

/** `getMessageReference`: `{ conversationId, messageId, seq, state }`, sem o conteúdo. */
export async function getMessageReference(conversationId, messageId, context = {}) {
  return implementation().getMessageReference(conversationId, messageId, context);
}

export { MESSAGE_REFERENCE_STATE } from "./message-change-types";
