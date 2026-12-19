import { TASK_FAILURE, taskFailureOf } from "@/features/tasks/task-form-model";
import { ApiRequestError } from "@/services/http/errors";
import { TASK_ERROR_CODES, TASK_STATUS } from "@/services/tasks/tasks-service";

// O que cada pessoa pode fazer na tarefa (SPEC-036, histórias 2 a 5) e como a
// tela trata a recusa de uma alteração.
//
// As regras espelham as do servidor (D5 a D9) só para esconder o que não cabe:
// quem decide é o servidor, que responde 409 `TASK_ACTION_NOT_ALLOWED`
// (constituição, princípio VIII).

/**
 * Ações que a tela mostra para quem vê a tarefa. Na concluída, só Reabrir
 * (DEC-052 q3) e, no lembrete, também Excluir, que a FR-010 não limita ao não
 * concluído.
 *
 * @param {object} task `Task` do contrato.
 * @param {string} userId quem está vendo.
 */
export function taskActionsOf(task, userId) {
  const isCreator = Boolean(userId) && task.createdById === userId;
  // A devolvida não tem responsável: só quem criou age sobre ela (D5).
  const isAssignee = Boolean(userId) && task.assigneeId === userId;
  const isParticipant = isCreator || isAssignee;
  const isDone = task.status === TASK_STATUS.DONE;

  return {
    canChangeProgress: isAssignee && !isDone,
    canComplete: isParticipant && !isDone,
    canReopen: isParticipant && isDone,
    canEdit: isCreator && !isDone,
    canReturn: isAssignee && !task.reminder && !isDone,
    canDelete: isCreator && task.reminder,
  };
}

/** Como a tela trata a falha de uma alteração: as da criação e duas próprias. */
export const TASK_CHANGE_FAILURE = Object.freeze({
  ...TASK_FAILURE,
  /** 404: quem pede deixou de ver a tarefa, ou ela foi excluída. */
  UNAVAILABLE: "unavailable",
  /** 409, 412 e 428: a tela está com a tarefa antiga e a recarrega (D25). */
  CHANGED: "changed",
});

const CHANGED_CODES = new Set([
  TASK_ERROR_CODES.TASK_ACTION_NOT_ALLOWED,
  TASK_ERROR_CODES.PRECONDITION_FAILED,
  TASK_ERROR_CODES.PRECONDITION_REQUIRED,
]);

/** Classifica a falha de uma alteração da tarefa. */
export function taskChangeFailureOf(error) {
  if (error instanceof ApiRequestError) {
    if (error.code === TASK_ERROR_CODES.TASK_NOT_FOUND) return TASK_CHANGE_FAILURE.UNAVAILABLE;
    if (CHANGED_CODES.has(error.code)) return TASK_CHANGE_FAILURE.CHANGED;
  }

  return taskFailureOf(error);
}

/** Avisos da alteração recusada, na lista e no detalhe. */
export const TASK_CHANGE_MESSAGES = Object.freeze({
  // TAR 36.15, sem o nome de quem mudou, que a API não devolve (plan.md,
  // "Pendências").
  [TASK_CHANGE_FAILURE.CHANGED]:
    "Sua mudança não foi salva: a tarefa mudou. A tela já mostra como ela está agora.",
  // PENDENTE (UX/UI): o aviso da tarefa que saiu da vista não está nos frames.
  [TASK_CHANGE_FAILURE.UNAVAILABLE]: "Esta tarefa não está mais disponível.",
});

const samePerson = (person, id) => (person && person.id === id ? person : undefined);

/**
 * A resposta de uma alteração com as pessoas que a tela já tinha: o servidor não
 * as devolve nas alterações (D18).
 */
export function keepTaskPeople(previous, next) {
  const task = { ...next };
  const createdBy = next.createdBy ?? samePerson(previous.createdBy, next.createdById);
  const assignee = next.assignee ?? samePerson(previous.assignee, next.assigneeId);
  if (createdBy) task.createdBy = createdBy;
  if (assignee) task.assignee = assignee;
  if (next.returnInfo) {
    const returnedBy =
      next.returnInfo.returnedBy ??
      samePerson(previous.returnInfo?.returnedBy, next.returnInfo.returnedById);
    task.returnInfo = { ...next.returnInfo, ...(returnedBy ? { returnedBy } : {}) };
  }

  return task;
}
