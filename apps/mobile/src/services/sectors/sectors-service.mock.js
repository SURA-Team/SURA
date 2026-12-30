import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { assertNotBlocked, completedEffects, operationImpact } from "../mocks/operation-impact";
import { MOCK_PROPERTIES, sectorsOfType } from "../mocks/fixtures/properties-fixtures";
import { PROPERTY_STATUS } from "../properties/property-status";
import { JOB_TITLE_STATUS } from "../mocks/fixtures/job-titles-fixtures";
import {
  MOCK_SECTOR_CONFLICT_NAME,
  MOCK_SECTOR_ERROR_NAME,
  MOCK_SECTOR_JOB_TITLES_UNAVAILABLE,
  MOCK_TYPE_SECTORS_CONFLICT,
  MOCK_TYPE_SECTORS_UNAVAILABLE,
  PRESENCE_BY_PROPERTY_TYPE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
  SECTORS_PAGE_SIZE,
  isMockUsersServiceAvailable,
} from "../mocks/fixtures/sectors-fixtures";
import {
  cancelJobTitleInvitations,
  findJobTitleRecord,
  jobTitleUsage,
} from "../mocks/job-titles-store";
import {
  isPropertyType,
  propertyTypesOfSector,
  replaceSectorIdsOfType,
  sectorIdsOfType,
  sectorRefsOfType,
  sectorsEtagOfType,
} from "../mocks/property-type-sectors-store";
import {
  jobTitleIdsOfSector,
  replaceJobTitleIdsOfSector,
  sectorJobTitlesEtagOf,
} from "../mocks/sector-job-titles-store";
import {
  addSectorRecord,
  allSectorRecords,
  bumpSectorVersion,
  cancelSectorInvitations,
  countSectorInvitations,
  findSectorRecord,
  saveSectorRecord,
  sectorEtagOf,
} from "../mocks/sectors-store";
import { countSectorJobTitleLinks } from "../users/users-service.mock";
import { getPropertySector } from "../property-sectors/property-sectors-service.mock";

// Mock de cliente (ADR-021) das operações de setores, dos cargos do setor e dos
// setores do tipo de propriedade do contrato
// `estrutura-organizacional.openapi.yaml`. A presença é a lista derivada dos
// tipos de propriedade (ADR-017); o relatório é o próprio CSV, em bytes
// (ADR-018).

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

/**
 * `Sector` com `presence` e `propertiesCount` derivados dos tipos vigentes.
 * Como no org-api, o `propertiesCount` não conta as propriedades inativas.
 */
function present(sector) {
  const types = propertyTypesOfSector(sector.id);

  return {
    ...sector,
    // Com o Serviço de Usuários fora do ar, a contagem sai nula (SPEC-006, D8).
    collaboratorsCount: isMockUsersServiceAvailable() ? sector.collaboratorsCount : null,
    presence: types.map((type) => PRESENCE_BY_PROPERTY_TYPE[type]),
    propertiesCount: MOCK_PROPERTIES.filter(
      (property) =>
        property.status !== PROPERTY_STATUS.INACTIVE && types.includes(property.type),
    ).length,
  };
}

function allSectors() {
  return allSectorRecords().map(present);
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

function compareByName(a, b) {
  return a.name.localeCompare(b.name, "pt-BR", { sensitivity: "base" });
}

/**
 * Busca, filtros e ordenação de `listSectors` e de `exportSectorsReport`. Sem
 * `status`, os inativos ficam de fora (RN-ORG-167 e RN-ORG-168); `all` traz
 * ativos e inativos (DEC-012; SPEC-006, D1); `presence`
 * seleciona os setores cuja lista contém o valor. Ordem padrão: nome, `asc`. O
 * setor do mock não guarda a data de cadastro (`sortBy=createdAt`): a posição
 * invertida conta como a ordem de cadastro, porque os cadastrados na execução vêm
 * primeiro, do mais novo ao mais antigo.
 */
function filterSectors({ search = "", filters = {}, sortBy = "name", sortOrder = "asc" } = {}) {
  const normalizedSearch = normalizeSearchValue(search);
  const sectors = allSectors();
  const createdRank = new Map(sectors.map((sector, index) => [sector.id, sectors.length - index]));

  return sectors
    .filter((sector) => {
      const matchesSearch =
        !normalizedSearch ||
        normalizeSearchValue(sector.name).includes(normalizedSearch);
      const matchesPresence =
        !filters.presence || sector.presence.includes(filters.presence);
      const matchesType = !filters.type || sector.type === filters.type;
      let matchesStatus = sector.status !== SECTOR_STATUS.INACTIVE;
      if (filters.status === "all") matchesStatus = true;
      else if (filters.status) matchesStatus = sector.status === filters.status;

      return matchesSearch && matchesPresence && matchesType && matchesStatus;
    })
    .sort((a, b) => {
      const order =
        sortBy === "createdAt"
          ? createdRank.get(a.id) - createdRank.get(b.id)
          : compareByName(a, b);
      return sortOrder === "desc" ? -order : order;
    });
}

/** `listSectors`: mesmo formato paginado de `listProperties`. */
export async function listSectors({
  page = 1,
  pageSize = SECTORS_PAGE_SIZE,
  search = "",
  filters = {},
  sortBy,
  sortOrder,
} = {}) {
  await mockLatency();

  const filteredSectors = filterSectors({ search, filters, sortBy, sortOrder });
  const totalItems = filteredSectors.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: filteredSectors.slice(start, start + pageSize),
    pagination: {
      page: safePage,
      pageSize,
      totalItems,
      totalPages,
    },
  };
}

