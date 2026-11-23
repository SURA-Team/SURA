import { MOCK_JOB_TITLES } from "./fixtures/job-titles-fixtures";

// Lista de cargos de cada setor no mock de cliente (ADR-021), com a versão que
// vira o `ETag` de `getSectorJobTitles` (ADR-017). Um mesmo cargo do catálogo
// pode constar da lista de vários setores (RN-ORG-201). O ponto de partida são
// os setores que as fixtures de cargos indicam. O estado vive só em memória.

const jobTitleIdsBySector = new Map();
const versionsBySector = new Map();

function initialJobTitleIdsOf(sectorId) {
  return MOCK_JOB_TITLES.filter((jobTitle) => jobTitle.sectorIds.includes(sectorId)).map(
    (jobTitle) => jobTitle.id,
  );
}

/** Identificadores dos cargos do setor, na ordem em que foram gravados. */
export function jobTitleIdsOfSector(sectorId) {
  if (jobTitleIdsBySector.has(sectorId)) return [...jobTitleIdsBySector.get(sectorId)];

  return initialJobTitleIdsOf(sectorId);
}

function versionOf(sectorId) {
  return versionsBySector.get(sectorId) ?? 1;
}

export function sectorJobTitlesEtagOf(sectorId) {
  return `"${sectorId}-job-titles-v${versionOf(sectorId)}"`;
}

export function replaceJobTitleIdsOfSector(sectorId, jobTitleIds) {
  jobTitleIdsBySector.set(sectorId, [...jobTitleIds]);
  versionsBySector.set(sectorId, versionOf(sectorId) + 1);
}

/**
 * Setores cuja lista contém o cargo, entre os informados. Base do filtro
 * `sectorType` de `listJobTitles` (TASK-ORG-017).
 */
export function sectorIdsListingJobTitle(jobTitleId, sectorIds) {
  return sectorIds.filter((sectorId) => jobTitleIdsOfSector(sectorId).includes(jobTitleId));
}

/** Volta ao estado das fixtures. Usado pelos testes. */
export function resetSectorJobTitles() {
  jobTitleIdsBySector.clear();
  versionsBySector.clear();
}
