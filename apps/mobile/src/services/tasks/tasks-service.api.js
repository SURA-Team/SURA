import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";
import { ASSIGNEE_OPTIONS_PAGE_SIZE } from "./tasks-types";

// Implementação real do contrato `gerenciamento-de-tarefas.openapi.yaml`
// (SPEC-035). Quem pergunta não vai para o servidor, que obtém o colaborador e
// as permissões do access token: `context` só existe na assinatura para o mock.
// O cliente HTTP abre o envelope `{ success, data }` e transforma
// `{ success: false, error }` em `ApiRequestError`, com o `code` do contrato.

const IDEMPOTENCY_KEY_HEADER = "Idempotency-Key";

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
