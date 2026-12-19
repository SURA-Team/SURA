import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./tasks-service.api";
import * as mockImplementation from "./tasks-service.mock";

// Fachada do Serviço de Gerenciamento de Tarefas: `createTask`, `getTask` e
// `listAssigneeOptions` (SPEC-035), `listMyTasks`, `updateTask`,
// `changeTaskStatus`, `returnTask` e `deleteTask` (SPEC-036) e `getTeamAccess`,
// `getTeamPanel` e `listTeamMemberTasks` (SPEC-038) do contrato
// `gerenciamento-de-tarefas.openapi.yaml`, pela API ou pelo mock de cliente
// (ADR-021).
//
// As alterações levam a `version` da última leitura da tarefa ou do item da
// lista (ADR-017). Com a versão antiga, `PRECONDITION_FAILED` (412); quem deixou
// de ver a tarefa recebe `TASK_NOT_FOUND` (404); a ação que não cabe a quem pede,
// `TASK_ACTION_NOT_ALLOWED` (409).
//
// O último argumento é o contexto de quem pergunta (`{ roles, userId }`). No
// backend real ele sai do token; o mock o recebe por parâmetro porque não tem
// sessão para consultar. O atraso (`overdue`) e o lembrete (`reminder`) que
// valem são os da resposta (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `input`: `TaskInput` (`{ title, description?, assigneeId?, dueDate?,
 * dueTime?, source? }`). `idempotencyKey` é a chave gerada ao abrir o
 * formulário e mantida nas novas tentativas (D8): o pedido repetido devolve a
 * tarefa já criada. Devolve a tarefa no formato `Task`.
 */
export async function createTask(input, idempotencyKey, context = {}) {
  return implementation().createTask(input, idempotencyKey, context);
}

/** A tarefa no formato `Task`; para quem não a vê, `TASK_NOT_FOUND`. */
export async function getTask(taskId, context = {}) {
  return implementation().getTask(taskId, context);
}

/**
 * `listAssigneeOptions`: colegas ativos da propriedade de quem pede, sem ele
 * mesmo, no formato `{ items: AssigneeOption[], pagination }`. `search` de 2 a
 * 100 caracteres; a busca vazia ou só com espaços não vai.
 */
export async function listAssigneeOptions(params = {}, context = {}) {
  return implementation().listAssigneeOptions(params, context);
}

/**
 * Uma página de um bloco de Minhas tarefas, no formato `{ items: TaskListItem[],
 * counts, pagination }`. `box` é um de `TASK_BOXES`; `section`, um de
 * `TASK_SECTIONS`, com as abertas por padrão. O grupo de cada item (`dueGroup`),
 * a ordem e as contagens são do servidor.
 */
export async function listMyTasks(params = {}, context = {}) {
  return implementation().listMyTasks(params, context);
}

/**
 * Edita a tarefa, só por quem a criou. `changes`: `TaskUpdateInput`, só com os
 * campos que mudam. A resposta vem sem as pessoas (D18).
 */
export async function updateTask(taskId, changes, version, context = {}) {
  return implementation().updateTask(taskId, changes, version, context);
}

/** Muda o status, conclui ou reabre. A resposta vem sem as pessoas (D18). */
export async function changeTaskStatus(taskId, status, version, context = {}) {
  return implementation().changeTaskStatus(taskId, status, version, context);
}

/** Devolve a tarefa recebida a quem a criou, com o motivo. Não devolve nada. */
export async function returnTask(taskId, reason, version, context = {}) {
  return implementation().returnTask(taskId, reason, version, context);
}

/** Exclui o lembrete de quem pede. Não devolve nada. */
export async function deleteTask(taskId, version, context = {}) {
  return implementation().deleteTask(taskId, version, context);
}

/** `getTeamAccess` (SPEC-038): `{ isManager }`, só para mostrar a entrada do painel. */
export async function getTeamAccess(context = {}) {
  return implementation().getTeamAccess(context);
}

/**
 * `getTeamPanel` (SPEC-038): indicadores, unidades e pessoas da equipe de quem
 * pede, com o filtro opcional `{ propertyId, sectorId }`. Quem não é gestor de
 * ninguém recebe `TASK_TEAM_NOT_MANAGER` (403).
 */
export async function getTeamPanel(params = {}, context = {}) {
  return implementation().getTeamPanel(params, context);
}

/**
 * `listTeamMemberTasks` (SPEC-038): as tarefas atribuídas a uma pessoa da
 * equipe, no formato de `listMyTasks`, só para leitura. A pessoa que não é da
 * equipe recebe `TASK_NOT_FOUND`.
 */
export async function listTeamMemberTasks(userId, params = {}, context = {}) {
  return implementation().listTeamMemberTasks(userId, params, context);
}

export {
  ASSIGNEE_OPTIONS_PAGE_SIZE,
  ASSIGNEE_SEARCH_MAX_LENGTH,
  ASSIGNEE_SEARCH_MIN_LENGTH,
  MY_TASKS_PAGE_SIZE,
  TASK_BOXES,
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_DUE_GROUPS,
  TASK_ERROR_CODES,
  TASK_RETURN_REASON_MAX_LENGTH,
  TASK_SECTIONS,
  TASK_STATUS,
  TASK_TITLE_MAX_LENGTH,
  TASK_VALIDATION_REASONS,
  TEAM_MEMBER_TASKS_PAGE_SIZE,
} from "./tasks-types";
