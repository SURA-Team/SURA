import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { assertNotBlocked, completedEffects, operationImpact } from "../mocks/operation-impact";
import {
  JOB_TITLE_STATUS,
  JOB_TITLE_STATUS_FILTER,
  JOB_TITLES_MAX_PAGE_SIZE,
  JOB_TITLES_PAGE_SIZE,
  MOCK_JOB_TITLE_LINKED_PEOPLE,
  MOCK_JOB_TITLE_PROPERTIES,
  MOCK_JOB_TITLE_ERROR_NAME,
  isMockJobTitleUsersServiceAvailable,
} from "../mocks/fixtures/job-titles-fixtures";
import {
  addJobTitleRecord,
  allJobTitleRecords,
  cancelJobTitleInvitations,
  findJobTitleRecord,
  jobTitleUsage,
  relinkSubordinates,
  saveJobTitleRecord,
  subordinatesOf,
} from "../mocks/job-titles-store";
import { sectorIdsListingJobTitle } from "../mocks/sector-job-titles-store";
import { allSectorRecords } from "../mocks/sectors-store";

// Mock de cliente (ADR-021) das operações do catálogo de cargos do contrato
// `estrutura-organizacional.openapi.yaml` (ADR-020). A edição e a inativação de
// cargo não têm controle otimista (TASK-DOC-042).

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

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

/** Cargos inferiores ao informado, em qualquer nível, sem incluí-lo (ADR-030). */
function descendantIdsOf(jobTitleId) {
  const jobTitles = allJobTitleRecords();
  const descendants = new Set();
  let frontier = [jobTitleId];

  while (frontier.length > 0) {
    const children = jobTitles
      .filter(
        (jobTitle) =>
          frontier.includes(jobTitle.parentJobTitleId) && !descendants.has(jobTitle.id),
      )
      .map((jobTitle) => jobTitle.id);

    children.forEach((id) => descendants.add(id));
    frontier = children;
  }

  return descendants;
}

/** Tipos dos setores que listam o cargo (base provisória da TASK-ORG-017). */
function sectorTypesOf(jobTitle) {
  const sectors = allSectorRecords();
  const listing = sectorIdsListingJobTitle(
    jobTitle.id,
    sectors.map((sector) => sector.id),
  );

  return sectors.filter((sector) => listing.includes(sector.id)).map((sector) => sector.type);
}

/**
 * `listJobTitles`: paginado por página e tamanho e ordenado por nome (ADR-020)
 * ou pela data de cadastro (`sortBy=createdAt`). O cargo do mock não guarda a
 * data de cadastro: a posição invertida no store conta como a ordem de
 * cadastro, e os cadastrados na execução são os mais novos.
 * Sem `status`, os inativos ficam de fora, e `all` traz ativos e inativos
 * (SPEC-007, D1); `search` procura trecho do nome;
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
    sortBy = "name",
    sortOrder = "asc",
  } = {},
  { roles } = {},
) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_READ);

  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > JOB_TITLES_MAX_PAGE_SIZE) {
    throw validationError("pageSize");
  }
  if (status && !Object.values(JOB_TITLE_STATUS_FILTER).includes(status)) {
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
  // `allJobTitleRecords` traz primeiro os cadastrados na execução, do mais novo
  // ao mais antigo: a posição invertida serve de ordem de cadastro.
  const records = allJobTitleRecords();
  const createdRank = new Map(
    records.map((jobTitle, index) => [jobTitle.id, records.length - index]),
  );
  const filtered = records.filter((jobTitle) => {
    const matchesStatus =
      status === JOB_TITLE_STATUS_FILTER.ALL ||
      (status ? jobTitle.status === status : jobTitle.status !== JOB_TITLE_STATUS.INACTIVE);
    const matchesSearch =
      !normalizedSearch || normalizeSearchValue(jobTitle.name).includes(normalizedSearch);
    const matchesSectorType = !sectorType || sectorTypesOf(jobTitle).includes(sectorType);
    const matchesDescendant = !descendants || descendants.has(jobTitle.id);

    return matchesStatus && matchesSearch && matchesSectorType && matchesDescendant;
  }).sort((a, b) => {
    const order =
      sortBy === "createdAt"
        ? createdRank.get(a.id) - createdRank.get(b.id)
        : a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
    return sortOrder === "desc" ? -order : order;
  });

  const totalItems = filtered.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  const activeCount = filtered.filter(
    (jobTitle) => jobTitle.status !== JOB_TITLE_STATUS.INACTIVE,
  ).length;
  // Indicadores sobre o resultado inteiro, sem a paginação (SPEC-011, FR-011).
  const indicators = {
    activeCount,
    inactiveCount: totalItems - activeCount,
    totalCount: totalItems,
    collaboratorsCount: isMockJobTitleUsersServiceAvailable()
      ? filtered.reduce((sum, jobTitle) => sum + jobTitleUsage(jobTitle.id).linkedUsersCount, 0)
      : null,
  };

  return {
    items: filtered.slice(start, start + pageSize).map(withCollaboratorsCount),
    indicators,
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

function findJobTitleOrThrow(id) {
  const jobTitle = findJobTitleRecord(String(id ?? "").trim());

  if (!jobTitle) {
    throw new ApiRequestError("Cargo não encontrado.", {
      status: 404,
      code: "JOB_TITLE_NOT_FOUND",
    });
  }

  return jobTitle;
}

/** Colaboradores do cargo, ou `null` com o Serviço de Usuários fora (SPEC-011, D3). */
function withCollaboratorsCount(jobTitle) {
  return {
    ...jobTitle,
    collaboratorsCount: isMockJobTitleUsersServiceAvailable()
      ? jobTitleUsage(jobTitle.id).linkedUsersCount
      : null,
  };
}

