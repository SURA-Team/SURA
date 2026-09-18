// Fachada publica do servico de setores.
//
// O backend ainda nao expoe endpoints de setores, entao, como em propriedades,
// os dois modos usam o dataset local de
// `src/services/mocks/fixtures/sectors-fixtures.js`.
//
// Quando o endpoint existir, criar `sectors-service.api.js` e trocar este
// re-export por `selectServiceImplementation`, como em `auth-service.js`.
// O contrato consumido pelas telas nao muda.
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
