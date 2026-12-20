import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import {
  ASSIGNEE_OPTIONS_PAGE_SIZE,
  MY_TASKS_PAGE_SIZE,
  TASK_SEARCH_PAGE_SIZE,
  TASK_SEARCH_SCOPES,
  TASK_SECTIONS,
  TEAM_MEMBER_TASKS_PAGE_SIZE,
} from "./tasks-types";

// Implementação real do contrato `gerenciamento-de-tarefas.openapi.yaml`
// (SPEC-035, SPEC-036 e SPEC-039). Quem pergunta não vai para o servidor, que obtém o colaborador e
// as permissões do access token: `context` só existe na assinatura para o mock.
// O cliente HTTP abre o envelope `{ success, data }` e transforma
// `{ success: false, error }` em `ApiRequestError`, com o `code` do contrato.

const IDEMPOTENCY_KEY_HEADER = "Idempotency-Key";

/**
 * `If-Match` com a `version` do corpo da resposta anterior, no formato do `ETag`
 * (ADR-017). Sem versão, o cabeçalho não vai, e o servidor responde 428.
 */
function ifMatch(version) {
  return version === undefined ? undefined : { "If-Match": `"v${version}"` };
}

/** `createTask`: cria a tarefa (201) ou devolve a já criada pela mesma chave (200). */
export async function createTask(input, idempotencyKey) {
  return apiRequest("/tasks", {
    method: "POST",
    authenticated: true,
    headers: { [IDEMPOTENCY_KEY_HEADER]: idempotencyKey },
    body: input,
  });
}

/** `getTask`: a tarefa no formato `Task`. */
export async function getTask(taskId) {
  return apiRequest(`/tasks/${encodeURIComponent(taskId)}`, { authenticated: true });
}

/** `listMyTasks`: página de um bloco, com `items`, `counts` e `pagination`. */
export async function listMyTasks({
  box,
  section = TASK_SECTIONS.OPEN,
  page = 1,
  pageSize = MY_TASKS_PAGE_SIZE,
} = {}) {
  return apiRequest(`/tasks${toQueryString({ box, section, page, pageSize })}`, {
    authenticated: true,
  });
}

/** `updateTask`: só os campos enviados mudam; `null` limpa descrição, prazo ou hora. */
export async function updateTask(taskId, changes, version) {
  return apiRequest(`/tasks/${encodeURIComponent(taskId)}`, {
    method: "PATCH",
    authenticated: true,
    headers: ifMatch(version),
    body: changes,
  });
}

/** `changeTaskStatus`: muda o andamento, conclui ou reabre. */
export async function changeTaskStatus(taskId, status, version) {
  return apiRequest(`/tasks/${encodeURIComponent(taskId)}/status`, {
    method: "PUT",
    authenticated: true,
    headers: ifMatch(version),
    body: { status },
  });
}

/** `returnTask`: 204, sem corpo, porque quem devolve deixa de ver a tarefa. */
export async function returnTask(taskId, reason, version) {
  await apiRequest(`/tasks/${encodeURIComponent(taskId)}/return`, {
    method: "POST",
    authenticated: true,
    headers: ifMatch(version),
    body: { reason },
  });
}

/** `deleteTask`: exclui o lembrete; 204, sem corpo. */
export async function deleteTask(taskId, version) {
  await apiRequest(`/tasks/${encodeURIComponent(taskId)}`, {
    method: "DELETE",
    authenticated: true,
    headers: ifMatch(version),
  });
}

/** `listAssigneeOptions`: página de `AssigneeOption`; sem `search`, todos os colegas. */
export async function listAssigneeOptions({
  search = "",
  page = 1,
  pageSize = ASSIGNEE_OPTIONS_PAGE_SIZE,
} = {}) {
  return apiRequest(
    `/tasks/assignee-options${toQueryString({ search: search.trim(), page, pageSize })}`,
    { authenticated: true },
  );
}

// --- Painel da equipe (SPEC-038) ---------------------------------------------

/** `getTeamAccess`: `{ isManager }`, para a entrada do painel (TAR 38.07). */
export async function getTeamAccess() {
  return apiRequest("/tasks/team/access", { authenticated: true });
}

/**
 * `getTeamPanel`: `{ indicators, units, members, generatedAt }`. `propertyId` e
 * `sectorId` filtram por uma unidade do gestor; `sectorId` exige `propertyId`.
 */
export async function getTeamPanel({ propertyId, sectorId } = {}) {
  return apiRequest(`/tasks/team${toQueryString({ propertyId, sectorId })}`, {
    authenticated: true,
  });
}

/** `listTeamMemberTasks`: página das tarefas de uma pessoa da equipe, como `listMyTasks`. */
export async function listTeamMemberTasks(
  userId,
  { section = TASK_SECTIONS.OPEN, page = 1, pageSize = TEAM_MEMBER_TASKS_PAGE_SIZE } = {},
) {
  return apiRequest(
    `/tasks/team/members/${encodeURIComponent(userId)}/tasks${toQueryString({
      section,
      page,
      pageSize,
    })}`,
    { authenticated: true },
  );
}


/**
 * `searchTasks`: página de `TaskSearchItem`. `status` é uma lista e vai
 * repetido; os filtros ausentes não vão.
 */
export async function searchTasks({
  q,
  scope = TASK_SEARCH_SCOPES.MINE,
  status = [],
  assigneeId,
  due,
  dueFrom,
  dueTo,
  page = 1,
  pageSize = TASK_SEARCH_PAGE_SIZE,
} = {}) {
  const query = toQueryString({ q, scope, status, assigneeId, due, dueFrom, dueTo, page, pageSize });

  return apiRequest(`/tasks/search${query}`, { authenticated: true });
}

/** `listSearchAssignees`: as pessoas do filtro de responsável, pelo nome. */
export async function listSearchAssignees({
  scope = TASK_SEARCH_SCOPES.MINE,
  search = "",
  page = 1,
  pageSize = TASK_SEARCH_PAGE_SIZE,
} = {}) {
  return apiRequest(
    `/tasks/search/assignees${toQueryString({ scope, search: search.trim(), page, pageSize })}`,
    { authenticated: true },
  );
}