export const SECTOR_PRESENCE_METRICS = Object.freeze({
  PROPERTIES: "properties",
  COLLABORATORS: "collaborators",
});

const COUNT_FIELD_BY_METRIC = Object.freeze({
  [SECTOR_PRESENCE_METRICS.PROPERTIES]: "propertiesCount",
  [SECTOR_PRESENCE_METRICS.COLLABORATORS]: "collaboratorsCount",
});

/** Ordena do maior para o menor; o empate mantém a ordem da base. */
function rankBy(sectors, field) {
  return sectors
    .map((sector, index) => ({ sector, index }))
    .sort((a, b) => b.sector[field] - a.sector[field] || a.index - b.index)
    .map(({ sector }) => sector);
}

/**
 * `getSectorPresenceRanking`: setores ativos, do maior para o menor. Sem
 * `limit`, vêm todos.
 */
export async function getSectorPresenceRanking({
  metric = SECTOR_PRESENCE_METRICS.PROPERTIES,
  limit = Infinity,
} = {}) {
  await mockLatency();

  const safeMetric = COUNT_FIELD_BY_METRIC[metric]
    ? metric
    : SECTOR_PRESENCE_METRICS.PROPERTIES;
  const field = COUNT_FIELD_BY_METRIC[safeMetric];
  const safeLimit = Number.isFinite(limit) ? Math.max(0, Math.trunc(limit)) : undefined;
  const active = allSectors().filter(
    (sector) => sector.status === SECTOR_STATUS.ACTIVE,
  );

  // Sem o Serviço de Usuários, os colaboradores saem nulos e a lista fica na
  // ordem por nome, como no `org-api` (TASK-ORG-026; SPEC-006, D8).
  const withoutCounts =
    safeMetric === SECTOR_PRESENCE_METRICS.COLLABORATORS && !isMockUsersServiceAvailable();
  const ranked = withoutCounts ? [...active].sort(compareByName) : rankBy(active, field);
  const items = ranked.slice(0, safeLimit).map((sector) => ({
    id: sector.id,
    name: sector.name,
    presence: sector.presence,
    value: withoutCounts ? null : sector[field],
  }));

  return {
    metric: safeMetric,
    items,
    max: withoutCounts ? null : items.reduce((max, item) => Math.max(max, item.value), 0),
  };
}

// Rótulos do relatório: o servidor traduz cabeçalhos e valores (ADR-018).
const REPORT_HEADER = ["Setor", "Tipo", "Presença", "Propriedades", "Colaboradores", "Status"];
const REPORT_STATUS_LABELS = Object.freeze({
  [SECTOR_STATUS.ACTIVE]: "Ativo",
  [SECTOR_STATUS.INACTIVE]: "Inativo",
});

function labelOf(options, value) {
  return options.find((option) => option.value === value)?.label ?? value;
}

