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
export async function listSectors({ page, pageSize, search, filters, sortBy, sortOrder } = {}) {
  return implementation().listSectors({ page, pageSize, search, filters, sortBy, sortOrder });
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
 * leitura; devolve `{ type, sectors, etag, effects }`, com os convites
 * cancelados em `effects.cancelledInvitationsCount` (SPEC-010, D19).
 */
export async function replacePropertyTypeSectors(type, { sectorIds }, { etag, roles } = {}) {
  return implementation().replacePropertyTypeSectors(type, { sectorIds }, { etag, roles });
}

/**
 * Consulta prévia da retirada (SPEC-010, FR-017). `sectorIds` são os setores que
 * sairiam da lista, e não a lista pretendida; devolve `{ blocked, code, details }`,
 * com o mesmo `details` da recusa, inclusive sem bloqueio.
 */
export async function getPropertyTypeSectorsRemovalImpact(type, { sectorIds }, context = {}) {
  return implementation().getPropertyTypeSectorsRemovalImpact(type, { sectorIds }, context);
}

/** `{ types }`, cada um com `{ label, value }`. */
export async function getSectorFormOptions() {
  return implementation().getSectorFormOptions();
}

/** `{ sector, etag }`. */
export async function getSector(id) {
  return implementation().getSector(id);
}

/** `input`: `{ name, type }`. Devolve o setor criado (TASK-ORG-013). */
export async function createSector(input, context = {}) {
  return implementation().createSector(input, context);
}

/** `input` no formato de `SectorUpdateInput`; devolve `{ sector, etag }`. */
export async function updateSector(id, input, { etag, roles } = {}) {
  return implementation().updateSector(id, input, { etag, roles });
}

/**
 * Devolve `{ sector, etag, effects }`, com os convites cancelados em
 * `effects.cancelledInvitationsCount` (SPEC-010, D19).
 */
export async function inactivateSector(id, { etag, roles } = {}) {
  return implementation().inactivateSector(id, { etag, roles });
}

/**
 * Consulta prévia da inativação (SPEC-010, FR-017): `{ blocked, code, details }`,
 * com o mesmo `details` da recusa, inclusive sem bloqueio.
 */
export async function getSectorInactivationImpact(id, context = {}) {
  return implementation().getSectorInactivationImpact(id, context);
}

/** Reativa o setor inativo (TASK-ORG-024); devolve `{ sector, etag }`. */
export async function activateSector(id, { etag, roles } = {}) {
  return implementation().activateSector(id, { etag, roles });
}

/**
 * "Gestão por unidade" (SPEC-011): `{ items, pagination }`, cada item com
 * `property`, `primaryManager` (só com principal) e `teamCount` (nulo quando o
 * Serviço de Usuários não responde). `filters`: `status` e `region`.
 */
export async function listSectorPropertyManagement(sectorId, query = {}, context = {}) {
  return implementation().listSectorPropertyManagement(sectorId, query, context);
}

/**
 * `{ sectorId, jobTitles, etag }`. A tela da lista de cargos do setor é do
 * menu Vínculos (TASK-DOC-043).
 */
export async function getSectorJobTitles(id) {
  return implementation().getSectorJobTitles(id);
}

/**
 * Substitui a lista completa de cargos do setor (RN-ORG-201). `etag` é o de
 * `getSectorJobTitles`; devolve `{ sectorId, jobTitles, etag, effects }`, com os
 * convites cancelados em `effects.cancelledInvitationsCount` (SPEC-010, D19).
 */
export async function replaceSectorJobTitles(id, { jobTitleIds }, { etag, roles } = {}) {
  return implementation().replaceSectorJobTitles(id, { jobTitleIds }, { etag, roles });
}

/**
 * Consulta prévia da retirada (SPEC-010, FR-017). `jobTitleIds` são os cargos que
 * sairiam da lista, e não a lista pretendida; devolve `{ blocked, code, details }`,
 * com o mesmo `details` da recusa, inclusive sem bloqueio.
 */
export async function getSectorJobTitlesRemovalImpact(id, { jobTitleIds }, context = {}) {
  return implementation().getSectorJobTitlesRemovalImpact(id, { jobTitleIds }, context);
}

export { SECTOR_PRESENCE_METRICS } from "./sectors-service.mock";
export {
  SECTOR_PRESENCE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
} from "../mocks/fixtures/sectors-fixtures";
