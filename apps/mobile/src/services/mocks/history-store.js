import {
  MOCK_HISTORY_ACTOR,
  buildCreatedHistory,
  buildJobTitleHistory,
  buildPropertyHistory,
  buildPropertySectorHistory,
  buildSectorHistory,
  managersChange,
} from "./fixtures/history-fixtures";
import { MOCK_JOB_TITLES } from "./fixtures/job-titles-fixtures";
import { MOCK_PROPERTIES } from "./fixtures/properties-fixtures";
import { buildSectorTeam } from "./fixtures/property-sector-fixtures";
import { MOCK_SECTORS } from "./fixtures/sectors-fixtures";
import { HISTORY_ACTIONS } from "../history/history-constants";
import { findJobTitleRecord } from "./job-titles-store";
import { propertyTypesOfSector } from "./property-type-sectors-store";
import { jobTitleIdsOfSector, sectorIdsListingJobTitle } from "./sector-job-titles-store";
import { allSectorRecords, findSectorRecord } from "./sectors-store";

// Histórico da estrutura no modo mock (SPEC-012): os itens de cada registro são
// gerados na primeira leitura e ficam na memória, para a paginação e os filtros
// verem sempre os mesmos. Só a troca de responsáveis do setor na propriedade
// acrescenta item na execução; as demais operações do mock não gravam histórico.

const histories = new Map();
let recordedCount = 0;

/** Os itens do registro, gerados uma vez. */
function historyOf(subject, build) {
  if (!histories.has(subject)) histories.set(subject, build());
  return histories.get(subject);
}

function isFixture(fixtures, id) {
  return fixtures.some((record) => record.id === id);
}

export function propertyHistoryOf(property) {
  return historyOf(`property:${property.id}`, () =>
    isFixture(MOCK_PROPERTIES, property.id)
      ? buildPropertyHistory(property)
      : buildCreatedHistory(property.id),
  );
}

export function sectorHistoryOf(sector) {
  return historyOf(`sector:${sector.id}`, () =>
    isFixture(MOCK_SECTORS, sector.id)
      ? buildSectorHistory(sector, {
          jobTitles: jobTitleIdsOfSector(sector.id).map(findJobTitleRecord).filter(Boolean),
          propertyTypes: propertyTypesOfSector(sector.id),
        })
      : buildCreatedHistory(sector.id),
  );
}

export function jobTitleHistoryOf(jobTitle) {
  return historyOf(`jobTitle:${jobTitle.id}`, () =>
    isFixture(MOCK_JOB_TITLES, jobTitle.id)
      ? buildJobTitleHistory(jobTitle, {
          parent: jobTitle.parentJobTitleId ? findJobTitleRecord(jobTitle.parentJobTitleId) : null,
          sectors: sectorIdsListingJobTitle(
            jobTitle.id,
            allSectorRecords().map((sector) => sector.id),
          )
            .map(findSectorRecord)
            .filter(Boolean),
        })
      : buildCreatedHistory(jobTitle.id),
  );
}

function propertySectorItemsOf(property, sector) {
  const subject = `${property.id}:${sector.id}`;

  return historyOf(`propertySector:${subject}`, () =>
    buildPropertySectorHistory(subject, {
      team: buildSectorTeam(property.id, sector, 3),
      isInactive: property.status === "inactive",
    }),
  );
}

/** Itens do setor e as trocas de responsáveis dele na propriedade, juntos. */
export function propertySectorHistoryOf(property, sector) {
  return [
    ...propertySectorItemsOf(property, sector),
    ...sectorHistoryOf(findSectorRecord(sector.id) ?? sector),
  ].sort((a, b) => Date.parse(b.occurredAt) - Date.parse(a.occurredAt));
}

/**
 * Grava a troca de responsáveis do setor na propriedade, com as listas `{ id,
 * name }` antes e depois e o principal na primeira posição.
 */
export function recordPropertySectorManagers(property, sector, previous, next) {
  recordedCount += 1;
  propertySectorItemsOf(property, sector).unshift({
    id: `history-${property.id}:${sector.id}-novo-${recordedCount}`,
    occurredAt: new Date().toISOString(),
    action: HISTORY_ACTIONS.MANAGERS_CHANGED,
    actor: { ...MOCK_HISTORY_ACTOR },
    changes: [managersChange(previous, next)],
    reason: null,
  });
}

/** Volta ao estado das fixtures. Usado pelos testes. */
export function resetHistory() {
  histories.clear();
  recordedCount = 0;
}
