import {
  MOCK_MANAGED_UNITS,
  MOCK_OFFICIAL_LINKS,
  buildInitialFolders,
  buildInitialGrants,
} from "../mocks/fixtures/folders-fixtures";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { ROLES } from "../permissions/roles";

// Estado das pastas no modo mock e a regra de acesso do ADR-054, simulada. Fica
// num módulo próprio porque o mock de arquivos e o de pastas o usam: o de arquivos
// para esconder e negar o arquivo de pasta, o de pastas para as operações.
//
// Só simula o servidor. O aplicativo nunca decide acesso: a tela segue a resposta.

export const READ_ALL_PERMISSION = "files.folders.readAll";
export const EMERGENCY_DURATION_MS = 60 * 60 * 1000;

let folders = buildInitialFolders();
let grants = buildInitialGrants();
let emergencies = [];

/** Volta o estado das pastas ao das fixtures. Usado pelos testes. */
export function resetFoldersMockState() {
  folders = buildInitialFolders();
  grants = buildInitialGrants();
  emergencies = [];
}

export const mockFolders = {
  all: () => folders.filter((folder) => !folder.deletedAt),
  find: (folderId) =>
    folders.find((folder) => folder.id === String(folderId ?? "") && !folder.deletedAt) ?? null,
  add: (folder) => {
    folders = [...folders, folder];
  },
  replace: (folder) => {
    folders = folders.map((current) => (current.id === folder.id ? folder : current));
  },
};

export const mockGrants = {
  active: (filter) => grants.filter((grant) => !grant.revokedAt && filter(grant)),
  add: (grant) => {
    grants = [...grants, grant];
  },
  revoke: (grantId) => {
    grants = grants.map((grant) =>
      grant.id === grantId ? { ...grant, revokedAt: new Date().toISOString() } : grant,
    );
  },
};

/** Responsáveis da unidade dona (`getUnitManagers`). */
export function managersOf(ownerUnit) {
  return Object.keys(MOCK_MANAGED_UNITS).filter((userId) =>
    managesOwner({ userId }, ownerUnit),
  );
}

export const mockEmergencies = {
  find: (emergencyId) => emergencies.find((access) => access.id === emergencyId) ?? null,
  activeFor: (folderId, userId, now = Date.now()) =>
    emergencies.find(
      (access) =>
        access.folderId === folderId &&
        access.openedById === userId &&
        Date.parse(access.expiresAt) > now,
    ) ?? null,
  /**
   * Emergência vigente da pessoa que alcança a pasta: a aberta nela ou numa pasta acima
   * (ADR-054, item 5). Com mais de uma, a que termina por último.
   */
  reaching: (folder, userId, now = Date.now()) => {
    const open = [];
    for (let current = folder; current; current = mockFolders.find(current.parentId)) {
      const access = mockEmergencies.activeFor(current.id, userId, now);
      if (access) open.push(access);
    }
    return open.sort((a, b) => Date.parse(b.expiresAt) - Date.parse(a.expiresAt))[0] ?? null;
  },
  add: (access) => {
    emergencies = [...emergencies, access];
  },
};

export function isAdmin(context) {
  return (context?.roles ?? []).includes(ROLES.ADMIN);
}

export function hasPermission(context, permission) {
  return findPermissionsByRoles(context?.roles).includes(permission);
}

export function officialLinkOf(context) {
  return MOCK_OFFICIAL_LINKS[context?.userId] ?? null;
}

/** A pessoa é responsável da unidade dona (ADR-054, item 2). */
export function managesOwner(context, ownerUnit) {
  const units = MOCK_MANAGED_UNITS[context?.userId] ?? [];
  return units.some(
    (unit) =>
      unit.propertyId === ownerUnit.propertyId &&
      (unit.sectorId ?? null) === (ownerUnit.sectorId ?? null),
  );
}

export function isGrantExpired(grant, now = Date.now()) {
  return grant.type === "user" && Date.parse(grant.expiresAt) <= now;
}

function grantApplies(grant, context, now) {
  if (isGrantExpired(grant, now)) return false;
  const link = officialLinkOf(context);
  switch (grant.type) {
    case "role":
      return (context?.roles ?? []).includes(grant.roleCode);
    case "property":
      return link?.propertyId === grant.propertyId;
    case "propertySector":
      return link?.propertyId === grant.propertyId && link?.sectorId === grant.sectorId;
    case "user":
      return grant.userId === context?.userId;
    default:
      return false;
  }
}

/**
 * Decisão de acesso à pasta: `{ allowed, emergency }`. Sem herança (FR-009): só as
 * concessões da própria pasta contam. A emergência alcança as subpastas (FR-011).
 */
export function folderDecision(folder, context, now = Date.now()) {
  if (hasPermission(context, READ_ALL_PERMISSION)) return { allowed: true };
  if (managesOwner(context, folder.ownerUnit)) return { allowed: true };
  const granted = mockGrants
    .active((grant) => grant.folderId === folder.id)
    .some((grant) => grantApplies(grant, context, now));
  if (granted) return { allowed: true };
  if (isAdmin(context)) {
    const emergency = mockEmergencies.reaching(folder, context?.userId, now);
    if (emergency) return { allowed: true, emergency };
  }
  return { allowed: false };
}

/** Arquivo fora de pasta segue a regra da SPEC-001; o de pasta, a pasta ou o próprio. */
export function canReadFolderFile(file, context, now = Date.now()) {
  if (!file.folderId) return true;
  const folder = mockFolders.find(file.folderId);
  if (!folder) return false;
  if (file.accessMode !== "own") return folderDecision(folder, context, now).allowed;
  if (hasPermission(context, READ_ALL_PERMISSION)) return true;
  if (managesOwner(context, folder.ownerUnit)) return true;
  if (isAdmin(context) && mockEmergencies.reaching(folder, context?.userId, now)) return true;
  return mockGrants
    .active((grant) => grant.fileId === file.id)
    .some((grant) => grantApplies(grant, context, now));
}
