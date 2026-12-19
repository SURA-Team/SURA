import { ApiRequestError } from "../http/errors";
import {
  MOCK_PROPERTIES,
  MOCK_ROLE_DIRECTORY,
  MOCK_USER_NAMES,
} from "../mocks/fixtures/folders-fixtures";
import { buildInitialUsers } from "../mocks/fixtures/users-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import {
  NOTIFICATION_MODULES,
  NOTIFICATION_SCREENS,
  NOTIFICATION_TYPES,
} from "../notifications/notification-types";
import { addMockNotification } from "../notifications/notifications-service.mock";
import { PERMISSIONS } from "../permissions/permissions-service";
import { ROLES } from "../permissions/roles";
import {
  findMockFile,
  folderAccessDenied,
  folderNotFound,
  listMockFilesInFolder,
  setMockFileAccessMode,
} from "./files-service.mock";
import {
  EMERGENCY_DURATION_MS,
  folderDecision,
  hasPermission,
  isAdmin,
  isGrantExpired,
  managersOf,
  managesOwner,
  mockEmergencies,
  mockFolders,
  mockGrants,
  officialLinkOf,
} from "./folders-mock-state";

// Mock de cliente das operações de pasta (ADR-021; SPEC-002, T005). Simula o
// servidor a partir dos exemplos do contrato de Arquivos: o aplicativo só mostra o
// que a resposta diz. Cenários em `docs/mocks.md`.

const MAX_NAME_LENGTH = 120;
const MAX_REASON_LENGTH = 500;
// Nome de pasta que faz a criação e a renomeação falharem com 503 no mock.
export const MOCK_FOLDER_FAILURE_NAME = "falha";

// Nome de quem recebe ou abre um acesso: as pessoas das telas de pasta e, no
// acesso individual (ARQ 02.29), as da busca de usuários do mock.
let directoryUsers = null;
function mockUserName(userId) {
  if (!userId) return undefined;
  if (MOCK_USER_NAMES[userId]) return MOCK_USER_NAMES[userId];
  directoryUsers ??= new Map(buildInitialUsers().map((user) => [user.id, user]));
  const user = directoryUsers.get(userId);
  return user && user.status === "active" ? user.name : undefined;
}

let sequence = 0;
const nextId = (prefix) => `${prefix}-mock-${Date.now()}-${++sequence}`;

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

const validationError = (field) =>
  error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", { field });
const unavailable = () => error(503, "SERVICE_UNAVAILABLE", "Serviço indisponível.");

function requirePermission(context, permission) {
  if (hasPermission(context, permission)) return;
  throw error(403, "FORBIDDEN", "Você não tem permissão para esta ação.", {
    requiredPermission: permission,
  });
}

function propertyOf(propertyId) {
  return MOCK_PROPERTIES.find((property) => property.propertyId === propertyId) ?? null;
}

function presentOwnerUnit(ownerUnit) {
  const property = propertyOf(ownerUnit.propertyId);
  const sector = property?.sectors.find((entry) => entry.sectorId === ownerUnit.sectorId);
  return {
    propertyId: ownerUnit.propertyId,
    ...(property ? { propertyName: property.propertyName } : {}),
    ...(ownerUnit.sectorId ? { sectorId: ownerUnit.sectorId } : {}),
    ...(sector ? { sectorName: sector.sectorName } : {}),
  };
}

function presentFolder(folder, context, { sharedWithoutParent = false, contentLocked = false } = {}) {
  const decision = folderDecision(folder, context);
  const viewerAccess = { canManageAccess: managesOwner(context, folder.ownerUnit) };
  if (decision.emergency) {
    viewerAccess.emergencyAccess = {
      id: decision.emergency.id,
      expiresAt: decision.emergency.expiresAt,
    };
  }
  return {
    id: folder.id,
    name: folder.name,
    ...(sharedWithoutParent ? { sharedWithoutParent: true } : {}),
    ...(contentLocked ? { contentLocked: true } : {}),
    ...(!sharedWithoutParent && folder.parentId ? { parentId: folder.parentId } : {}),
    ownerUnit: presentOwnerUnit(folder.ownerUnit),
    createdById: folder.createdById,
    createdAt: folder.createdAt,
    updatedAt: folder.updatedAt,
    viewerAccess,
  };
}

