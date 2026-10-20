import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./job-titles-service.api";
import * as mockImplementation from "./job-titles-service.mock";

// Fachada pública do catálogo de cargos, `GET /job-titles` (ADR-020 e
// TASK-ORG-006). Cargo é `jobTitle`; `role` designa só o papel de autorização.
// As telas do catálogo e do vínculo de cargos ao setor são da TASK-ORG-013.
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

export { JOB_TITLE_STATUS } from "../mocks/fixtures/job-titles-fixtures";
