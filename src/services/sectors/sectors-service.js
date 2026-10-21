import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./sectors-service.api";
import * as mockImplementation from "./sectors-service.mock";

// Fachada pública do serviço de setores e dos setores do tipo de propriedade
// (TASK-ORG-006). As telas importam sempre este módulo; a escolha entre a API do
// contrato `estrutura-organizacional.openapi.yaml` e o mock acontece aqui.
//
// `context.roles` só é usado pelo mock, que não tem sessão; a API real deriva as
// permissões do access token.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `{ items, pagination }`. `filters`: `presence`, `type` e `status`; sem
 * `status`, os inativos não vêm. `presence` de cada setor é uma lista.
 */
export async function listSectors({ page, pageSize, search, filters, sortOrder } = {}) {
  return implementation().listSectors({ page, pageSize, search, filters, sortOrder });
}

/** `{ metric, items, max }`, só com setores ativos. */
export async function getSectorPresenceRanking({ metric, limit } = {}) {
  return implementation().getSectorPresenceRanking({ metric, limit });
}

/**
 * O relatório em CSV, já baixado: `{ bytes, contentType, fileName }`. Quem chama
 * o entrega ao usuário com `deliverFile` (ADR-018).
 */
export async function exportSectorsReport({ search, filters } = {}) {
  return implementation().exportSectorsReport({ search, filters });
}

/** `{ type, sectors, etag }`, com `sectors` no formato `SectorRef`. */
export async function getPropertyTypeSectors(type) {
  return implementation().getPropertyTypeSectors(type);
}

/**
 * Substitui a lista completa de setores do tipo (ADR-017). `etag` é o da
 * leitura; devolve `{ type, sectors, etag }`.
 */
export async function replacePropertyTypeSectors(type, { sectorIds }, { etag, roles } = {}) {
  return implementation().replacePropertyTypeSectors(type, { sectorIds }, { etag, roles });
}

export { SECTOR_PRESENCE_METRICS } from "./sectors-service.mock";
export {
  SECTOR_PRESENCE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
} from "../mocks/fixtures/sectors-fixtures";
