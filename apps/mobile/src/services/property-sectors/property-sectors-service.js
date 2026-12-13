import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./property-sectors-service.api";
import * as mockImplementation from "./property-sectors-service.mock";

// Fachada do setor dentro de uma propriedade (SPEC-009, pesquisa D9; frames
// PROP 05 e 05.1). As telas importam sempre este módulo; a escolha entre a API
// do contrato `estrutura-organizacional.openapi.yaml` e o mock acontece aqui.
//
// `context.roles` só é usado pelo mock, que não tem sessão; a API real deriva as
// permissões do access token.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `{ propertyId, sector, link, managers, reference, collaboratorsCount,
 * jobTitles, etag }`.
 */
export async function getPropertySector(propertyId, sectorId) {
  return implementation().getPropertySector(propertyId, sectorId);
}

/** `{ propertyId, sectorId, managers, reference, etag }`. */
export async function getPropertySectorManagers(propertyId, sectorId) {
  return implementation().getPropertySectorManagers(propertyId, sectorId);
}

/**
 * Substitui a lista completa de responsáveis, `[{ userId, primary }]`, com o
 * `ETag` lido em `If-Match`. Devolve `{ managers, reference, etag, ... }`.
 */
export async function replacePropertySectorManagers(
  propertyId,
  sectorId,
  { managers } = {},
  { etag, roles } = {},
) {
  return implementation().replacePropertySectorManagers(
    propertyId,
    sectorId,
    { managers },
    { etag, roles },
  );
}

/** Colaboradores do setor na propriedade: `{ items, pagination }`. */
export async function listPropertySectorCollaborators(
  propertyId,
  sectorId,
  { page, pageSize, search } = {},
) {
  return implementation().listPropertySectorCollaborators(propertyId, sectorId, {
    page,
    pageSize,
    search,
  });
}

/**
 * Se o histórico do setor na propriedade pode ser aberto: só no modo mock. No
 * modo API, "Ver histórico" fica oculto até a SPEC-012 (DEC-020).
 */
export function isPropertySectorHistoryAvailable() {
  return selectServiceImplementation(false, true);
}

// O histórico continua só no mock (DEC-020).
export {
  exportPropertySectorHistory,
  listPropertySectorHistory,
} from "./property-sectors-service.mock";
export {
  SECTOR_HISTORY_CHANGE_TYPES,
  SECTOR_HISTORY_PERIODS,
} from "../mocks/fixtures/property-sector-fixtures";
