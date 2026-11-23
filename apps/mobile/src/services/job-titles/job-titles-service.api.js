import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do catálogo de cargos, do contrato
// `estrutura-organizacional.openapi.yaml`. O catálogo de cargos tem rota
// própria, `/job-titles`, e `role` fica reservado ao papel de autorização
// (ADR-020). `context` só existe na assinatura para o mock. A edição e a
// inativação de cargo não têm controle otimista (TASK-DOC-042).

/** `listJobTitles`: sem `status`, o servidor não devolve os inativos. */
export async function listJobTitles({
  page = 1,
  pageSize,
  search = "",
  status,
  sectorType,
  descendantOf,
  sortOrder,
} = {}) {
  return apiRequest(
    `/job-titles${toQueryString({
      page,
      pageSize,
      sortOrder,
      descendantOf,
      status,
      search: search.trim(),
      sectorType,
    })}`,
    { authenticated: true },
  );
}

/** `getJobTitle`: o cargo, ativo ou inativo. */
export async function getJobTitle(id) {
  return apiRequest(`/job-titles/${encodeURIComponent(id)}`, { authenticated: true });
}

/** `createJobTitle`: `input` no formato de `JobTitleInput`. */
export async function createJobTitle(input) {
  return apiRequest("/job-titles", {
    method: "POST",
    authenticated: true,
    body: input,
  });
}

/** `updateJobTitle`: `input` no formato de `JobTitleInput`, sem `If-Match`. */
export async function updateJobTitle(id, input) {
  return apiRequest(`/job-titles/${encodeURIComponent(id)}`, {
    method: "PUT",
    authenticated: true,
    body: input,
  });
}

/** `updateJobTitleParent`: só `parentJobTitleId`, obrigatório e `null` no topo. */
export async function updateJobTitleParent(id, { parentJobTitleId }) {
  return apiRequest(`/job-titles/${encodeURIComponent(id)}/parent`, {
    method: "PUT",
    authenticated: true,
    body: { parentJobTitleId: parentJobTitleId ?? null },
  });
}

/** `inactivateJobTitle`: sem corpo. */
export async function inactivateJobTitle(id) {
  return apiRequest(`/job-titles/${encodeURIComponent(id)}/inactivate`, {
    method: "POST",
    authenticated: true,
  });
}

/** `activateJobTitle`: sem corpo e sem `If-Match` (o cargo não tem controle otimista). */
export async function activateJobTitle(id) {
  return apiRequest(`/job-titles/${encodeURIComponent(id)}/activate`, {
    method: "POST",
    authenticated: true,
  });
}
