import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import { mockTaskSummaryOf } from "../tasks/tasks-service.mock";
import * as chatMock from "./chat-service.mock";

// Mock de cliente do aviso de tarefa e da mensagem de origem (SPEC-030, história 5;
// ADR-021), com o comportamento mínimo do contrato: a tarefa vem do mock de
// Tarefas (no lugar de `getTaskSummary`), e o aviso só sai para quem a criou, nos
// primeiros 10 minutos e, com origem, na conversa dela; qualquer falha é HTTP 404
// `TASK_NOT_FOUND`. Um aviso por tarefa e conversa. A mensagem fica no mock do Chat.

const TASK_NOTICE_WINDOW_MS = 10 * 60 * 1000;

function taskNotFound() {
  return new ApiRequestError("Tarefa não encontrada.", { status: 404, code: "TASK_NOT_FOUND" });
}

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function allowed(summary, conversationId, userId) {
  if (!summary || summary.createdById !== userId) return false;
  const age = Date.now() - Date.parse(summary.createdAt);
  if (!(age >= 0 && age <= TASK_NOTICE_WINDOW_MS)) return false;

  return !summary.source || summary.source.conversationId === conversationId;
}

export async function publishTaskNotice(conversationId, taskId, context = {}) {
  await mockLatency();
  const id = typeof taskId === "string" ? taskId.trim() : "";
  if (!id || id.length > 64) throw validationError("taskId");
  // A repetição devolve o aviso já gravado, sem conferir a tarefa de novo.
  const existing = chatMock.mockTaskNoticeOf(conversationId, id, context);
  if (existing) return existing;

  const summary = mockTaskSummaryOf(id);
  if (!allowed(summary, String(conversationId), String(context?.userId ?? ""))) {
    throw taskNotFound();
  }

  return chatMock.appendMockTaskNotice(
    conversationId,
    { taskId: summary.id, title: summary.title },
    context,
  ).message;
}

export async function getMessageReference(conversationId, messageId, context = {}) {
  return chatMock.getMessageReference(conversationId, messageId, context);
}
