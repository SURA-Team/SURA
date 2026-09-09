// Fachada publica do servico de permissoes.
//
// Assim como as propriedades, ainda nao ha endpoint real de permissoes. Os dois
// modos usam a lista local de `src/services/mocks/fixtures/permissions-fixtures.js`.
//
// Quando o endpoint existir, criar `permissions-service.api.js` e trocar este
// re-export por `selectServiceImplementation`, como em `auth-service.js`.
export { getUserPermissions } from "./permissions-service.mock";
