import {
  JOB_TITLE_FORM_PERMISSIONS,
  LINK_MENU_PERMISSIONS,
  PERMISSIONS,
  isAdmin,
} from "@/services/permissions/permissions-service";

// Permissões de cada tipo de vínculo, conforme a seção 6 da Matriz de
// permissões de Estrutura Organizacional (em revisão) e a seção 4 da
// Especificação de UX/UI — Vínculos (TASK-ORG-018). A interface só esconde o
// que não foi concedido; quem recusa a operação é o servidor.
//
// Os nomes são os do contrato e do ADR-017 (`structures.propertyTypeSectors.update`
// e `structures.sectorJobTitles.update`); a seção 4 da especificação traz os
// nomes antigos, anteriores à TASK-DOC-045.

export const LINK_TYPES = Object.freeze({
  PROPERTIES: "properties",
  SECTORS: "sectors",
  JOB_TITLES: "job-titles",
  ROLES: "roles",
});

// Perfis em Vínculos (o tipo Perfis e os perfis do cargo) ficam só com o
// `admin`, por decisão de Eduardo Kipper de 2026-10-22. PENDENTE: a decisão
// diverge da seção 6 da Matriz e da FEAT-ORG-008, que dependem só das
// permissões, e ainda precisa ser registrada no docs-sura.
const ADMIN_ONLY_PERMISSIONS = Object.freeze([
  PERMISSIONS.ROLES_READ,
  PERMISSIONS.ROLES_UPDATE,
  PERMISSIONS.JOB_TITLE_ROLES_UPDATE,
]);

const LINK_TYPE_RULES = Object.freeze({
  [LINK_TYPES.PROPERTIES]: {
    read: [PERMISSIONS.SECTORS_READ],
    edit: [PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE],
  },
  [LINK_TYPES.SECTORS]: {
    read: [PERMISSIONS.SECTORS_READ],
    edit: [PERMISSIONS.SECTOR_JOB_TITLES_UPDATE],
  },
  // PENDENTE (FEAT-ORG-008 e seção 6 da Matriz): o que Cargos mostra a quem tem
  // só uma das duas leituras. O tipo aparece com qualquer uma delas; a lista
  // exige `structures.jobTitles.read`, e o bloco de perfis, `users.roles.read`.
  [LINK_TYPES.JOB_TITLES]: {
    read: [PERMISSIONS.JOB_TITLES_READ, PERMISSIONS.ROLES_READ],
    edit: [PERMISSIONS.JOB_TITLE_ROLES_UPDATE, PERMISSIONS.JOB_TITLES_UPDATE],
  },
  [LINK_TYPES.ROLES]: {
    read: [PERMISSIONS.ROLES_READ],
    edit: [PERMISSIONS.ROLES_UPDATE],
  },
});

/**
 * As permissões que valem em Vínculos: as da sessão, sem as de perfis para
 * quem não tem o papel `admin`. As telas de Vínculos consultam esta lista.
 */
export function linkPermissionsOf(permissions = [], roles = []) {
  if (isAdmin(roles)) return permissions;

  return permissions.filter((permission) => !ADMIN_ONLY_PERMISSIONS.includes(permission));
}

function hasAny(permissions, required) {
  return required.some((permission) => permissions.includes(permission));
}

// As três funções abaixo recebem a lista de `linkPermissionsOf`.

/** O item e a tela Vínculos: as mesmas leituras do menu (`LINK_MENU_PERMISSIONS`). */
export function canSeeLinks(permissions = []) {
  return hasAny(permissions, LINK_MENU_PERMISSIONS);
}

/** O tipo aparece com ao menos uma leitura dele. */
export function canSeeLinkType(permissions = [], type) {
  return hasAny(permissions, LINK_TYPE_RULES[type].read);
}

/** "Pode editar" com ao menos uma ação de edição do tipo; senão, "Só consulta". */
export function canEditLinkType(permissions = [], type) {
  return hasAny(permissions, LINK_TYPE_RULES[type].edit);
}

/**
 * Os botões de Vínculos que abrem o cadastro de cargo (D13 da SPEC-008): só
 * com todas as permissões do formulário (`JOB_TITLE_FORM_PERMISSIONS`, da
 * SPEC-020), como o "Cadastrar cargo" de `app/job-titles/index.jsx`. Recebe as
 * permissões da sessão, e não a lista de `linkPermissionsOf`, que tira as de
 * perfis de quem não é `admin` e esconderia o botão de quem consegue concluir
 * o cadastro.
 */
export function canCreateJobTitle(sessionPermissions = []) {
  return JOB_TITLE_FORM_PERMISSIONS.every((permission) => sessionPermissions.includes(permission));
}
