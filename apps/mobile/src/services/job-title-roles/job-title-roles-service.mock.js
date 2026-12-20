import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  JOB_TITLE_STATUS,
  isMockJobTitleUsersServiceAvailable,
} from "../mocks/fixtures/job-titles-fixtures";
import {
  MOCK_JOB_TITLE_ROLE_SEEDS,
  MOCK_JOB_TITLE_ROLES_FAILURE_NAME,
  MOCK_PERMISSION_CATALOG,
  MOCK_ROLE_PERMISSIONS_FAILURE_CODE,
  ROLES_MAX_PAGE_SIZE,
} from "../mocks/fixtures/roles-fixtures";
import { findJobTitleRecord } from "../mocks/job-titles-store";
import { mockLatency } from "../mocks/mock-latency";
import {
  allRoleRecords,
  findRoleRecord,
  resetRoles,
  saveRolePermissions,
} from "../mocks/roles-store";

// Mock de cliente (ADR-021) dos perfis, das permissões do perfil e dos perfis do
// cargo, do contrato de Usuários (ADR-007 e ADR-030). Os perfis de cada cargo e
// as permissões de cada perfil vivem só em memória.

const rolesByJobTitle = new Map();

// `users.adminRole.assign` é reservada ao `admin` (contrato de Usuários).
const ADMIN_ONLY_PERMISSION = "users.adminRole.assign";

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function serviceUnavailable() {
  return new ApiRequestError("Serviço indisponível no momento.", {
    status: 503,
    code: "SERVICE_UNAVAILABLE",
  });
}

function roleIsProtected(message) {
  return new ApiRequestError(message, { status: 409, code: "ROLE_IS_PROTECTED" });
}

/** `FORBIDDEN` com `details.requiredPermission` (ADR-019). */
function assertPermission(context, permission) {
  if (findPermissionsByRoles(context?.roles).includes(permission)) return;

  throw new ApiRequestError("Você não tem permissão para esta ação.", {
    status: 403,
    code: "FORBIDDEN",
    details: { requiredPermission: permission },
  });
}

function roleRefOf(code) {
  const role = findRoleRecord(code);
  return { code: role.code, name: role.name };
}

function roleCodesOfJobTitle(jobTitleId) {
  return rolesByJobTitle.get(jobTitleId) ?? MOCK_JOB_TITLE_ROLE_SEEDS[jobTitleId] ?? [];
}

/** `listRoles`: todos os perfis, inclusive o `admin`, ordenados por nome. */
export async function listRoles({ page = 1, pageSize = 20 } = {}, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_READ);

  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > ROLES_MAX_PAGE_SIZE) {
    throw validationError("pageSize");
  }

  const sorted = allRoleRecords().sort((a, b) =>
    a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" }),
  );
  const totalItems = sorted.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: sorted.slice(start, start + pageSize),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

function findRoleOrThrow(code) {
  const role = findRoleRecord(String(code ?? "").trim());

  if (!role) {
    throw new ApiRequestError("Perfil não encontrado.", {
      status: 404,
      code: "ROLE_NOT_FOUND",
    });
  }

  return role;
}

/** `getRole`: o perfil com as permissões; o `admin` vem com `permissions` vazio. */
export async function getRole(code, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_READ);

  return findRoleOrThrow(code);
}

/** `listPermissions`: o catálogo, sem as descontinuadas, ordenado por código. */
export async function listPermissions({ service } = {}, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_READ);

  return {
    items: MOCK_PERMISSION_CATALOG.filter((item) => !service || item.service === service)
      .map((item) => ({ ...item, allowedScopes: [...item.allowedScopes] }))
      .sort((a, b) => a.code.localeCompare(b.code)),
  };
}

/**
 * `replaceRolePermissions`: substitui a lista completa. Cada código precisa
 * constar do catálogo e o escopo, dos aceitos pela permissão; um código aparece
 * uma vez; `users.adminRole.assign` não é aceita. Qualquer violação é
 * `VALIDATION_ERROR` com o código em `details.field`. O `admin` é 409
 * `ROLE_IS_PROTECTED`.
 *
 * O perfil `MOCK_ROLE_PERMISSIONS_FAILURE_CODE` simula a Auth API indisponível:
 * 503 e nada muda.
 */
export async function replaceRolePermissions(code, { permissions } = {}, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_UPDATE);

  const role = findRoleOrThrow(code);
  if (role.protected) throw roleIsProtected("As permissões do perfil admin não são editáveis.");

  if (!Array.isArray(permissions)) throw validationError("permissions");

  const seen = new Set();
  permissions.forEach((item) => {
    const entry = MOCK_PERMISSION_CATALOG.find((catalog) => catalog.code === item?.code);

    if (
      !entry ||
      item.code === ADMIN_ONLY_PERMISSION ||
      seen.has(item.code) ||
      (item.scope && !entry.allowedScopes.includes(item.scope))
    ) {
      throw validationError(String(item?.code ?? "permissions"));
    }

    seen.add(item.code);
  });

  if (role.code === MOCK_ROLE_PERMISSIONS_FAILURE_CODE) throw serviceUnavailable();

  saveRolePermissions(role.code, permissions);

  return findRoleRecord(role.code);
}

/** `getJobTitleRoles`: cargo sem perfil ou desconhecido devolve lista vazia. */
export async function getJobTitleRoles(jobTitleId, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_READ);

  // O mesmo interruptor da inativação representa o Serviço de Usuários fora do
  // ar nas telas de cargo (SPEC-007, D15; CARG 07.43).
  if (!isMockJobTitleUsersServiceAvailable()) throw serviceUnavailable();

  return { jobTitleId, roles: roleCodesOfJobTitle(jobTitleId).map(roleRefOf) };
}

/**
 * `replaceJobTitleRoles`: substitui a lista completa. O cargo precisa existir e
 * estar ativo; a lista precisa ter ao menos um perfil existente, sem o `admin`
 * (409 `ROLE_IS_PROTECTED`).
 *
 * O cargo com o nome `MOCK_JOB_TITLE_ROLES_FAILURE_NAME` simula Estrutura
 * Organizacional indisponível: 503 e nada muda.
 */
export async function replaceJobTitleRoles(jobTitleId, { roles: roleCodes } = {}, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.JOB_TITLE_ROLES_UPDATE);

  const jobTitle = findJobTitleRecord(jobTitleId);
  if (!jobTitle || jobTitle.status !== JOB_TITLE_STATUS.ACTIVE) {
    throw validationError("jobTitleId");
  }

  if (jobTitle.name.trim().toLowerCase() === MOCK_JOB_TITLE_ROLES_FAILURE_NAME) {
    throw serviceUnavailable();
  }

  if (!Array.isArray(roleCodes) || roleCodes.length === 0) throw validationError("roles");

  const codes = [...new Set(roleCodes)];
  if (codes.some((code) => !findRoleRecord(code))) throw validationError("roles");
  if (codes.some((code) => findRoleRecord(code).protected)) {
    throw roleIsProtected("O perfil admin não pode ser vinculado a cargo.");
  }

  rolesByJobTitle.set(jobTitleId, codes);

  return { jobTitleId, roles: codes.map(roleRefOf) };
}

/** Volta ao estado inicial. Usado pelos testes. */
export function resetJobTitleRoles() {
  rolesByJobTitle.clear();
  resetRoles();
}
