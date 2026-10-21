import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { MOCK_SECTORS } from "../mocks/fixtures/sectors-fixtures";
import {
  JOB_TITLE_STATUS,
  JOB_TITLES_MAX_PAGE_SIZE,
  JOB_TITLES_PAGE_SIZE,
  MOCK_JOB_TITLE_ERROR_NAME,
  MOCK_JOB_TITLES,
} from "../mocks/fixtures/job-titles-fixtures";

// Mock de cliente (ADR-021) de `listJobTitles`, do contrato
// `estrutura-organizacional.openapi.yaml` (ADR-020).

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

/** Cargos inferiores ao informado, em qualquer nível, sem incluí-lo (ADR-030). */
function descendantIdsOf(jobTitleId) {
  const descendants = new Set();
  let frontier = [jobTitleId];

  while (frontier.length > 0) {
    const children = MOCK_JOB_TITLES.filter(
      (jobTitle) =>
        frontier.includes(jobTitle.parentJobTitleId) && !descendants.has(jobTitle.id),
    ).map((jobTitle) => jobTitle.id);

    children.forEach((id) => descendants.add(id));
    frontier = children;
  }

  return descendants;
}

function sectorTypesOf(jobTitle) {
  return jobTitle.sectorIds
    .map((id) => MOCK_SECTORS.find((sector) => sector.id === id)?.type)
    .filter(Boolean);
}

/** `JobTitle`: os setores que listam o cargo ficam só no mock. */
function present(jobTitle) {
  const { sectorIds, ...item } = jobTitle;
  return item;
}

/**
 * `listJobTitles`: paginado por página e tamanho e ordenado por nome (ADR-020).
 * Sem `status`, os inativos ficam de fora; `search` procura trecho do nome;
 * `sectorType` considera os setores que listam o cargo (TASK-ORG-017);
 * `descendantOf` devolve os cargos inferiores e, se o cargo não existir, página
 * vazia. `pageSize` acima de 100 é 400. Exige `structures.jobTitles.read`.
 *
 * A busca `erro` simula a falha interna do servidor.
 */
export async function listJobTitles(
  {
    page = 1,
    pageSize = JOB_TITLES_PAGE_SIZE,
    search = "",
    status,
    sectorType,
    descendantOf,
    sortOrder = "asc",
  } = {},
  { roles } = {},
) {
  await mockLatency();

  if (!findPermissionsByRoles(roles).includes(PERMISSIONS.JOB_TITLES_READ)) {
    throw new ApiRequestError("Você não tem permissão para esta ação.", {
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: PERMISSIONS.JOB_TITLES_READ },
    });
  }

  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > JOB_TITLES_MAX_PAGE_SIZE) {
    throw validationError("pageSize");
  }
  if (status && !Object.values(JOB_TITLE_STATUS).includes(status)) {
    throw validationError("status");
  }

  const normalizedSearch = normalizeSearchValue(search);
  if (normalizedSearch === MOCK_JOB_TITLE_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }

  const descendants = descendantOf ? descendantIdsOf(descendantOf) : null;
  const filtered = MOCK_JOB_TITLES.filter((jobTitle) => {
    const matchesStatus = status
      ? jobTitle.status === status
      : jobTitle.status !== JOB_TITLE_STATUS.INACTIVE;
    const matchesSearch =
      !normalizedSearch || normalizeSearchValue(jobTitle.name).includes(normalizedSearch);
    const matchesSectorType = !sectorType || sectorTypesOf(jobTitle).includes(sectorType);
    const matchesDescendant = !descendants || descendants.has(jobTitle.id);

    return matchesStatus && matchesSearch && matchesSectorType && matchesDescendant;
  }).sort((a, b) => {
    const order = a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
    return sortOrder === "desc" ? -order : order;
  });

  const totalItems = filtered.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: filtered.slice(start, start + pageSize).map(present),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}
