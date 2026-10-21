import { sectorsOfType } from "./fixtures/properties-fixtures";
import { MOCK_SECTORS } from "./fixtures/sectors-fixtures";

// Setores vigentes de cada tipo de propriedade no mock de cliente (ADR-021), com
// a versão que vira o `ETag` de `getPropertyTypeSectors` (ADR-017). Os mocks de
// propriedades, de setores e do setor na propriedade leem daqui, para que uma
// substituição apareça em todos, como no backend. O estado vive só em memória.

export const PROPERTY_TYPES = Object.freeze(["hotel", "headquarters"]);

const sectorIdsByType = new Map();
const versionsByType = new Map();

export function isPropertyType(type) {
  return PROPERTY_TYPES.includes(type);
}

/** Identificadores vigentes do tipo, na ordem em que foram gravados. */
export function sectorIdsOfType(type) {
  if (sectorIdsByType.has(type)) return [...sectorIdsByType.get(type)];

  return sectorsOfType(type).map((sector) => sector.id);
}

/** Setores vigentes do tipo no formato `SectorRef` (`{ id, name }`). */
export function sectorRefsOfType(type) {
  return sectorIdsOfType(type)
    .map((id) => MOCK_SECTORS.find((sector) => sector.id === id))
    .filter(Boolean)
    .map((sector) => ({ id: sector.id, name: sector.name }));
}

/** Versão inteira por tipo, incrementada a cada substituição (ADR-017). */
export function sectorsVersionOfType(type) {
  return versionsByType.get(type) ?? 1;
}

export function sectorsEtagOfType(type) {
  return `"${type}-sectors-v${sectorsVersionOfType(type)}"`;
}

export function replaceSectorIdsOfType(type, sectorIds) {
  sectorIdsByType.set(type, [...sectorIds]);
  versionsByType.set(type, sectorsVersionOfType(type) + 1);
}

/** Tipos de propriedade aos quais o setor está vinculado. */
export function propertyTypesOfSector(sectorId) {
  return PROPERTY_TYPES.filter((type) => sectorIdsOfType(type).includes(sectorId));
}

/** Volta ao estado das fixtures. Usado pelos testes. */
export function resetPropertyTypeSectors() {
  sectorIdsByType.clear();
  versionsByType.clear();
}
