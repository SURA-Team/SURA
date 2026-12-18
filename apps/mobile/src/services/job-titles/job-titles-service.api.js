import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do catálogo de cargos, do contrato
// `estrutura-organizacional.openapi.yaml`. O catálogo de cargos tem rota
// própria, `/job-titles`, e `role` fica reservado ao papel de autorização
// (ADR-020). `context` só existe na assinatura para o mock. A edição e a
// inativação de cargo não têm controle otimista (TASK-DOC-042).

/**
 * `listJobTitles`: `status` vai só quando quem chama o informa, sem valor
 * padrão aqui. A lista de cargos sempre o envia, `all` na opção "Todas"; sem
 * ele, como em Vínculos, o servidor não devolve os inativos (SPEC-007, D1).
 * `search` vazio não vai na query.
 */
export async function listJobTitles({
  page = 1,
  pageSize,
  search = "",
  status,
  sectorType,
  descendantOf,
  sortBy,
  sortOrder,
} = {}) {
  return apiRequest(
    `/job-titles${toQueryString({
      page,
      pageSize,
      sortBy,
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

/**
 * `inactivateJobTitle`: sem corpo. Devolve o cargo com o campo `effects`, os
 * convites cancelados (SPEC-010, D19 e D25).
 */
export async function inactivateJobTitle(id) {
  const { data, effects } = await apiRequest(
    `/job-titles/${encodeURIComponent(id)}/inactivate`,
    { method: "POST", authenticated: true, withEffects: true },
  );

  return { ...data, effects };
}

/** `getJobTitleInactivationImpact`: `{ blocked, code, details }` (SPEC-010, FR-017). */
export async function getJobTitleInactivationImpact(id) {
  return apiRequest(`/job-titles/${encodeURIComponent(id)}/inactivation-impact`, {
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