function presentGrant(grant) {
  const role = MOCK_ROLE_DIRECTORY.find((entry) => entry.roleCode === grant.roleCode);
  const property = propertyOf(grant.propertyId);
  const sector = property?.sectors.find((entry) => entry.sectorId === grant.sectorId);
  const { folderId, fileId, revokedAt, ...fields } = grant;
  return {
    ...fields,
    ...(role ? { roleName: role.roleName } : {}),
    ...(property ? { propertyName: property.propertyName } : {}),
    ...(sector ? { sectorName: sector.sectorName } : {}),
    ...(mockUserName(grant.userId) ? { userName: mockUserName(grant.userId) } : {}),
    ...(grant.type === "user" ? { expired: isGrantExpired(grant) } : {}),
  };
}

function folderOr404(folderId) {
  const folder = mockFolders.find(folderId);
  if (!folder) throw folderNotFound();
  return folder;
}

function requireFolderAccess(folder, context) {
  if (!folderDecision(folder, context).allowed) throw folderAccessDenied("folderAccess");
}

function requireManager(folder, context) {
  if (!managesOwner(context, folder.ownerUnit)) throw folderAccessDenied("unitManager");
}

function normalizeName(raw) {
  const name = typeof raw === "string" ? raw.trim().replace(/\s+/g, " ") : "";
  if (!name || name.length > MAX_NAME_LENGTH) throw validationError("name");
  if (name.toLowerCase() === MOCK_FOLDER_FAILURE_NAME) throw unavailable();
  return name;
}

function normalizeReason(raw) {
  const reason = typeof raw === "string" ? raw.trim() : "";
  if (!reason || reason.length > MAX_REASON_LENGTH) throw validationError("reason");
  return reason;
}

function ensureUniqueName(name, folder) {
  const clash = mockFolders
    .all()
    .some(
      (other) =>
        other.id !== folder.id &&
        (other.parentId ?? null) === (folder.parentId ?? null) &&
        (folder.parentId ||
          (other.ownerUnit.propertyId === folder.ownerUnit.propertyId &&
            (other.ownerUnit.sectorId ?? null) === (folder.ownerUnit.sectorId ?? null))) &&
        other.name.toLowerCase() === name.toLowerCase(),
    );
  if (clash) {
    throw error(409, "FOLDER_NAME_ALREADY_EXISTS", "Já existe uma pasta com esse nome aqui.", {
      field: "name",
    });
  }
}

function rootOwnerFor(context) {
  const link = officialLinkOf(context);
  const property = link ? propertyOf(link.propertyId) : null;
  if (!property) return null;
  if (property.type === "hotel") return { propertyId: property.propertyId };
  return link.sectorId ? { propertyId: property.propertyId, sectorId: link.sectorId } : null;
}