/** Aspas duplas, com duplicação interna, quando o valor pede (ADR-018). */
function csvCell(value) {
  const text = String(value ?? "");

  return /[;"\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/** UTF-8 com a marca de ordem de byte, que faz o Excel em português ler os acentos. */
function utf8WithBom(text) {
  const bytes = [0xef, 0xbb, 0xbf];

  for (const char of text) {
    const code = char.codePointAt(0);

    if (code < 0x80) {
      bytes.push(code);
    } else if (code < 0x800) {
      bytes.push(0xc0 | (code >> 6), 0x80 | (code & 0x3f));
    } else if (code < 0x10000) {
      bytes.push(0xe0 | (code >> 12), 0x80 | ((code >> 6) & 0x3f), 0x80 | (code & 0x3f));
    } else {
      bytes.push(
        0xf0 | (code >> 18),
        0x80 | ((code >> 12) & 0x3f),
        0x80 | ((code >> 6) & 0x3f),
        0x80 | (code & 0x3f),
      );
    }
  }

  return Uint8Array.from(bytes);
}

/**
 * `exportSectorsReport`: o próprio arquivo, como na resposta `text/csv` da API,
 * no formato do ADR-018 — `;`, UTF-8 com BOM, aspas duplas e rótulos em
 * português. Mesma busca e filtros da listagem, sem paginação.
 *
 * A busca `erro` simula a falha interna do servidor.
 */
export async function exportSectorsReport({ search = "", filters = {} } = {}) {
  await mockLatency();

  if (normalizeSearchValue(search) === MOCK_SECTOR_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }

  const rows = filterSectors({ search, filters }).map((sector) => [
    sector.name,
    labelOf(SECTOR_TYPE_OPTIONS, sector.type),
    sector.presence.map((value) => labelOf(SECTOR_PRESENCE_OPTIONS, value)).join(", "),
    sector.propertiesCount,
    sector.collaboratorsCount,
    REPORT_STATUS_LABELS[sector.status] ?? sector.status,
  ]);
  const content = [REPORT_HEADER, ...rows]
    .map((row) => row.map(csvCell).join(";"))
    .join("\r\n");
  const date = new Date().toISOString().slice(0, 10);

  return {
    bytes: utf8WithBom(`${content}\r\n`),
    contentType: "text/csv; charset=utf-8",
    fileName: `relatorio-setores-${date}.csv`,
  };
}

function assertPropertyType(type) {
  if (!isPropertyType(type)) throw validationError("type");
}

/** `getPropertyTypeSectors`: `{ type, sectors, etag }`. */
export async function getPropertyTypeSectors(type) {
  await mockLatency();

  assertPropertyType(type);

  return {
    type,
    sectors: sectorRefsOfType(type),
    // Ativas e inativas (DEC-067 q1); o mock conta as das fixtures.
    propertiesCount: MOCK_PROPERTIES.filter((property) => property.type === type).length,
    etag: sectorsEtagOfType(type),
  };
}

/**
 * Cenário determinístico do HTTP 412: incluir `MOCK_TYPE_SECTORS_CONFLICT` no
 * tipo dele simula outra pessoa incluindo o mesmo setor antes. A versão avança
 * e o envio cai no 412; a lista recarregada já traz o setor.
 */
function simulateConcurrentChange(type, sectorIds) {
  const { type: conflictType, sectorId } = MOCK_TYPE_SECTORS_CONFLICT;
  const current = sectorIdsOfType(type);

  if (type !== conflictType || !sectorIds.includes(sectorId) || current.includes(sectorId)) {
    return;
  }

  replaceSectorIdsOfType(type, [...current, sectorId]);
}

// Limite de itens das consultas prévias de retirada, do contrato.
const REMOVAL_IMPACT_MAX_ITEMS = 100;

/**
 * Itens que sairiam da lista, na consulta prévia de retirada: de 1 a 100, todos
 * da lista atual; fora disso, 400 em `field`, o nome do parâmetro no contrato
 * (SPEC-010, D6). Repetidos contam uma vez.
 */
function readRemovedIds(ids, currentIds, field) {
  if (
    !Array.isArray(ids) ||
    ids.length === 0 ||
    ids.length > REMOVAL_IMPACT_MAX_ITEMS ||
    ids.some((id) => !currentIds.includes(id))
  ) {
    throw validationError(field);
  }

  return [...new Set(ids)];
}

function sum(counts) {
  return counts.reduce((total, count) => total + count, 0);
}

function propertyIdsOfType(type) {
  return MOCK_PROPERTIES.filter((property) => property.type === type).map(
    (property) => property.id,
  );
}

/**
 * Propriedades do tipo que ainda têm usuários ativos no setor, no formato de
 * `details.sectors[].properties[]` do contrato: `linkedUsersCount` e, à parte,
 * em `effects`, os convites que seriam cancelados em cada uma (TASK-DOC-066).
 *
 * Como no `org-api`, contam só os usuários do setor nas propriedades do tipo.
 * As contagens do mock são sintéticas: só o setor que já estava no tipo nas
 * fixtures tem usuários nele. O setor incluído no tipo durante a execução não
 * tem ninguém nas propriedades dele e é retirado, mesmo com usuários em
 * propriedades de outro tipo.
 */
function blockingPropertiesOf(type, sector) {
  if (sector.collaboratorsCount <= 0) return [];
  if (!sectorsOfType(type).some((original) => original.id === sector.id)) return [];

  const sectorsCount = Math.max(1, sectorIdsOfType(type).length);

  return MOCK_PROPERTIES.filter(
    (property) => property.type === type && property.teamSize > 0,
  ).map((property) => ({
    id: property.id,
    name: property.name,
    linkedUsersCount: Math.max(1, Math.round(property.teamSize / sectorsCount)),
    effects: { pendingInvitationsCount: countSectorInvitations(sector.id, [property.id]) },
  }));
}

/** HTTP 503 do Serviço de Usuários indisponível na retirada (contrato e TASK-DOC-066). */
function usersServiceUnavailable() {
  return new ApiRequestError("Serviço temporariamente indisponível.", {
    status: 503,
    code: "SERVICE_UNAVAILABLE",
  });
}

/**
 * O que impede a retirada dos setores do tipo e o que ela cancelaria, para a
 * recusa e para a consulta prévia (SPEC-010, D6). Só os usuários bloqueiam; o
 * total de convites inclui os dos setores e das propriedades que não bloqueiam
 * e por isso não aparecem em `details.sectors` (ADR-052).
 */
function assessTypeSectorsRemoval(type, removedIds) {
  if (
    type === MOCK_TYPE_SECTORS_UNAVAILABLE.type &&
    removedIds.includes(MOCK_TYPE_SECTORS_UNAVAILABLE.sectorId)
  ) {
    throw usersServiceUnavailable();
  }

  const propertyIds = propertyIdsOfType(type);
  const sectors = removedIds
    .map(findSectorRecord)
    .map((sector) => ({
      id: sector.id,
      name: sector.name,
      properties: blockingPropertiesOf(type, sector),
    }))
    .filter((sector) => sector.properties.length > 0);

  return operationImpact({
    blocked: sectors.length > 0,
    code: "SECTOR_HAS_LINKED_USERS",
    details: {
      sectors,
      effects: {
        pendingInvitationsCount: sum(
          removedIds.map((id) => countSectorInvitations(id, propertyIds)),
        ),
      },
    },
  });
}

/**
 * `getPropertyTypeSectorsRemovalImpact`: só leitura, com a permissão da ação.
 * `sectorIds` são os setores que sairiam da lista (SPEC-010, FR-017).
 */
export async function getPropertyTypeSectorsRemovalImpact(
  type,
  { sectorIds } = {},
  { roles } = {},
) {
  await mockLatency();

  assertPropertyType(type);
  assertPermission({ roles }, PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE);

  return assessTypeSectorsRemoval(
    type,
    readRemovedIds(sectorIds, sectorIdsOfType(type), "sectorId"),
  );
}

/**
 * `replacePropertyTypeSectors`: substitui a lista completa, de uma vez, ou não
 * aplica nada (ADR-017). Repetidos contam uma vez; id inexistente é 400; retirar
 * setor com colaboradores em alguma propriedade do tipo é 409
 * `SECTOR_HAS_LINKED_USERS`, com `details.sectors`; sem `etag` é 428 e com
 * `etag` desatualizado é 412. Os convites pendentes dos setores retirados não
 * bloqueiam: são cancelados, com a quantidade em `effects` (ADR-052). Retirar
 * `MOCK_TYPE_SECTORS_UNAVAILABLE` é 503, também na consulta prévia.
 *
 * `context.roles` existe só no mock, que não tem sessão: o servidor real deriva
 * as permissões do access token.
 */
export async function replacePropertyTypeSectors(
  type,
  { sectorIds } = {},
  { etag, roles } = {},
) {
  await mockLatency();

  assertPropertyType(type);
  assertPermission({ roles }, PERMISSIONS.PROPERTY_TYPE_SECTORS_UPDATE);

  if (!Array.isArray(sectorIds) || sectorIds.some((id) => typeof id !== "string")) {
    throw validationError("sectorIds");
  }

  if (!etag) {
    throw new ApiRequestError("Informe a versão do registro no header If-Match.", {
      status: 428,
      code: "PRECONDITION_REQUIRED",
    });
  }

  simulateConcurrentChange(type, sectorIds);

  if (etag !== sectorsEtagOfType(type)) {
    throw new ApiRequestError(
      "O registro foi alterado por outra pessoa. Recarregue e tente novamente.",
      { status: 412, code: "PRECONDITION_FAILED" },
    );
  }

  const ids = [...new Set(sectorIds)];
  if (ids.some((id) => !findSectorRecord(id))) {
    throw validationError("sectorIds");
  }

  const removedIds = sectorIdsOfType(type).filter((id) => !ids.includes(id));
  assertNotBlocked(
    assessTypeSectorsRemoval(type, removedIds),
    "O setor possui colaboradores vinculados em propriedades do tipo.",
  );

  const propertyIds = propertyIdsOfType(type);
  const cancelledInvitationsCount = sum(
    removedIds.map((id) => cancelSectorInvitations(id, propertyIds)),
  );
  replaceSectorIdsOfType(type, ids);

  return {
    type,
    sectors: sectorRefsOfType(type),
    etag: sectorsEtagOfType(type),
    effects: completedEffects(cancelledInvitationsCount),
  };
}

/** `getSectorFormOptions`: cargos ficam em `listJobTitles` (ADR-020). */
export async function getSectorFormOptions() {
  await mockLatency();

  return { types: SECTOR_TYPE_OPTIONS.map((option) => ({ ...option })) };
}

function findSectorOrThrow(id) {
  const sector = findSectorRecord(String(id ?? "").trim());

  if (!sector) {
    throw new ApiRequestError("Setor não encontrado.", {
      status: 404,
      code: "SECTOR_NOT_FOUND",
    });
  }

  return sector;
}

/** `getSector`: ativo ou inativo (RN-ORG-167), com o `ETag` da versão atual. */
export async function getSector(id) {
  await mockLatency();

  const sector = findSectorOrThrow(id);

  return { sector: present(sector), etag: sectorEtagOf(sector.id) };
}

/**
 * `If-Match` obrigatório (428) e igual à versão atual (412), como no ADR-017.
 * O nome `MOCK_SECTOR_CONFLICT_NAME` simula outra pessoa salvando antes.
 */
function assertCurrentVersion(sector, etag, nextName) {
  if (!etag) {
    throw new ApiRequestError("Informe a versão do registro no header If-Match.", {
      status: 428,
      code: "PRECONDITION_REQUIRED",
    });
  }

  if (normalizeSearchValue(nextName) === MOCK_SECTOR_CONFLICT_NAME) {
    bumpSectorVersion(sector.id);
  }

  if (etag !== sectorEtagOf(sector.id)) {
    throw new ApiRequestError(
      "O registro foi alterado por outra pessoa. Recarregue e tente novamente.",
      { status: 412, code: "PRECONDITION_FAILED" },
    );
  }
}

/**
 * Entrada de `createSector` e de `SectorUpdateInput`: campo desconhecido,
 * ausente ou inválido vira `VALIDATION_ERROR` com `details.field` (ADR-011).
 * Nome e tipo são obrigatórios (RN-ORG-200).
 */
function readSectorInput(input = {}, allowedFields) {
  const unknownField = Object.keys(input).find((field) => !allowedFields.includes(field));
  if (unknownField) throw validationError(unknownField);

  const name = String(input.name ?? "").trim();
  if (!name) throw validationError("name");
  if (!SECTOR_TYPE_OPTIONS.some((option) => option.value === input.type)) {
    throw validationError("type");
  }

  return { name, type: input.type };
}

function assertNotTheErrorScenario(name) {
  if (normalizeSearchValue(name) === MOCK_SECTOR_ERROR_NAME) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }
}

/** Nome único, sem diferenciar maiúsculas e acentos (RN-ORG-67). */
function assertNameIsAvailable(name, ignoredId = null) {
  const normalizedName = normalizeSearchValue(name);
  const isDuplicated = allSectorRecords().some(
    (sector) => sector.id !== ignoredId && normalizeSearchValue(sector.name) === normalizedName,
  );

  if (isDuplicated) {
    throw new ApiRequestError("Já existe um setor com este nome.", {
      status: 409,
      code: "SECTOR_ALREADY_EXISTS",
    });
  }
}

/** Cargos do setor no formato `JobTitle`, na ordem gravada. */
function jobTitlesOfSector(sectorId) {
  return jobTitleIdsOfSector(sectorId).map(findJobTitleRecord).filter(Boolean);
}

/**
 * Lista pretendida de cargos: repetidos contam uma vez; inexistente é 400, e
 * cargo inativo também, a menos que já esteja na lista atual (o cargo inativo
 * continua nas listas, sem poder ser escolhido de novo; RN-ORG-98).
 */
function readJobTitleIds(jobTitleIds, currentIds = []) {
  if (!Array.isArray(jobTitleIds) || jobTitleIds.some((id) => typeof id !== "string")) {
    throw validationError("jobTitleIds");
  }

  const ids = [...new Set(jobTitleIds)];
  const isInvalid = ids.some((id) => {
    const jobTitle = findJobTitleRecord(id);
    return (
      !jobTitle ||
      (jobTitle.status === JOB_TITLE_STATUS.INACTIVE && !currentIds.includes(id))
    );
  });

  if (isInvalid) throw validationError("jobTitleIds");

  return ids;
}

/**
 * `createSector`. Nasce ativo, com presença vazia e contagens em zero; o
 * código interno é gerado aqui (RN-ORG-66). `jobTitleIds` é opcional e a tela
 * não o envia: o cadastro não pede cargos (RN-ORG-200 e TASK-DOC-043).
 *
 * `context.roles` existe só no mock, que não tem sessão: o servidor real deriva
 * as permissões do access token.
 */
export async function createSector(input = {}, context = {}) {
  await mockLatency();

  assertPermission(context, PERMISSIONS.SECTORS_CREATE);

  const { jobTitleIds, ...sectorInput } = input;
  const values = readSectorInput(sectorInput, ["name", "type"]);
  const ids = jobTitleIds === undefined ? [] : readJobTitleIds(jobTitleIds);

  assertNotTheErrorScenario(values.name);
  assertNameIsAvailable(values.name);

  const sector = addSectorRecord(values);
  replaceJobTitleIdsOfSector(sector.id, ids);

  return { ...present(sector), jobTitles: jobTitlesOfSector(sector.id) };
}

/**
 * `updateSector`: nome e tipo. Situação, cargos e presença têm operações
 * próprias. O tipo continua editável e obrigatório (SPEC-006, FR-014).
 */
export async function updateSector(id, input = {}, { etag, roles } = {}) {
  await mockLatency();

  const current = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTORS_UPDATE);

  const values = readSectorInput(input, ["name", "type"]);

  assertCurrentVersion(current, etag, values.name);
  assertNotTheErrorScenario(values.name);
  assertNameIsAvailable(values.name, current.id);

  const sector = saveSectorRecord(current, values);

  return { sector: present(sector), etag: sectorEtagOf(sector.id) };
}

