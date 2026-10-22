import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./job-title-roles-service.api";
import * as mockImplementation from "./job-title-roles-service.mock";

// Fachada pública dos perfis e dos perfis do cargo, do contrato de Usuários
// (ADR-030 e TASK-ORG-013). O cadastro do cargo grava em duas etapas:
// `createJobTitle`, em Estrutura Organizacional, e `replaceJobTitleRoles`, aqui.
// A edição dos perfis do cargo é do menu Vínculos (TASK-ORG-018).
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

/** `{ jobTitleId, roles }`, com `roles` em `{ code, name }`. */
export async function getJobTitleRoles(jobTitleId, context = {}) {
  return implementation().getJobTitleRoles(jobTitleId, context);
}

/** Substitui os perfis do cargo; `roles` são códigos, sem o `admin`. */
export async function replaceJobTitleRoles(jobTitleId, { roles }, context = {}) {
  return implementation().replaceJobTitleRoles(jobTitleId, { roles }, context);
}
