import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { MOCK_PROPERTIES, sectorsOfType } from "../mocks/fixtures/properties-fixtures";
import { PROPERTY_STATUS } from "../properties/property-status";
import { JOB_TITLE_STATUS, MOCK_JOB_TITLE_LINKED_USERS } from "../mocks/fixtures/job-titles-fixtures";
import {
  MOCK_SECTOR_CONFLICT_NAME,
  MOCK_SECTOR_ERROR_NAME,
  MOCK_SECTOR_JOB_TITLES_UNAVAILABLE,
  MOCK_TYPE_SECTOR_PENDING_INVITATIONS,
  MOCK_TYPE_SECTORS_CONFLICT,
  MOCK_TYPE_SECTORS_UNAVAILABLE,
  PRESENCE_BY_PROPERTY_TYPE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
  SECTORS_PAGE_SIZE,
  isMockUsersServiceAvailable,
} from "../mocks/fixtures/sectors-fixtures";
import { findJobTitleRecord } from "../mocks/job-titles-store";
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
  findSectorRecord,
  saveSectorRecord,
  sectorEtagOf,
} from "../mocks/sectors-store";
import {
  cancelSectorPendingInvitations,
  countSectorJobTitleLinks,
  countSectorPendingInvitations,
} from "../users/users-service.mock";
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
 * seleciona os setores cuja lista contém o valor. Ordem padrão: nome, `asc`.
 */
function filterSectors({ search = "", filters = {}, sortOrder = "asc" } = {}) {
  const normalizedSearch = normalizeSearchValue(search);

  return allSectors()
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
    .sort((a, b) => (sortOrder === "desc" ? compareByName(b, a) : compareByName(a, b)));
}