function assertSectorNotInactive(sector, message) {
  if (sector.status !== SECTOR_STATUS.INACTIVE) return;

  throw new ApiRequestError(message, { status: 409, code: "SECTOR_ALREADY_INACTIVE" });
}

/**
 * O que impede a inativação e o que ela cancelaria ou retiraria, para a recusa e
 * para a consulta prévia (SPEC-010, D6). Só o vínculo com tipo de propriedade
 * bloqueia (RN-ORG-61); usuários, convites, responsabilidades e cargos da lista,
 * não (ADR-052).
 */
function assessInactivation(sector) {
  // Sem o Serviço de Usuários não há como contar os convites a cancelar: 503 e
  // nada muda (SPEC-006, D15; FR-012).
  if (!isMockUsersServiceAvailable()) {
    throw new ApiRequestError("Serviço temporariamente indisponível.", {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
  }

  const propertyTypes = propertyTypesOfSector(sector.id);

  return operationImpact({
    blocked: propertyTypes.length > 0,
    code: "SECTOR_HAS_LINKED_USERS",
    details: {
      propertyTypes,
      effects: {
        pendingInvitationsCount: countSectorInvitations(sector.id),
        removedJobTitlesCount: jobTitleIdsOfSector(sector.id).length,
      },
    },
  });
}

/** `getSectorInactivationImpact`: só leitura, com a permissão da ação (FR-017). */
export async function getSectorInactivationImpact(id, { roles } = {}) {
  await mockLatency();

  const current = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTORS_UPDATE);
  assertSectorNotInactive(current, "Este setor já está inativo.");

  return assessInactivation(current);
}

/**
 * `inactivateSector`. Recusada só enquanto o setor estiver em algum tipo de
 * propriedade (RN-ORG-61). Concluída, cancela os convites pendentes do setor,
 * com a quantidade em `effects`, e esvazia a lista de cargos dele; os cargos
 * continuam ativos e nas listas dos demais setores (ADR-052; SPEC-010, D8).
 */
export async function inactivateSector(id, { etag, roles } = {}) {
  await mockLatency();

  const current = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTORS_UPDATE);
  assertCurrentVersion(current, etag);

  assertSectorNotInactive(current, "Este setor já está inativo.");
  assertNotBlocked(assessInactivation(current), "O setor possui vínculos ativos.");

  const cancelledInvitationsCount = cancelSectorInvitations(current.id);
  replaceJobTitleIdsOfSector(current.id, []);
  const sector = saveSectorRecord(current, { status: SECTOR_STATUS.INACTIVE });

  return {
    sector: present(sector),
    etag: sectorEtagOf(sector.id),
    effects: completedEffects(cancelledInvitationsCount),
  };
}

