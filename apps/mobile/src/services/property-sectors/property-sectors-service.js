// Fachada do setor dentro de uma propriedade (frames PROP 05, 05.1 e 05.2).
//
// O contrato de Estrutura Organizacional ainda não tem essas operações
// (especificação de UX/UI, seção 5.7), então os dois modos usam o mock. Quando
// o contrato as definir, criar `property-sectors-service.api.js` e trocar este
// re-export por `selectServiceImplementation`, como em `properties-service.js`.
import { selectServiceImplementation } from "../service-mode";

/**
 * Diz se as telas do setor na propriedade podem ser abertas. Só no modo mock:
 * no modo API, o setor de uma propriedade real não existe no mock.
 */
export function isPropertySectorDetailAvailable() {
  return selectServiceImplementation(false, true);
}

export {
  exportPropertySectorData,
  exportPropertySectorHistory,
  getPropertySector,
  inactivatePropertySector,
  listPropertySectorHistory,
  listPropertySectorManagerCandidates,
  replacePropertySectorManagers,
} from "./property-sectors-service.mock";
export {
  SECTOR_HISTORY_CHANGE_TYPES,
  SECTOR_HISTORY_PERIODS,
} from "../mocks/fixtures/property-sector-fixtures";