/** `listSectors`: mesmo formato paginado de `listProperties`. */
export async function listSectors({
  page = 1,
  pageSize = SECTORS_PAGE_SIZE,
  search = "",
  filters = {},
  sortOrder,
} = {}) {
  await mockLatency();

  const filteredSectors = filterSectors({ search, filters, sortOrder });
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

/**
 * Propriedades do tipo que ainda têm usuários ativos no setor, no formato de
 * `details.sectors[].properties[]` do contrato: `linkedUsersCount` e, à parte,
 * em `effects`, os convites que seriam cancelados (TASK-DOC-066). Os convites
 * do setor no tipo ficam na primeira propriedade.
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
  const invitations = typeSectorInvitationsOf(type, sector.id);

  return MOCK_PROPERTIES.filter(
    (property) => property.type === type && property.teamSize > 0,
  ).map((property, index) => ({
    id: property.id,
    name: property.name,
    linkedUsersCount: Math.max(1, Math.round(property.teamSize / sectorsCount)),
    effects: { pendingInvitationsCount: index === 0 ? invitations : 0 },
  }));
}

/** Convites pendentes do setor nas propriedades do tipo. */
function typeSectorInvitationsOf(type, sectorId) {
  return MOCK_TYPE_SECTOR_PENDING_INVITATIONS[type]?.[sectorId] ?? 0;
}

/** HTTP 503 do Serviço de Usuários indisponível na retirada (contrato e TASK-DOC-066). */
function usersServiceUnavailable() {
  return new ApiRequestError("Serviço temporariamente indisponível.", {
    status: 503,
    code: "SERVICE_UNAVAILABLE",
  });
}

/**
 * `replacePropertyTypeSectors`: substitui a lista completa, de uma vez, ou não
 * aplica nada (ADR-017). Repetidos contam uma vez; id inexistente é 400; retirar
 * setor com usuários ativos em alguma propriedade do tipo é 409
 * `SECTOR_HAS_LINKED_USERS`, com `details.sectors` e o total dos convites que
 * seriam cancelados em `details.effects`; convites pendentes não impedem a
 * retirada (TASK-DOC-066); retirar `MOCK_TYPE_SECTORS_UNAVAILABLE` é 503; sem
 * `etag` é 428 e com `etag` desatualizado é 412.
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

  if (
    type === MOCK_TYPE_SECTORS_UNAVAILABLE.type &&
    removedIds.includes(MOCK_TYPE_SECTORS_UNAVAILABLE.sectorId)
  ) {
    throw usersServiceUnavailable();
  }

  const blocked = removedIds
    .map(findSectorRecord)
    .map((sector) => ({
      id: sector.id,
      name: sector.name,
      properties: blockingPropertiesOf(type, sector),
    }))
    .filter((sector) => sector.properties.length > 0);

  if (blocked.length > 0) {
    throw new ApiRequestError(
      "O setor possui colaboradores vinculados em propriedades do tipo.",
      {
        status: 409,
        code: "SECTOR_HAS_LINKED_USERS",
        details: {
          sectors: blocked,
          // O total da operação, inclusive dos setores retirados sem usuários ativos.
          effects: {
            pendingInvitationsCount: removedIds.reduce(
              (total, id) => total + typeSectorInvitationsOf(type, id),
              0,
            ),
          },
        },
      },
    );
  }

  replaceSectorIdsOfType(type, ids);

  return { type, sectors: sectorRefsOfType(type), etag: sectorsEtagOfType(type) };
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

/**
 * `inactivateSector`. Bloqueada só pelo vínculo com algum tipo de propriedade,
 * com `details.propertyTypes` e `details.effects.pendingInvitationsCount`,
 * presente mesmo com 0. Inativado, o setor sai da lista de cargos dele (os
 * cargos continuam ativos e nos demais setores) e os convites pendentes dele
 * são cancelados. Com o Serviço de Usuários fora do ar, 503 e nada muda
 * (SPEC-006, D15; FR-012 e FR-013).
 */
export async function inactivateSector(id, { etag, roles } = {}) {
  await mockLatency();

  const current = findSectorOrThrow(id);

  assertPermission({ roles }, PERMISSIONS.SECTORS_UPDATE);
  assertCurrentVersion(current, etag);

  if (current.status === SECTOR_STATUS.INACTIVE) {
    throw new ApiRequestError("Este setor já está inativo.", {
      status: 409,
      code: "SECTOR_ALREADY_INACTIVE",
    });
  }

  if (!isMockUsersServiceAvailable()) {
    throw new ApiRequestError("Serviço temporariamente indisponível.", {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
  }

  const propertyTypes = propertyTypesOfSector(current.id);

  if (propertyTypes.length > 0) {
    throw new ApiRequestError("O setor possui vínculos ativos.", {
      status: 409,
      code: "SECTOR_HAS_LINKED_USERS",
      details: {
        propertyTypes,
        effects: { pendingInvitationsCount: countSectorPendingInvitations(current.id) },
      },
    });
  }

  replaceJobTitleIdsOfSector(current.id, []);
  cancelSectorPendingInvitations(current.id);
  const sector = saveSectorRecord(current, { status: SECTOR_STATUS.INACTIVE });

  return { sector: present(sector), etag: sectorEtagOf(sector.id) };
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

/**
 * `replaceSectorJobTitles`: substitui a lista completa, de uma vez, ou não
 * aplica nada (RN-ORG-98). Setor inativo é 409 `SECTOR_ALREADY_INACTIVE`;
 * retirar cargo com ocupantes, num setor com colaboradores, é 409
 * `JOB_TITLE_HAS_LINKED_USERS` com `details.jobTitles` e o total dos convites
 * que seriam cancelados em `details.effects`; convites pendentes não impedem a
 * retirada (TASK-DOC-066); retirar `MOCK_SECTOR_JOB_TITLES_UNAVAILABLE` é 503;
 * sem `etag` é 428 e com `etag` desatualizado é 412.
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

  if (sector.status === SECTOR_STATUS.INACTIVE) {
    throw new ApiRequestError("Este setor está inativo e não recebe cargos.", {
      status: 409,
      code: "SECTOR_ALREADY_INACTIVE",
    });
  }

  const currentIds = jobTitleIdsOfSector(sector.id);
  const ids = readJobTitleIds(jobTitleIds, currentIds);

  const removedIds = currentIds.filter((jobTitleId) => !ids.includes(jobTitleId));

  if (
    sector.id === MOCK_SECTOR_JOB_TITLES_UNAVAILABLE.sectorId &&
    removedIds.includes(MOCK_SECTOR_JOB_TITLES_UNAVAILABLE.jobTitleId)
  ) {
    throw usersServiceUnavailable();
  }

  // Ocupantes e convites só existem em setor com colaboradores.
  const removed =
    sector.collaboratorsCount > 0
      ? removedIds.map((jobTitleId) => ({
          jobTitle: findJobTitleRecord(jobTitleId),
          linkedUsersCount: MOCK_JOB_TITLE_LINKED_USERS[jobTitleId]?.linkedUsersCount ?? 0,
          pendingInvitationsCount:
            MOCK_JOB_TITLE_LINKED_USERS[jobTitleId]?.pendingInvitationsCount ?? 0,
        }))
      : [];
  const blocked = removed
    .filter(({ linkedUsersCount }) => linkedUsersCount > 0)
    .map(({ jobTitle, linkedUsersCount, pendingInvitationsCount }) => ({
      id: jobTitle.id,
      name: jobTitle.name,
      linkedUsersCount,
      effects: { pendingInvitationsCount },
    }));

  if (blocked.length > 0) {
    throw new ApiRequestError("O cargo possui ocupantes no setor.", {
      status: 409,
      code: "JOB_TITLE_HAS_LINKED_USERS",
      details: {
        jobTitles: blocked,
        // O total da operação, inclusive dos cargos retirados sem ocupantes.
        effects: {
          pendingInvitationsCount: removed.reduce(
            (total, item) => total + item.pendingInvitationsCount,
            0,
          ),
        },
      },
    });
  }

  replaceJobTitleIdsOfSector(sector.id, ids);

  return {
    sectorId: sector.id,
    jobTitles: jobTitlesOfSector(sector.id),
    etag: sectorJobTitlesEtagOf(sector.id),
  };
}
