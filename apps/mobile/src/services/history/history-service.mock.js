import { ApiRequestError } from "../http/errors";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { PROPERTY_TYPE_OPTIONS } from "../mocks/fixtures/property-form-fixtures";
import { SECTOR_TYPE_OPTIONS } from "../mocks/fixtures/sectors-fixtures";
import {
  jobTitleHistoryOf,
  propertyHistoryOf,
  propertySectorHistoryOf,
  sectorHistoryOf,
} from "../mocks/history-store";
import { findJobTitleRecord } from "../mocks/job-titles-store";
import { mockLatency } from "../mocks/mock-latency";
import { sectorRefsOfType } from "../mocks/property-type-sectors-store";
import { findSectorRecord } from "../mocks/sectors-store";
import { PERMISSIONS } from "../permissions/permissions-service";
import { getProperty } from "../properties/properties-service.mock";
import {
  HISTORY_ACTIONS,
  HISTORY_ACTION_LABELS,
  HISTORY_FIELD_LABELS,
  HISTORY_PAGE_SIZE,
} from "./history-constants";

// Mock de cliente (ADR-021) das operações de histórico do contrato
// `estrutura-organizacional.openapi.yaml` (SPEC-012): mesmos formatos, filtros e
// códigos de erro da API real. A permissão é conferida antes da existência do
// registro, como no servidor (DEC-016, q1). Consultar não cria item
// (RN-ORG-153).

function notFound(message, code) {
  return new ApiRequestError(message, { status: 404, code });
}

function invalid(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

function assertCanRead(context) {
  if (findPermissionsByRoles(context?.roles).includes(PERMISSIONS.HISTORY_READ)) return;

  throw new ApiRequestError("Você não tem permissão para esta ação.", {
    status: 403,
    code: "FORBIDDEN",
    details: { requiredPermission: PERMISSIONS.HISTORY_READ },
  });
}

function instantOf(value, field) {
  if (!value) return null;

  const instant = Date.parse(value);
  if (Number.isNaN(instant)) throw invalid(field);
  return instant;
}

/** Período inclusivo nas duas pontas e ações; mais recente primeiro. */
function filterEntries(entries, { occurredFrom, occurredTo, actions = [] } = {}) {
  const from = instantOf(occurredFrom, "occurredFrom");
  const to = instantOf(occurredTo, "occurredTo");
  if (from !== null && to !== null && to < from) throw invalid("occurredTo");
  if (actions.some((action) => !Object.values(HISTORY_ACTIONS).includes(action))) {
    throw invalid("action");
  }

  return entries.filter((entry) => {
    const occurredAt = Date.parse(entry.occurredAt);

    return (
      (from === null || occurredAt >= from) &&
      (to === null || occurredAt <= to) &&
      (actions.length === 0 || actions.includes(entry.action))
    );
  });
}

function paginate(entries, { page = 1, pageSize = HISTORY_PAGE_SIZE } = {}) {
  const totalPages = Math.max(1, Math.ceil(entries.length / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: entries.slice(start, start + pageSize),
    pagination: { page: safePage, pageSize, totalItems: entries.length, totalPages },
  };
}

async function propertySectorOf(propertyId, sectorId) {
  const { property } = await getProperty(propertyId);
  // O setor fora do tipo da propriedade não existe nela (ADR-017).
  const sector = sectorRefsOfType(property.type).find((item) => item.id === sectorId);
  if (!sector) throw notFound("Setor não encontrado.", "SECTOR_NOT_FOUND");

  return { property, sector };
}

export async function listPropertyHistory(propertyId, query, context) {
  assertCanRead(context);
  const { property } = await getProperty(propertyId);

  return paginate(filterEntries(propertyHistoryOf(property), query), query);
}

export async function listSectorHistory(sectorId, query, context) {
  await mockLatency();
  assertCanRead(context);
  const sector = findSectorRecord(sectorId);
  if (!sector) throw notFound("Setor não encontrado.", "SECTOR_NOT_FOUND");

  return paginate(filterEntries(sectorHistoryOf(sector), query), query);
}

export async function listJobTitleHistory(jobTitleId, query, context) {
  await mockLatency();
  assertCanRead(context);
  const jobTitle = findJobTitleRecord(jobTitleId);
  if (!jobTitle) throw notFound("Cargo não encontrado.", "JOB_TITLE_NOT_FOUND");

  return paginate(filterEntries(jobTitleHistoryOf(jobTitle), query), query);
}

export async function listPropertySectorHistory(propertyId, sectorId, query, context) {
  assertCanRead(context);
  const { property, sector } = await propertySectorOf(propertyId, sectorId);

  return paginate(filterEntries(propertySectorHistoryOf(property, sector), query), query);
}

const CSV_HEADER = [
  "Data e hora",
  "Ação",
  "Quem alterou",
  "Campo",
  "Valor anterior",
  "Novo valor",
  "Motivo",
];
const NAME_UNAVAILABLE = "Nome indisponível no momento";
// Horário de Brasília, sem horário de verão desde 2019 (SPEC-012, pesquisa D9).
const BRASILIA_OFFSET_MS = -3 * 60 * 60 * 1000;

function csvCell(value) {
  const text = String(value ?? "");

  return /[;"\r\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function csvDate(occurredAt) {
  const [date, time] = new Date(Date.parse(occurredAt) + BRASILIA_OFFSET_MS)
    .toISOString()
    .split("T");

  return `${date.split("-").reverse().join("/")} ${time.slice(0, 5)}`;
}

function labelOf(options, value) {
  return options.find((option) => option.value === value)?.label ?? value;
}

function csvValue(field, value, references) {
  if (references) return references.map(({ name }) => name ?? NAME_UNAVAILABLE).join(", ");
  if (field === "propertyTypes") {
    return (value ?? []).map((type) => labelOf(PROPERTY_TYPE_OPTIONS, type)).join(", ");
  }
  if (field === "type") return labelOf(SECTOR_TYPE_OPTIONS, value);

  return value;
}

/** Uma linha por campo alterado; o item sem campos ocupa uma linha. */
function csvRowsOf(entry) {
  const head = [
    csvDate(entry.occurredAt),
    HISTORY_ACTION_LABELS[entry.action],
    entry.actor.name ?? NAME_UNAVAILABLE,
  ];
  if (entry.changes.length === 0) return [[...head, "", "", "", entry.reason]];

  return entry.changes.map((change) => [
    ...head,
    HISTORY_FIELD_LABELS[change.field],
    csvValue(change.field, change.previousValue, change.previousReferences),
    csvValue(change.field, change.newValue, change.newReferences),
    entry.reason,
  ]);
}

function slug(text) {
  return text
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

/**
 * `exportPropertySectorHistory`: o próprio arquivo, como na resposta `text/csv`
 * da API, no formato do ADR-018 (`;`, UTF-8 com BOM e rótulos em português), com
 * todos os itens do filtro.
 */
export async function exportPropertySectorHistory(propertyId, sectorId, filters, context) {
  assertCanRead(context);
  const { property, sector } = await propertySectorOf(propertyId, sectorId);
  const entries = filterEntries(propertySectorHistoryOf(property, sector), filters);
  const content = [CSV_HEADER, ...entries.flatMap(csvRowsOf)]
    .map((row) => row.map(csvCell).join(";"))
    .join("\r\n");

  return {
    bytes: new TextEncoder().encode(`\uFEFF${content}\r\n`),
    contentType: "text/csv; charset=utf-8",
    fileName: `historico-setor-${slug(sector.name)}-${new Date().toISOString().slice(0, 10)}.csv`,
  };
}