/**
 * `activateSector`: reativa o setor inativo, sem restaurar vínculos anteriores
 * (RN-ORG-70 e RN-ORG-71). Setor ativo é 409 `SECTOR_ALREADY_ACTIVE`; sem
 * `etag` é 428 e com `etag` desatualizado é 412.
 */
export async function activateSector(id, { etag, roles } = {}) {
  await mockLatency();

  const current = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTORS_UPDATE);
  assertCurrentVersion(current, etag);

  if (current.status !== SECTOR_STATUS.INACTIVE) {
    throw new ApiRequestError("O setor já está ativo.", {
      status: 409,
      code: "SECTOR_ALREADY_ACTIVE",
    });
  }

  const sector = saveSectorRecord(current, { status: SECTOR_STATUS.ACTIVE });

  return { sector: present(sector), etag: sectorEtagOf(sector.id) };
}

/** `getSectorJobTitles`: `{ sectorId, jobTitles, etag }`. */
export async function getSectorJobTitles(id) {
  await mockLatency();

  const sector = findSectorOrThrow(id);

  return {
    sectorId: sector.id,
    jobTitles: jobTitlesOfSector(sector.id).map((jobTitle) => ({
      ...jobTitle,
      collaboratorsCount: isMockUsersServiceAvailable()
        ? countSectorJobTitleLinks(sector.id, jobTitle.id)
        : null,
    })),
    etag: sectorJobTitlesEtagOf(sector.id),
  };
}