/** Prévia de "Colaboradores vinculados": até três pessoas e o total (SPEC-011, D6). */
function linkedUsersOf(jobTitle) {
  if (!isMockJobTitleUsersServiceAvailable()) return null;

  const totalCount = jobTitleUsage(jobTitle.id).linkedUsersCount;

  return { items: MOCK_JOB_TITLE_LINKED_PEOPLE.slice(0, totalCount), totalCount };
}

/** `getJobTitle`: ativo ou inativo (RN-ORG-167). */
export async function getJobTitle(id, { roles } = {}) {
  await mockLatency();

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_READ);

  const jobTitle = withCollaboratorsCount(findJobTitleOrThrow(id));
  const count = jobTitle.collaboratorsCount;
  const detail = {
    ...jobTitle,
    propertiesCount: count === null ? null : Math.min(count, MOCK_JOB_TITLE_PROPERTIES),
  };
  // Sem `users.users.read`, a prévia não vem (FR-017).
  if (findPermissionsByRoles(roles).includes(PERMISSIONS.USERS_READ)) {
    detail.linkedUsers = linkedUsersOf(jobTitle);
  }

  return detail;
}

const JOB_TITLE_INPUT_FIELDS = ["name", "description"];

/**
 * `JobTitleInput`: nome obrigatório e descrição opcional. O cargo superior não
 * é aceito: tem rota própria, `updateJobTitleParent` (ADR-030), do menu
 * Vínculos (TASK-ORG-018).
 */
function readJobTitleInput(input = {}) {
  const unknownField = Object.keys(input).find(
    (field) => !JOB_TITLE_INPUT_FIELDS.includes(field),
  );
  if (unknownField) throw validationError(unknownField);

  const name = String(input.name ?? "").trim();
  if (!name) throw validationError("name");

  const description = String(input.description ?? "").trim();

  return { name, description };
}

function assertNotTheErrorScenario(name) {
  if (normalizeSearchValue(name) === MOCK_JOB_TITLE_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }
}

/** Nome único em todo o SURA, sem diferenciar maiúsculas e acentos (RN-ORG-78 e RN-ORG-81). */
function assertNameIsAvailable(name, ignoredId = null) {
  const normalizedName = normalizeSearchValue(name);
  const isDuplicated = allJobTitleRecords().some(
    (jobTitle) =>
      jobTitle.id !== ignoredId && normalizeSearchValue(jobTitle.name) === normalizedName,
  );

  if (isDuplicated) {
    throw new ApiRequestError("Já existe um cargo com este nome no SURA.", {
      status: 409,
      code: "JOB_TITLE_ALREADY_EXISTS",
    });
  }
}

/**
 * `createJobTitle`. Nasce ativo, com código gerado aqui (RN-ORG-106 e
 * RN-ORG-109). O cargo não pertence a um setor: os setores o escolhem no
 * catálogo (RN-ORG-201).
 *
 * `context.roles` existe só no mock, que não tem sessão: o servidor real deriva
 * as permissões do access token.
 */
export async function createJobTitle(input = {}, context = {}) {
  await mockLatency();

  assertPermission(context, PERMISSIONS.JOB_TITLES_CREATE);

  const values = readJobTitleInput(input);

  assertNotTheErrorScenario(values.name);
  assertNameIsAvailable(values.name);

  return addJobTitleRecord(values);
}

/** `updateJobTitle`: nome e descrição, sem `If-Match`; o cargo superior fica como está. */
export async function updateJobTitle(id, input = {}, { roles } = {}) {
  await mockLatency();

  const current = findJobTitleOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_UPDATE);

  const values = readJobTitleInput(input);

  assertNotTheErrorScenario(values.name);
  assertNameIsAvailable(values.name, current.id);

  const { description, ...rest } = current;

  return saveJobTitleRecord(rest, {
    name: values.name,
    ...(values.description ? { description: values.description } : {}),
  });
}

