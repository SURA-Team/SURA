import { mockLatency } from "../mocks/mock-latency";
import {
  MOCK_SECTORS,
  SECTOR_PRESENCE,
  SECTOR_STATUS,
  SECTORS_PAGE_SIZE,
} from "../mocks/fixtures/sectors-fixtures";

function allSectors() {
  return MOCK_SECTORS;
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

function filterSectors({ search = "", filters = {} } = {}) {
  const normalizedSearch = normalizeSearchValue(search);

  return allSectors().filter((sector) => {
    const matchesSearch =
      !normalizedSearch ||
      normalizeSearchValue(sector.name).includes(normalizedSearch);
    const matchesPresence =
      !filters.presence || sector.presence === filters.presence;
    const matchesType = !filters.type || sector.type === filters.type;

    return matchesSearch && matchesPresence && matchesType;
  });
}

// Mesmo formato paginado de `listProperties`.
export async function listSectors({
  page = 1,
  pageSize = SECTORS_PAGE_SIZE,
  search = "",
  filters = {},
} = {}) {
  await mockLatency();

  const filteredSectors = filterSectors({ search, filters });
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

/** Ordena do maior para o menor; o empate mantem a ordem da base. */
function rankBy(sectors, field) {
  return sectors
    .map((sector, index) => ({ sector, index }))
    .sort((a, b) => b.sector[field] - a.sector[field] || a.index - b.index)
    .map(({ sector }) => sector);
}

function maxOf(sectors, field) {
  return sectors.reduce((max, sector) => Math.max(max, sector[field]), 0);
}

/** Um de cada lista por vez, ate o limite. */
function interleave(first, second, limit) {
  const result = [];

  for (let i = 0; result.length < limit && (i < first.length || i < second.length); i += 1) {
    if (i < first.length) result.push(first[i]);
    if (i < second.length && result.length < limit) result.push(second[i]);
  }

  return result;
}

/**
 * Ranking dos setores ativos para o grafico de presenca. Cada item traz o `max`
 * da propria escala.
 *
 * Por propriedades, hoteis e sedes se alternam, cada grupo na sua escala:
 * 70 hoteis e 2 sedes nao cabem na mesma barra.
 */
export async function getSectorPresenceRanking({
  metric = SECTOR_PRESENCE_METRICS.PROPERTIES,
  limit = 6,
} = {}) {
  await mockLatency();

  const safeMetric = COUNT_FIELD_BY_METRIC[metric]
    ? metric
    : SECTOR_PRESENCE_METRICS.PROPERTIES;
  const field = COUNT_FIELD_BY_METRIC[safeMetric];
  const safeLimit = Math.max(0, Math.trunc(limit));
  const active = allSectors().filter(
    (sector) => sector.status === SECTOR_STATUS.ACTIVE,
  );

  const toItem = (max) => (sector) => ({
    id: sector.id,
    name: sector.name,
    presence: sector.presence,
    value: sector[field],
    max,
  });

  let items;

  if (safeMetric === SECTOR_PRESENCE_METRICS.PROPERTIES) {
    const headquarters = active.filter(
      (sector) => sector.presence === SECTOR_PRESENCE.HEADQUARTERS,
    );
    const hotels = active.filter(
      (sector) => sector.presence !== SECTOR_PRESENCE.HEADQUARTERS,
    );

    items = interleave(
      rankBy(hotels, field).map(toItem(maxOf(hotels, field))),
      rankBy(headquarters, field).map(toItem(maxOf(headquarters, field))),
      safeLimit,
    );
  } else {
    items = rankBy(active, field)
      .slice(0, safeLimit)
      .map(toItem(maxOf(active, field)));
  }

  return {
    metric: safeMetric,
    items,
    max: items.reduce((max, item) => Math.max(max, item.value), 0),
  };
}

function csvCell(value) {
  const text = String(value ?? "");

  return /[;"\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/**
 * CSV dos setores filtrados, sem paginacao. Separado por ponto e virgula, como
 * o Excel em portugues espera. Salvar o arquivo depende do backend real.
 */
export async function exportSectorsReport({ search = "", filters = {} } = {}) {
  await mockLatency();

  const sectors = filterSectors({ search, filters });
  const header = ["Setor", "Tipo", "Presente em", "Propriedades", "Colaboradores", "Status"];
  const rows = sectors.map((sector) =>
    [
      sector.name,
      sector.type,
      sector.presence ?? "",
      sector.propertiesCount,
      sector.collaboratorsCount,
      sector.status,
    ]
      .map(csvCell)
      .join(";"),
  );
  const date = new Date().toISOString().slice(0, 10);

  return {
    fileName: `relatorio-setores-${date}.csv`,
    mimeType: "text/csv",
    totalItems: sectors.length,
    content: [header.join(";"), ...rows].join("\n"),
  };
}
