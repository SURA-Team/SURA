import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real de `listRoles`, `getJobTitleRoles` e `replaceJobTitleRoles`,
// do contrato de Usuários (ADR-030). `context` só existe na assinatura para o
// mock.

/** `listRoles`: `{ items, pagination }`, inclusive o `admin`. */
export async function listRoles({ page = 1, pageSize } = {}) {
  return apiRequest(`/roles${toQueryString({ page, pageSize })}`, { authenticated: true });
}

/** `getJobTitleRoles`: `{ jobTitleId, roles }`. */
export async function getJobTitleRoles(jobTitleId) {
  return apiRequest(`/job-title-roles/${encodeURIComponent(jobTitleId)}`, {
    authenticated: true,
  });
}

/** `replaceJobTitleRoles`: lista completa de códigos, sem `If-Match`. */
export async function replaceJobTitleRoles(jobTitleId, { roles }) {
  return apiRequest(`/job-title-roles/${encodeURIComponent(jobTitleId)}`, {
    method: "PUT",
    authenticated: true,
    body: { roles },
  });
}
