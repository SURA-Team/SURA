import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./permissions-service.api";
import * as mockImplementation from "./permissions-service.mock";

// Fachada pública do serviço de permissões. Com os mocks desligados, as
// permissões efetivas vêm de `getCurrentUserPermissions`
// (`GET /auth/me/permissions`); com os mocks, da tabela por papel de
// `src/services/mocks/fixtures/permissions-fixtures.js` (TASK-AUTH-040).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * Códigos das permissões do usuário da sessão. `{ roles }` só é usado pelo
 * mock, que não tem sessão; a API real deriva o usuário do access token. Uma
 * falha da consulta é rejeitada, e a tela mostra o estado de falha de
 * carregamento, sem conceder nenhuma permissão.
 *
 * @param {{ roles?: string[] }} [context]
 * @returns {Promise<string[]>}
 */
export async function getUserPermissions(context = {}) {
  return implementation().getUserPermissions(context);
}

/**
 * Concessões do usuário da sessão, `{ code, scope? }` (SPEC-020, pesquisa D11).
 * Uma falha é rejeitada, sem conceder nenhuma permissão.
 *
 * @param {{ roles?: string[] }} [context]
 * @returns {Promise<{ code: string, scope?: string }[]>}
 */
export async function getUserGrants(context = {}) {
  return implementation().getUserGrants(context);
}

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
  // Setores do tipo e cargos do setor, com os nomes de três partes do ADR-017 e
  // da seção 6 da Matriz de permissões (TASK-DOC-045). As telas ficam no menu
  // Vínculos (TASK-ORG-018).
  PROPERTY_TYPE_SECTORS_UPDATE: "structures.propertyTypeSectors.update",
  SECTOR_JOB_TITLES_UPDATE: "structures.sectorJobTitles.update",
  // Responsáveis do setor na propriedade (ADR-036); aceita o escopo `property`.
  PROPERTY_SECTOR_MANAGERS_UPDATE: "structures.propertySectorManagers.update",
  JOB_TITLES_READ: "structures.jobTitles.read",
  JOB_TITLES_CREATE: "structures.jobTitles.create",
  // Edição, ativação e inativação de cargo. Desenho provisório do contrato.
  JOB_TITLES_UPDATE: "structures.jobTitles.update",
  // Histórico da estrutura (ADR-029 e ADR-035); aceita o escopo `property`. Na
  // propriedade e no setor dela, confira com `can(HISTORY_READ, { propertyId })`;
  // no setor e no cargo, com o alvo vazio, `can(HISTORY_READ, {})`, que só a
  // concessão sem escopo atende (SPEC-012, pesquisa D12).
  HISTORY_READ: "structures.history.read",
  // Perfis e perfis do cargo, do contrato de Usuarios (ADR-030). O cadastro de
  // cargo usa as duas para oferecer e gravar os perfis.
  ROLES_READ: "users.roles.read",
  JOB_TITLE_ROLES_UPDATE: "users.jobTitleRoles.update",
  // Cadastro de perfil e permissões do perfil (`createRole` e
  // `replaceRolePermissions`), usadas em Vínculos → Perfis (TASK-ORG-018).
  ROLES_CREATE: "users.roles.create",
  ROLES_UPDATE: "users.roles.update",
  // Usuarios, conforme o contrato de Usuarios (`x-sura-permissao`).
  USERS_READ: "users.users.read",
  USERS_INACTIVATE: "users.users.inactivate",
  USERS_TRANSFER: "users.users.transfer",
  // Colaboradores vinculados à propriedade (`listPropertyLinkedUsers`, SPEC-018).
  USERS_LINKS_READ: "users.links.read",
  USERS_REACTIVATE: "users.users.reactivate",
  USERS_INVITATIONS_CREATE: "users.invitations.create",
  // CPF e endereco de outro usuario. Sem ela, o servidor omite os campos.
  USERS_PERSONAL_DATA_READ: "users.personalData.read",
  // Arquivos, conforme o contrato de Arquivos (`x-sura-permissao`).
  FILES_READ: "files.files.read",
  FILES_CREATE: "files.files.create",
  // Visão da Diretoria: todas as pastas, sem escopo (SPEC-002, FR-004; ADR-054).
  FILES_FOLDERS_READ_ALL: "files.folders.readAll",
  // Anexo do Chat (SPEC-029; ADR-054, item 4): cria o arquivo de anexo, sem
  // acesso à biblioteca nem às pastas.
  FILES_CHAT_ATTACHMENTS_CREATE: "files.chatAttachments.create",
  // Chat, conforme o contrato de Chat (`x-sura-permissao`, SPEC-022). O uso
  // comum do Chat exige só autenticação.
  CHAT_GENERAL_CHANNEL_PUBLISH: "chat.generalChannel.publish",
  CHAT_CHANNELS_CREATE: "chat.channels.create",
  CHAT_CHANNELS_MANAGE: "chat.channels.manage",
  // Perfil restrito (SPEC-023, ADR-045): quem tem a primeira só recebe conversa
  // nova de quem tem a segunda.
  CHAT_RESTRICTED_PROFILE_APPLY: "chat.restrictedProfile.apply",
  CHAT_RESTRICTED_PROFILES_CONTACT: "chat.restrictedProfiles.contact",
  // SPEC-031: remover mensagens de outras pessoas em grupos e canais (ADR-063).
  CHAT_MESSAGES_MODERATE: "chat.messages.moderate",
  // Tarefas, conforme o contrato de Gerenciamento de Tarefas (SPEC-035 e
  // SPEC-036). Todos os perfis recebem as três (DEC-023 q1, ADR-047).
  TASKS_CREATE: "tasks.tasks.create",
  TASKS_READ: "tasks.tasks.read",
  TASKS_UPDATE: "tasks.tasks.update",
});

// Leituras que mostram o item Vínculos no menu: as dos tipos de vínculo, sem
// `users.roles.read`, porque os perfis em Vínculos são só do `admin`
// (TASK-ORG-018). Fonte única do menu (`AppHeader`) e de
// `features/links/link-permissions.js`.
export const LINK_MENU_PERMISSIONS = Object.freeze([
  PERMISSIONS.SECTORS_READ,
  PERMISSIONS.JOB_TITLES_READ,
]);

// Cadastrar cargo pede também ler e gravar os perfis (seção 8 da especificação
// de UX/UI de Estrutura Organizacional; ADR-030). Fonte única do botão
// "Cadastrar cargo" e do formulário (SPEC-020, pesquisa D11).
export const JOB_TITLE_FORM_PERMISSIONS = Object.freeze([
  PERMISSIONS.JOB_TITLES_CREATE,
  PERMISSIONS.ROLES_READ,
  PERMISSIONS.JOB_TITLE_ROLES_UPDATE,
]);
