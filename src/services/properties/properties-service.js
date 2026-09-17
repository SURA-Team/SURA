// Fachada publica do servico de propriedades.
//
// O backend ainda nao expoe um endpoint de propriedades (ver
// `docs/api-contract.md`), entao nao existe implementacao real para alternar:
// os dois modos usam o dataset local, agora organizado em
// `src/services/mocks/fixtures/properties-fixtures.js`.
//
// Quando o endpoint existir, criar `properties-service.api.js` e trocar este
// re-export por `selectServiceImplementation`, como em `auth-service.js`.
// O contrato consumido pelas telas nao muda.
export {
  MANAGER_SEARCH_DEFAULT_LIMIT,
  createProperty,
  getPropertyById,
  getPropertyFormOptions,
  inactivateLinkedUsers,
  inactivateProperty,
  listProperties,
  listPropertyLinkedUsers,
  moveLinkedUsers,
  searchPropertyManagers,
  updateProperty,
} from "./properties-service.mock";
export {
  PROPERTY_STATUS,
  PROPERTY_STATUS_LABELS,
  PROPERTY_STATUS_VALUES,
  isPropertyStatus,
} from "./property-status";
