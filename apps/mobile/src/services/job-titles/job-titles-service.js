import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./job-titles-service.api";
import * as mockImplementation from "./job-titles-service.mock";

// Fachada pública do catálogo de cargos, `/job-titles` (ADR-020, TASK-ORG-006 e
// TASK-ORG-013). Cargo é `jobTitle`; `role` designa só o papel de autorização.
// A tela do vínculo de cargos ao setor é do menu Vínculos (TASK-DOC-043).
//
// `context.roles` só é usado pelo mock, que não tem sessão; a API real deriva as
// permissões do access token.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `{ items, pagination }`, com itens no formato `JobTitle`. Filtros: `search`
 * (trecho do nome), `status`, `sectorType` e `descendantOf`.
 */
export async function listJobTitles(params = {}, context = {}) {
  return implementation().listJobTitles(params, context);
}

/** O cargo no formato `JobTitle`. */
export async function getJobTitle(id, context = {}) {
  return implementation().getJobTitle(id, context);
}

/** `input` no formato de `JobTitleInput`; devolve o cargo criado. */
export async function createJobTitle(input, context = {}) {
  return implementation().createJobTitle(input, context);
}

/** `input` no formato de `JobTitleInput`; devolve o cargo atualizado. */
export async function updateJobTitle(id, input, context = {}) {
  return implementation().updateJobTitle(id, input, context);
}

/**
 * Define o cargo superior (`PUT /job-titles/{id}/parent`, ADR-030): só ele muda,
 * sem nome nem descrição. `parentJobTitleId` `null` põe o cargo no topo.
 */
export async function updateJobTitleParent(id, { parentJobTitleId }, context = {}) {
  return implementation().updateJobTitleParent(id, { parentJobTitleId }, context);
}

/**
 * Devolve o cargo inativado, com os convites cancelados em
 * `effects.cancelledInvitationsCount` (SPEC-010, D19 e D25).
 */
export async function inactivateJobTitle(id, context = {}) {
  return implementation().inactivateJobTitle(id, context);
}

/**
 * Consulta prévia da inativação (SPEC-010, FR-017): `{ blocked, code, details }`,
 * com o mesmo `details` da recusa, inclusive sem bloqueio.
 */
export async function getJobTitleInactivationImpact(id, context = {}) {
  return implementation().getJobTitleInactivationImpact(id, context);
}

/** Devolve o cargo reativado (TASK-ORG-024). */
export async function activateJobTitle(id, context = {}) {
  return implementation().activateJobTitle(id, context);
}

export { JOB_TITLE_STATUS } from "../mocks/fixtures/job-titles-fixtures";
