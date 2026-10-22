import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { JOB_TITLE_STATUS } from "../mocks/fixtures/job-titles-fixtures";
import {
  MOCK_JOB_TITLE_ROLES_FAILURE_NAME,
  MOCK_ROLES,
  ROLES_MAX_PAGE_SIZE,
} from "../mocks/fixtures/roles-fixtures";
import { findJobTitleRecord } from "../mocks/job-titles-store";
import { mockLatency } from "../mocks/mock-latency";

// Mock de cliente (ADR-021) de `listRoles`, `getJobTitleRoles` e
// `replaceJobTitleRoles`, do contrato de Usuários (ADR-030). Os perfis de cada
// cargo vivem só em memória.

const rolesByJobTitle = new Map();

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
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
  const role = MOCK_ROLES.find((item) => item.code === code);
  return { code: role.code, name: role.name };
}

/** `listRoles`: todos os perfis, inclusive o `admin`, ordenados por nome. */
export async function listRoles({ page = 1, pageSize = 20 } = {}, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_READ);

  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > ROLES_MAX_PAGE_SIZE) {
    throw validationError("pageSize");
  }

  const sorted = [...MOCK_ROLES].sort((a, b) =>
    a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" }),
  );
  const totalItems = sorted.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: sorted.slice(start, start + pageSize).map((role) => ({ ...role })),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

/** `getJobTitleRoles`: cargo sem perfil ou desconhecido devolve lista vazia. */
export async function getJobTitleRoles(jobTitleId, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.ROLES_READ);

  return {
    jobTitleId,
    roles: (rolesByJobTitle.get(jobTitleId) ?? []).map(roleRefOf),
  };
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
    throw new ApiRequestError("Serviço indisponível no momento.", {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
  }

  if (!Array.isArray(roleCodes) || roleCodes.length === 0) throw validationError("roles");

  const codes = [...new Set(roleCodes)];
  if (codes.some((code) => !MOCK_ROLES.some((role) => role.code === code))) {
    throw validationError("roles");
  }
  if (codes.some((code) => MOCK_ROLES.find((role) => role.code === code).protected)) {
    throw new ApiRequestError("O perfil admin não pode ser vinculado a cargo.", {
      status: 409,
      code: "ROLE_IS_PROTECTED",
    });
  }

  rolesByJobTitle.set(jobTitleId, codes);

  return { jobTitleId, roles: codes.map(roleRefOf) };
}

/** Volta ao estado inicial. Usado pelos testes. */
export function resetJobTitleRoles() {
  rolesByJobTitle.clear();
}
