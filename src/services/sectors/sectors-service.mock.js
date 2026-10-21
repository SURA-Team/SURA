import { ApiRequestError } from "../http/errors";
import { PERMISSIONS } from "../permissions/permissions-service";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { MOCK_PROPERTIES } from "../mocks/fixtures/properties-fixtures";
import {
  MOCK_SECTOR_ERROR_NAME,
  MOCK_SECTORS,
  MOCK_TYPE_SECTORS_CONFLICT,
  PRESENCE_BY_PROPERTY_TYPE,
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_STATUS,
  SECTOR_TYPE_OPTIONS,
  SECTORS_PAGE_SIZE,
} from "../mocks/fixtures/sectors-fixtures";
import {
  isPropertyType,
  propertyTypesOfSector,
  replaceSectorIdsOfType,
  sectorIdsOfType,
  sectorRefsOfType,
  sectorsEtagOfType,
} from "../mocks/property-type-sectors-store";

// Mock de cliente (ADR-021) das operações de setores e de setores do tipo de
// propriedade do contrato `estrutura-organizacional.openapi.yaml`. A presença é
// a lista derivada dos tipos de propriedade (ADR-017); o relatório é o próprio
// CSV, em bytes (ADR-018).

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

/** `Sector` com `presence` e `propertiesCount` derivados dos tipos vigentes. */
function present(sector) {
  const types = propertyTypesOfSector(sector.id);

  return {
    ...sector,
    presence: types.map((type) => PRESENCE_BY_PROPERTY_TYPE[type]),
    propertiesCount: MOCK_PROPERTIES.filter((property) => types.includes(property.type))
      .length,
  };
}

function allSectors() {
  return MOCK_SECTORS.map(present);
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
 * `status`, os inativos ficam de fora (RN-ORG-167 e RN-ORG-168); `presence`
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
      const matchesStatus = filters.status
        ? sector.status === filters.status
        : sector.status !== SECTOR_STATUS.INACTIVE;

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

  const items = rankBy(active, field).slice(0, safeLimit).map((sector) => ({
    id: sector.id,
    name: sector.name,
    presence: sector.presence,
    value: sector[field],
  }));

  return {
    metric: safeMetric,
    items,
    max: items.reduce((max, item) => Math.max(max, item.value), 0),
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

  return { type, sectors: sectorRefsOfType(type), etag: sectorsEtagOfType(type) };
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

/** Propriedades do tipo que ainda têm colaboradores no setor. */
function blockingPropertiesOf(type, sector) {
  if (sector.collaboratorsCount <= 0) return [];

  const sectorsCount = Math.max(1, sectorIdsOfType(type).length);

  return MOCK_PROPERTIES.filter(
    (property) => property.type === type && property.collaboratorsCount > 0,
  ).map((property) => ({
    id: property.id,
    name: property.name,
    linkedUsersCount: Math.max(1, Math.round(property.collaboratorsCount / sectorsCount)),
    pendingInvitationsCount: 0,
  }));
}

/**
 * `replacePropertyTypeSectors`: substitui a lista completa, de uma vez, ou não
 * aplica nada (ADR-017). Repetidos contam uma vez; id inexistente é 400; retirar
 * setor com colaboradores em alguma propriedade do tipo é 409
 * `SECTOR_HAS_LINKED_USERS`, com `details.sectors`; sem `etag` é 428 e com
 * `etag` desatualizado é 412.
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
  if (ids.some((id) => !MOCK_SECTORS.some((sector) => sector.id === id))) {
    throw validationError("sectorIds");
  }

  const blocked = sectorIdsOfType(type)
    .filter((id) => !ids.includes(id))
    .map((id) => MOCK_SECTORS.find((sector) => sector.id === id))
    .map((sector) => ({
      id: sector.id,
      name: sector.name,
      properties: blockingPropertiesOf(type, sector),
    }))
    .filter((sector) => sector.properties.length > 0);

  if (blocked.length > 0) {
    throw new ApiRequestError(
      "O setor possui colaboradores vinculados em propriedades do tipo.",
      { status: 409, code: "SECTOR_HAS_LINKED_USERS", details: { sectors: blocked } },
    );
  }

  replaceSectorIdsOfType(type, ids);

  return { type, sectors: sectorRefsOfType(type), etag: sectorsEtagOfType(type) };
}