function paginate(items, page = 1, pageSize = 20) {
  const totalItems = items.length;
  const totalPages = Math.ceil(totalItems / pageSize);
  const safePage = Math.max(1, Number(page) || 1);
  const start = (safePage - 1) * pageSize;
  return {
    items: items.slice(start, start + pageSize),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

// --- Pastas ---

// `listFolders`
export async function listFolders({ parentId, search, page = 1, pageSize = 20 } = {}, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);
  let parent = null;
  if (parentId) {
    parent = folderOr404(parentId);
    requireFolderAccess(parent, context);
  }

  const text = (search ?? "").trim().toLowerCase();
  const visible = mockFolders.all().filter((folder) => folderDecision(folder, context).allowed);
  const visibleIds = new Set(visible.map((folder) => folder.id));
  // O `admin` vê o nome das pastas da raiz que não acessa, para escolher onde
  // abrir o acesso de emergência (FR-024).
  const locked =
    !parentId && isAdmin(context)
      ? mockFolders.all().filter((folder) => !folder.parentId && !visibleIds.has(folder.id))
      : [];
  const listed = [...visible, ...locked]
    .filter((folder) =>
      parentId
        ? folder.parentId === parentId
        : !folder.parentId || !visibleIds.has(folder.parentId),
    )
    .filter((folder) => !text || folder.name.toLowerCase().includes(text))
    .sort((first, second) => first.name.localeCompare(second.name, "pt-BR"));

  const result = paginate(listed, page, pageSize);
  const canCreate =
    hasPermission(context, PERMISSIONS.FILES_CREATE) &&
    (parent ? managesOwner(context, parent.ownerUnit) : Boolean(rootOwnerFor(context)) &&
      managesOwner(context, rootOwnerFor(context)));

  return {
    items: result.items.map((folder) =>
      presentFolder(folder, context, {
        sharedWithoutParent: !parentId && Boolean(folder.parentId),
        contentLocked: !visibleIds.has(folder.id),
      }),
    ),
    pagination: result.pagination,
    canCreateFolder: canCreate,
  };
}

// `createFolder`
export async function createFolder({ name, parentId } = {}, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_CREATE);
  const normalized = normalizeName(name);
  let parent = null;
  if (parentId !== undefined) {
    parent = mockFolders.find(parentId);
    if (!parent) throw validationError("parentId");
  }
  const ownerUnit = parent ? parent.ownerUnit : rootOwnerFor(context);
  if (!ownerUnit) throw folderAccessDenied("ownerUnit");
  if (!managesOwner(context, ownerUnit)) throw folderAccessDenied("unitManager");

  const now = new Date().toISOString();
  const folder = {
    id: nextId("folder"),
    name: normalized,
    ownerUnit,
    ...(parent ? { parentId: parent.id } : {}),
    createdById: context?.userId,
    createdAt: now,
    updatedAt: now,
  };
  ensureUniqueName(normalized, folder);
  mockFolders.add(folder);
  return presentFolder(folder, context);
}

// `getFolder`
export async function getFolder(folderId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);
  const folder = folderOr404(folderId);
  requireFolderAccess(folder, context);
  const parentVisible =
    folder.parentId && folderDecision(folderOr404(folder.parentId), context).allowed;
  return presentFolder(folder, context, {
    sharedWithoutParent: Boolean(folder.parentId) && !parentVisible,
  });
}

// `renameFolder`
export async function renameFolder(folderId, { name } = {}, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_CREATE);
  const folder = folderOr404(folderId);
  requireFolderAccess(folder, context);
  const normalized = normalizeName(name);
  if (normalized !== folder.name) {
    ensureUniqueName(normalized, folder);
    mockFolders.replace({ ...folder, name: normalized, updatedAt: new Date().toISOString() });
  }
  return presentFolder(mockFolders.find(folderId), context);
}

// `deleteFolder`
export async function deleteFolder(folderId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_CREATE);
  const folder = folderOr404(folderId);
  requireFolderAccess(folder, context);
  const hasFiles = listMockFilesInFolder(folder.id).length > 0;
  const hasSubfolders = mockFolders.all().some((other) => other.parentId === folder.id);
  if (hasFiles || hasSubfolders) {
    throw error(409, "FOLDER_NOT_EMPTY", "Esvazie a pasta antes de excluí-la.", {
      hasFiles,
      hasSubfolders,
    });
  }
  mockFolders.replace({ ...folder, deletedAt: new Date().toISOString() });
  return null;
}

// --- Concessões ---

const FIELDS_BY_TYPE = {
  role: ["roleCode"],
  property: ["propertyId"],
  propertySector: ["propertyId", "sectorId"],
  user: ["userId", "reason", "expiresAt"],
};
const ALL_FIELDS = ["roleCode", "propertyId", "sectorId", "userId", "reason", "expiresAt"];

