import { mockLatency } from "../mocks/mock-latency";
import {
  findGrantsByRoles,
  findPermissionsByRoles,
} from "../mocks/fixtures/permissions-fixtures";

/**
 * Permissoes do usuario da sessao atual.
 *
 * O endpoint real vai derivar os papeis do proprio token e ignorar qualquer
 * coisa enviada pelo cliente; aqui eles chegam por parametro porque o mock nao
 * tem sessao para consultar. Sem papeis, cai no perfil comum.
 */
export async function getUserPermissions({ roles } = {}) {
  await mockLatency();

  return findPermissionsByRoles(roles);
}

/** Concessões do usuário da sessão, `{ code, scope? }`; no mock, sem escopo. */
export async function getUserGrants({ roles } = {}) {
  await mockLatency();

  return findGrantsByRoles(roles);
}
