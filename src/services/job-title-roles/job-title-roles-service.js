import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./job-title-roles-service.api";
import * as mockImplementation from "./job-title-roles-service.mock";

// Fachada pública dos perfis, das permissões do perfil e dos perfis do cargo,
// do contrato de Usuários (ADR-007, ADR-030, TASK-ORG-013 e TASK-ORG-018). O
// cadastro do cargo grava em duas etapas: `createJobTitle`, em Estrutura
// Organizacional, e `replaceJobTitleRoles`, aqui. A edição dos perfis do cargo e
// das permissões do perfil é do menu Vínculos.
//
// `context.roles` só é usado pelo mock, que não tem sessão; a API real deriva as
// permissões do access token.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/** `{ items, pagination }` com perfis no formato `Role`, inclusive o `admin`. */
export async function listRoles(params = {}, context = {}) {
  return implementation().listRoles(params, context);
}

/** O perfil no formato `Role`; o `admin` vem com `protected` e sem permissões. */
export async function getRole(code, context = {}) {
  return implementation().getRole(code, context);
}

/** `{ items }` com o catálogo de permissões (`CatalogPermission`). */
export async function listPermissions(params = {}, context = {}) {
  return implementation().listPermissions(params, context);
}

/** Substitui as permissões do perfil; `permissions` em `{ code, scope? }`. */
export async function replaceRolePermissions(code, { permissions }, context = {}) {
  return implementation().replaceRolePermissions(code, { permissions }, context);
}

/** `{ jobTitleId, roles }`, com `roles` em `{ code, name }`. */
export async function getJobTitleRoles(jobTitleId, context = {}) {
  return implementation().getJobTitleRoles(jobTitleId, context);
}

/** Substitui os perfis do cargo; `roles` são códigos, sem o `admin`. */
export async function replaceJobTitleRoles(jobTitleId, { roles }, context = {}) {
  return implementation().replaceJobTitleRoles(jobTitleId, { roles }, context);
}