/** `listSectorPropertyManagement` (SPEC-011). */
export async function listSectorPropertyManagement(
  sectorId,
  { page = 1, pageSize = 20, search = "", filters = {} } = {},
) {
  await mockLatency();

  const sector = findSectorOrThrow(sectorId);
  const types = propertyTypesOfSector(sector.id);
  const available = isMockUsersServiceAvailable();
  const term = normalizeSearchValue(search);

  const units = await Promise.all(
    MOCK_PROPERTIES.filter(
      (property) =>
        types.includes(property.type) &&
        (!filters.status || property.status === filters.status) &&
        (!filters.region || property.region === filters.region),
    )
      .sort(compareByName)
      .map(async (property) => {
        const detail = await getPropertySector(property.id, sector.id);
        const primary = detail.managers.find((manager) => manager.primary);

        return {
          property: {
            id: property.id,
            name: property.name,
            status: property.status,
            region: property.region,
          },
          ...(primary
            ? {
                primaryManager: available
                  ? { id: primary.id, name: primary.name }
                  : { id: primary.id },
              }
            : {}),
          teamCount: available ? detail.collaboratorsCount : null,
        };
      }),
  );
  const found = units.filter(
    (unit) =>
      !term ||
      normalizeSearchValue(unit.property.name).includes(term) ||
      normalizeSearchValue(unit.primaryManager?.name ?? "").includes(term),
  );
  const totalPages = Math.ceil(found.length / pageSize);
  const safePage = Math.min(Math.max(page, 1), Math.max(1, totalPages));

  return {
    items: found.slice((safePage - 1) * pageSize, safePage * pageSize),
    pagination: { page: safePage, pageSize, totalItems: found.length, totalPages },
  };
}

