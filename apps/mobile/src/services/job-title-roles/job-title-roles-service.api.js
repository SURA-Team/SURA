import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real dos perfis, das permissões do perfil e dos perfis do cargo,
// do contrato de Usuários (ADR-007 e ADR-030). `context` só existe na assinatura
// para o mock.

/** `listRoles`: `{ items, pagination }`, inclusive o `admin`. */
export async function listRoles({ page = 1, pageSize } = {}) {
  return apiRequest(`/roles${toQueryString({ page, pageSize })}`, { authenticated: true });
}

/** `getRole`: o perfil com as permissões vinculadas. */
export async function getRole(code) {
  return apiRequest(`/roles/${encodeURIComponent(code)}`, { authenticated: true });
}

/** `listPermissions`: `{ items }` do catálogo, sem as descontinuadas. */
export async function listPermissions({ service } = {}) {
  return apiRequest(`/permissions${toQueryString({ service })}`, { authenticated: true });
}

/** `replaceRolePermissions`: lista completa de `{ code, scope? }`. */
export async function replaceRolePermissions(code, { permissions }) {
  return apiRequest(`/roles/${encodeURIComponent(code)}/permissions`, {
    method: "PUT",
    authenticated: true,
    body: { permissions },
  });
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
