// Fachada do servico de setores. Sem endpoint no backend, os dois modos usam o
// mock; quando existir, trocar por `selectServiceImplementation`, como em
// `auth-service.js`.
export {
  SECTOR_PRESENCE_METRICS,
  exportSectorsReport,
  getSectorPresenceRanking,
  listSectors,
} from "./sectors-service.mock";
export {
  SECTOR_PRESENCE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
} from "../mocks/fixtures/sectors-fixtures";