function buildGrant(input = {}, context, target) {
  const allowed = FIELDS_BY_TYPE[input.type];
  if (!allowed) throw validationError("type");
  for (const field of ALL_FIELDS) {
    const present = input[field] !== undefined && input[field] !== null && input[field] !== "";
    if (allowed.includes(field) !== present) throw validationError(field);
  }
  const grant = {
    id: nextId("grant"),
    type: input.type,
    grantedById: context?.userId,
    grantedAt: new Date().toISOString(),
    ...target,
  };
  if (input.type === "role") {
    if (input.roleCode === ROLES.ADMIN) throw validationError("roleCode");
    grant.roleCode = input.roleCode;
  }
  if (input.type === "property" || input.type === "propertySector") {
    if (!propertyOf(input.propertyId)) throw validationError("propertyId");
    grant.propertyId = input.propertyId;
    if (input.type === "propertySector") grant.sectorId = input.sectorId;
  }
  if (input.type === "user") {
    grant.reason = normalizeReason(input.reason);
    if (!(Date.parse(input.expiresAt) > Date.now())) throw validationError("expiresAt");
    if (!mockUserName(input.userId)) throw validationError("userId");
    grant.userId = input.userId;
    grant.expiresAt = new Date(input.expiresAt).toISOString();
  }

  const same = (other) =>
    ALL_FIELDS.slice(0, 4).every((field) => (other[field] ?? null) === (grant[field] ?? null)) &&
    other.type === grant.type &&
    !isGrantExpired(other);
  const duplicated = mockGrants.active(
    (other) =>
      (target.folderId ? other.folderId === target.folderId : other.fileId === target.fileId) &&
      same(other),
  );
  if (duplicated.length) {
    throw error(409, "ACCESS_GRANT_ALREADY_EXISTS", "Esse acesso já foi concedido.");
  }
  return grant;
}

// `getFolderAccess`
export async function getFolderAccess(folderId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);
  const folder = folderOr404(folderId);
  requireFolderAccess(folder, context);
  return {
    folderId: folder.id,
    ownerUnit: presentOwnerUnit(folder.ownerUnit),
    canManageAccess: managesOwner(context, folder.ownerUnit),
    grants: mockGrants.active((grant) => grant.folderId === folder.id).map(presentGrant),
  };
}

// `createFolderGrant`
export async function createFolderGrant(folderId, input, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  requireManager(folder, context);
  const grant = buildGrant(input, context, { folderId: folder.id });
  mockGrants.add(grant);
  return presentGrant(grant);
}

// `deleteFolderGrant`: idempotente.
export async function deleteFolderGrant(folderId, grantId, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  requireManager(folder, context);
  mockGrants.revoke(grantId);
  return null;
}

// `getFolderGrantOptions`
export async function getFolderGrantOptions(folderId, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  requireManager(folder, context);
  const byName = (first, second) => first.localeCompare(second, "pt-BR");
  return {
    roles: [...MOCK_ROLE_DIRECTORY].sort((a, b) => byName(a.roleName, b.roleName)),
    properties: [...MOCK_PROPERTIES]
      .sort((a, b) => byName(a.propertyName, b.propertyName))
      .map((property) => ({
        ...property,
        sectors: [...property.sectors].sort((a, b) => byName(a.sectorName, b.sectorName)),
      })),
  };
}

// --- Emergência (ADR-054, item 8) ---

function presentEmergency(access) {
  return {
    ...access,
    ...(mockUserName(access.openedById) ? { openedByName: mockUserName(access.openedById) } : {}),
    active: Date.parse(access.expiresAt) > Date.now(),
  };
}

function clockTime(value) {
  const date = new Date(value);
  return `${String(date.getHours()).padStart(2, "0")}:${String(date.getMinutes()).padStart(2, "0")}`;
}

// O aviso do catálogo `files.emergencyAccessOpened` na central de cada responsável.
function notifyManagers(folder, access) {
  for (const userId of managersOf(folder.ownerUnit)) {
    addMockNotification(userId, {
      id: nextId("notification"),
      type: NOTIFICATION_TYPES.EMERGENCY_ACCESS_OPENED,
      module: NOTIFICATION_MODULES.FILES,
      title: `Acesso de emergência em ${folder.name}`,
      summary: `O administrador abriu às ${clockTime(access.openedAt)} para manutenção. Vale até ${clockTime(access.expiresAt)}.`,
      occurredAt: access.openedAt,
      itemId: access.id,
      target: {
        screen: NOTIFICATION_SCREENS.EMERGENCY_ACCESS,
        params: { folderId: folder.id, emergencyAccessId: access.id },
      },
    });
  }
}