/** Uso do cargo no setor; sem colaboradores, o setor não tem ocupantes nem convites. */
function jobTitleUsageInSector(sector, jobTitleId) {
  if (sector.collaboratorsCount > 0) return jobTitleUsage(jobTitleId);

  return { linkedUsersCount: 0, pendingInvitationsCount: 0 };
}

/**
 * O que impede a retirada dos cargos da lista do setor e o que ela cancelaria,
 * para a recusa e para a consulta prévia (SPEC-010, D6). Só os ocupantes ativos
 * bloqueiam (RN-ORG-203); o total de convites inclui os dos cargos sem
 * ocupantes, que não aparecem em `details.jobTitles` (ADR-052).
 */
function assessJobTitlesRemoval(sector, removedIds) {
  if (
    sector.id === MOCK_SECTOR_JOB_TITLES_UNAVAILABLE.sectorId &&
    removedIds.includes(MOCK_SECTOR_JOB_TITLES_UNAVAILABLE.jobTitleId)
  ) {
    throw usersServiceUnavailable();
  }

  const removed = removedIds.map((jobTitleId) => ({
    id: jobTitleId,
    name: findJobTitleRecord(jobTitleId)?.name,
    ...jobTitleUsageInSector(sector, jobTitleId),
  }));
  const jobTitles = removed
    .filter(({ linkedUsersCount }) => linkedUsersCount > 0)
    .map(({ pendingInvitationsCount, ...jobTitle }) => ({
      ...jobTitle,
      effects: { pendingInvitationsCount },
    }));

  return operationImpact({
    blocked: jobTitles.length > 0,
    code: "JOB_TITLE_HAS_LINKED_USERS",
    details: {
      jobTitles,
      effects: {
        pendingInvitationsCount: sum(removed.map((item) => item.pendingInvitationsCount)),
      },
    },
  });
}

