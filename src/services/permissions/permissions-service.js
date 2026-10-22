// Fachada publica do servico de permissoes.
//
// Assim como as propriedades, ainda nao ha endpoint real de permissoes. Os dois
// modos usam a lista local de `src/services/mocks/fixtures/permissions-fixtures.js`.
//
// Quando o endpoint existir, criar `permissions-service.api.js` e trocar este
// re-export por `selectServiceImplementation`, como em `auth-service.js`.
export { getUserPermissions } from "./permissions-service.mock";
export { ROLES, hasRole, isAdmin } from "./roles";

// Vocabulario de permissoes que o app conhece. Quem decide quais delas o usuario
// tem e o backend: a interface apenas esconde o que nao foi concedido, e o
// servidor continua sendo quem recusa a operacao.
export const PERMISSIONS = Object.freeze({
  PROPERTIES_READ: "structures.properties.read",
  PROPERTIES_CREATE: "structures.properties.create",
  PROPERTIES_UPDATE: "structures.properties.update",
  SECTORS_READ: "structures.sectors.read",
  SECTORS_CREATE: "structures.sectors.create",
  SECTORS_UPDATE: "structures.sectors.update",
  // Nome do ADR-017 aprovado. O docs-sura#126 (TASK-DOC-045), ainda sem merge,
  // o renomeia para `structures.propertyTypeSectors.update`.
  PROPERTY_TYPE_SECTORS_UPDATE: "structures.propertyTypes.sectors.update",
  // Lista de cargos do setor (`replaceSectorJobTitles`). A tela fica no menu
  // Vínculos (TASK-DOC-043); a TASK-ORG-013 só tem o serviço.
  SECTOR_JOB_TITLES_UPDATE: "structures.sectors.jobTitles.update",
  JOB_TITLES_READ: "structures.jobTitles.read",
  JOB_TITLES_CREATE: "structures.jobTitles.create",
  // Edição, ativação e inativação de cargo. Desenho provisório do contrato.
  JOB_TITLES_UPDATE: "structures.jobTitles.update",
  // Perfis e perfis do cargo, do contrato de Usuarios (ADR-030). O cadastro de
  // cargo usa as duas para oferecer e gravar os perfis.
  ROLES_READ: "users.roles.read",
  JOB_TITLE_ROLES_UPDATE: "users.jobTitleRoles.update",
  // Usuarios, conforme o contrato de Usuarios (`x-sura-permissao`).
  USERS_READ: "users.users.read",
  USERS_INACTIVATE: "users.users.inactivate",
  USERS_INVITATIONS_CREATE: "users.invitations.create",
  // CPF e endereco de outro usuario. Sem ela, o servidor omite os campos.
  USERS_PERSONAL_DATA_READ: "users.personalData.read",
  // Arquivos, conforme o contrato de Arquivos (`x-sura-permissao`).
  FILES_READ: "files.files.read",
  FILES_CREATE: "files.files.create",
});