// `openFolderEmergencyAccess`
export async function openFolderEmergencyAccess(folderId, { reason } = {}, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);
  const normalized = normalizeReason(reason);
  const folder = folderOr404(folderId);
  if (!isAdmin(context)) throw folderAccessDenied("adminOnly");
  const open = mockEmergencies.activeFor(folder.id, context?.userId);
  if (open) {
    throw error(
      409,
      "EMERGENCY_ACCESS_ALREADY_OPEN",
      "Já existe um acesso de emergência aberto para esta pasta.",
      { emergencyAccessId: open.id },
    );
  }
  const now = Date.now();
  const access = {
    id: nextId("emergency"),
    folderId: folder.id,
    openedById: context?.userId,
    reason: normalized,
    openedAt: new Date(now).toISOString(),
    expiresAt: new Date(now + EMERGENCY_DURATION_MS).toISOString(),
  };
  mockEmergencies.add(access);
  notifyManagers(folder, access);
  return presentEmergency(access);
}

// `getFolderEmergencyAccess`
export async function getFolderEmergencyAccess(folderId, emergencyAccessId, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  const access = mockEmergencies.find(emergencyAccessId);
  if (!access || access.folderId !== folder.id) {
    throw error(404, "EMERGENCY_ACCESS_NOT_FOUND", "Acesso de emergência não encontrado.");
  }
  if (access.openedById !== context?.userId) requireManager(folder, context);
  return presentEmergency(access);
}

// --- Acesso do arquivo (M3) ---

function fileIn(folder, fileId) {
  const file = findMockFile(fileId);
  if (!file || file.folderId !== folder.id) {
    throw error(404, "FILE_NOT_FOUND", "Arquivo não encontrado.");
  }
  return file;
}

function presentFileAccess(file, folder, context) {
  return {
    fileId: file.id,
    folderId: folder.id,
    mode: file.accessMode ?? "folder",
    canManageAccess: managesOwner(context, folder.ownerUnit),
    grants: mockGrants.active((grant) => grant.fileId === file.id).map(presentGrant),
  };
}

// `getFileAccess`
export async function getFileAccess(folderId, fileId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);
  const folder = folderOr404(folderId);
  const file = fileIn(folder, fileId);
  requireFolderAccess(folder, context);
  return presentFileAccess(file, folder, context);
}

// `setFileAccessMode`: para `own`, copia as concessões vigentes da pasta (M2); para
// `folder`, retira as do arquivo (M4).
export async function setFileAccessMode(folderId, fileId, { mode } = {}, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  requireManager(folder, context);
  let file = fileIn(folder, fileId);
  if (mode !== "own" && mode !== "folder") throw validationError("mode");
  if ((file.accessMode ?? "folder") !== mode) {
    if (mode === "own") {
      mockGrants
        .active((grant) => grant.folderId === folder.id && !isGrantExpired(grant))
        .forEach((grant) => {
          const { folderId: ignored, id, ...rest } = grant;
          mockGrants.add({ ...rest, id: nextId("grant"), fileId: file.id });
        });
    } else {
      mockGrants.active((grant) => grant.fileId === file.id).forEach((grant) => mockGrants.revoke(grant.id));
    }
    file = setMockFileAccessMode(file.id, mode);
  }
  return presentFileAccess(file, folder, context);
}

// `createFileGrant`: só no acesso próprio.
export async function createFileGrant(folderId, fileId, input, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  requireManager(folder, context);
  const file = fileIn(folder, fileId);
  if ((file.accessMode ?? "folder") !== "own") throw validationError("mode");
  const grant = buildGrant(input, context, { fileId: file.id });
  mockGrants.add(grant);
  return presentGrant(grant);
}

// `deleteFileGrant`
export async function deleteFileGrant(folderId, fileId, grantId, context) {
  await mockLatency();
  const folder = folderOr404(folderId);
  requireManager(folder, context);
  fileIn(folder, fileId);
  mockGrants.revoke(grantId);
  return null;
}