/**
 * `getSectorJobTitlesRemovalImpact`: só leitura, com a permissão da ação.
 * `jobTitleIds` são os cargos que sairiam da lista (SPEC-010, FR-017).
 */
export async function getSectorJobTitlesRemovalImpact(
  id,
  { jobTitleIds } = {},
  { roles } = {},
) {
  await mockLatency();

  const sector = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTOR_JOB_TITLES_UPDATE);
  assertSectorNotInactive(sector, "Este setor está inativo e não recebe cargos.");

  return assessJobTitlesRemoval(
    sector,
    readRemovedIds(jobTitleIds, jobTitleIdsOfSector(sector.id), "jobTitleId"),
  );
}

/**
 * `replaceSectorJobTitles`: substitui a lista completa, de uma vez, ou não
 * aplica nada (RN-ORG-98). Setor inativo é 409 `SECTOR_ALREADY_INACTIVE`;
 * retirar cargo com ocupantes, num setor com colaboradores, é 409
 * `JOB_TITLE_HAS_LINKED_USERS` com `details.jobTitles`; sem `etag` é 428 e com
 * `etag` desatualizado é 412. Os convites pendentes dos cargos retirados não
 * bloqueiam: são cancelados, com a quantidade em `effects` (ADR-052). Retirar
 * `MOCK_SECTOR_JOB_TITLES_UNAVAILABLE` é 503, também na consulta prévia.
 *
 * A tela da lista de cargos do setor é do menu Vínculos (TASK-DOC-043).
 */
export async function replaceSectorJobTitles(id, { jobTitleIds } = {}, { etag, roles } = {}) {
  await mockLatency();

  const sector = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTOR_JOB_TITLES_UPDATE);

  if (!etag) {
    throw new ApiRequestError("Informe a versão do registro no header If-Match.", {
      status: 428,
      code: "PRECONDITION_REQUIRED",
    });
  }

  if (etag !== sectorJobTitlesEtagOf(sector.id)) {
    throw new ApiRequestError(
      "O registro foi alterado por outra pessoa. Recarregue e tente novamente.",
      { status: 412, code: "PRECONDITION_FAILED" },
    );
  }

  assertSectorNotInactive(sector, "Este setor está inativo e não recebe cargos.");

  const currentIds = jobTitleIdsOfSector(sector.id);
  const ids = readJobTitleIds(jobTitleIds, currentIds);

  const removedIds = currentIds.filter((jobTitleId) => !ids.includes(jobTitleId));
  assertNotBlocked(
    assessJobTitlesRemoval(sector, removedIds),
    "O cargo possui ocupantes no setor.",
  );

  const cancelledInvitationsCount =
    sector.collaboratorsCount > 0 ? sum(removedIds.map(cancelJobTitleInvitations)) : 0;
  replaceJobTitleIdsOfSector(sector.id, ids);

  return {
    sectorId: sector.id,
    jobTitles: jobTitlesOfSector(sector.id),
    etag: sectorJobTitlesEtagOf(sector.id),
    effects: completedEffects(cancelledInvitationsCount),
  };
}
