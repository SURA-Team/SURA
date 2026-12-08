import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./tasks-service.api";
import * as mockImplementation from "./tasks-service.mock";

// Fachada do Serviço de Gerenciamento de Tarefas (SPEC-035): `createTask`,
// `getTask` e `listAssigneeOptions` do contrato `gerenciamento-de-tarefas.openapi.yaml`, pela API ou
// pelo mock de cliente (ADR-021).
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

export {
  ASSIGNEE_OPTIONS_PAGE_SIZE,
  ASSIGNEE_SEARCH_MAX_LENGTH,
  ASSIGNEE_SEARCH_MIN_LENGTH,
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_ERROR_CODES,
  TASK_STATUS,
  TASK_TITLE_MAX_LENGTH,
  TASK_VALIDATION_REASONS,
} from "./tasks-types";