/**
 * `updateJobTitleParent` (ADR-030): o cargo superior precisa existir, estar
 * ativo e não ser o próprio cargo (`VALIDATION_ERROR` em `parentJobTitleId`);
 * um cargo abaixo deste formaria ciclo (`JOB_TITLE_HIERARCHY_CYCLE`). `null`
 * põe o cargo no topo. Nada mais do cargo muda.
 */
export async function updateJobTitleParent(id, { parentJobTitleId } = {}, { roles } = {}) {
  await mockLatency();

  const current = findJobTitleOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_UPDATE);

  if (parentJobTitleId === undefined) throw validationError("parentJobTitleId");

  if (parentJobTitleId !== null) {
    const parent = findJobTitleRecord(parentJobTitleId);

    if (!parent || parent.id === current.id || parent.status !== JOB_TITLE_STATUS.ACTIVE) {
      throw validationError("parentJobTitleId");
    }

    if (descendantIdsOf(current.id).has(parent.id)) {
      throw new ApiRequestError("O cargo superior escolhido está abaixo deste cargo.", {
        status: 409,
        code: "JOB_TITLE_HIERARCHY_CYCLE",
      });
    }
  }

  return saveJobTitleRecord(current, { parentJobTitleId });
}

function assertJobTitleNotInactive(jobTitle) {
  if (jobTitle.status !== JOB_TITLE_STATUS.INACTIVE) return;

  throw new ApiRequestError("Este cargo já está inativo.", {
    status: 409,
    code: "JOB_TITLE_ALREADY_INACTIVE",
  });
}

/**
 * O que impede a inativação e o que ela cancelaria ou reorganizaria, para a
 * recusa e para a consulta prévia (SPEC-010, D6). Só os ocupantes ativos
 * bloqueiam (RN-ORG-84); os convites pendentes e os cargos diretamente abaixo,
 * ativos ou inativos, vão à parte, em `details.effects` (ADR-052; D7).
 */
function assessInactivation(jobTitle) {
  // Sem o Serviço de Usuários não há como contar ocupantes nem convites: 503 e
  // nada muda (SPEC-007, D12).
  if (!isMockJobTitleUsersServiceAvailable()) {
    throw new ApiRequestError("Serviço indisponível.", {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
  }

  const { linkedUsersCount, pendingInvitationsCount } = jobTitleUsage(jobTitle.id);

  return operationImpact({
    blocked: linkedUsersCount > 0,
    code: "JOB_TITLE_HAS_LINKED_USERS",
    details: {
      linkedUsersCount,
      effects: {
        pendingInvitationsCount,
        subordinatesCount: subordinatesOf(jobTitle.id).length,
      },
    },
  });
}

/** `getJobTitleInactivationImpact`: só leitura, com a permissão da ação (FR-017). */
export async function getJobTitleInactivationImpact(id, { roles } = {}) {
  await mockLatency();

  const current = findJobTitleOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_UPDATE);
  assertJobTitleNotInactive(current);

  return assessInactivation(current);
}

/**
 * `inactivateJobTitle`. Recusada só com ocupantes ativos (RN-ORG-84).
 * Concluída, cancela os convites pendentes do cargo, com a quantidade em
 * `effects`, e passa os cargos diretamente abaixo ao superior do inativado, ou
 * ao topo (ADR-052; SPEC-010, D7 e D19). O cargo inativo continua nas listas
 * dos setores, sem poder ser escolhido de novo.
 */
export async function inactivateJobTitle(id, { roles } = {}) {
  await mockLatency();

  const current = findJobTitleOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_UPDATE);

  assertJobTitleNotInactive(current);
  assertNotBlocked(assessInactivation(current), "O cargo possui ocupantes ativos.");

  const cancelledInvitationsCount = cancelJobTitleInvitations(current.id);
  relinkSubordinates(current);
  const jobTitle = saveJobTitleRecord(current, { status: JOB_TITLE_STATUS.INACTIVE });

  return { ...jobTitle, effects: completedEffects(cancelledInvitationsCount) };
}

/**
 * `activateJobTitle`: reativa o cargo inativo, sem restaurar os ocupantes
 * anteriores (RN-ORG-83 e RN-ORG-87). Cargo ativo é 409
 * `JOB_TITLE_ALREADY_ACTIVE`.
 */
export async function activateJobTitle(id, { roles } = {}) {
  await mockLatency();

  const current = findJobTitleOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.JOB_TITLES_UPDATE);

  if (current.status !== JOB_TITLE_STATUS.INACTIVE) {
    throw new ApiRequestError("Este cargo já está ativo.", {
      status: 409,
      code: "JOB_TITLE_ALREADY_ACTIVE",
    });
  }

  return saveJobTitleRecord(current, { status: JOB_TITLE_STATUS.ACTIVE });
}
