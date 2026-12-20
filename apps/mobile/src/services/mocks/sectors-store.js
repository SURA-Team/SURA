import { MOCK_SECTOR_PENDING_INVITATIONS, MOCK_SECTORS } from "./fixtures/sectors-fixtures";

// Setores vigentes no mock de cliente (ADR-021): os das fixtures, que são
// congeladas e compartilhadas, mais os cadastrados e editados na execução atual,
// com a versão que vira o `ETag` de `getSector` (ADR-017). Os mocks de setores,
// de propriedades e do setor na propriedade leem daqui, para que um cadastro ou
// uma edição apareça em todos, como no backend. O estado vive só em memória.

const createdSectors = [];
const sectorOverrides = new Map();
const versions = new Map();
// Convites já cancelados, por `<setor>:<propriedade>` (ADR-052).
const cancelledInvitations = new Set();

/** Setores vigentes, os cadastrados na execução primeiro. */
export function allSectorRecords() {
  return [...createdSectors, ...MOCK_SECTORS].map(
    (sector) => sectorOverrides.get(sector.id) ?? sector,
  );
}

export function findSectorRecord(id) {
  return allSectorRecords().find((sector) => sector.id === id);
}

function versionOf(id) {
  return versions.get(id) ?? 1;
}

export function sectorEtagOf(id) {
  return `"${id}-v${versionOf(id)}"`;
}

/** Avança a versão sem mudar o setor: simula outra pessoa salvando antes. */
export function bumpSectorVersion(id) {
  versions.set(id, versionOf(id) + 1);
}

/** Código interno sequencial e nunca reutilizado (RN-ORG-66). */
function nextSectorCode() {
  const sequence = MOCK_SECTORS.length + createdSectors.length + 1;
  return `SET-${String(sequence).padStart(4, "0")}`;
}

/** Grava um setor novo, ativo e sem colaboradores (FEAT-ORG-003). */
export function addSectorRecord({ name, type }) {
  const sector = Object.freeze({
    id: `sector-novo-${createdSectors.length + 1}`,
    code: nextSectorCode(),
    name,
    type,
    collaboratorsCount: 0,
    status: "active",
  });

  createdSectors.unshift(sector);

  return sector;
}

/** Aplica `changes` e avança a versão. */
export function saveSectorRecord(current, changes) {
  const sector = Object.freeze({ ...current, ...changes });

  sectorOverrides.set(sector.id, sector);
  bumpSectorVersion(sector.id);

  return sector;
}

/** `[propriedade, quantidade]` dos convites pendentes do setor nesse alcance. */
function pendingInvitationsOf(sectorId, propertyIds) {
  return Object.entries(MOCK_SECTOR_PENDING_INVITATIONS[sectorId] ?? {}).filter(
    ([propertyId]) =>
      (!propertyIds || propertyIds.includes(propertyId)) &&
      !cancelledInvitations.has(`${sectorId}:${propertyId}`),
  );
}

/**
 * Convites pendentes do setor nas propriedades informadas ou, sem elas, em
 * todas.
 */
export function countSectorInvitations(sectorId, propertyIds) {
  return pendingInvitationsOf(sectorId, propertyIds).reduce(
    (total, [, count]) => total + count,
    0,
  );
}

/** Cancela os convites do mesmo alcance e devolve quantos eram. */
export function cancelSectorInvitations(sectorId, propertyIds) {
  const count = countSectorInvitations(sectorId, propertyIds);

  pendingInvitationsOf(sectorId, propertyIds).forEach(([propertyId]) =>
    cancelledInvitations.add(`${sectorId}:${propertyId}`),
  );

  return count;
}

/** Volta ao estado das fixtures. Usado pelos testes. */
export function resetSectors() {
  createdSectors.length = 0;
  sectorOverrides.clear();
  versions.clear();
  cancelledInvitations.clear();
}
