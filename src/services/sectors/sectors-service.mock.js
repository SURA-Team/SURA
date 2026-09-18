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

/**
 * Ranking dos setores ativos para o grafico de presenca, do maior para o menor.
 *
 * Por propriedades, metade vem dos setores de hotel e metade dos de sede: so
 * pelo valor, 70 hoteis sempre ganhariam de 2 sedes e as sedes nunca apareceriam.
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

  let selected;

  if (safeMetric === SECTOR_PRESENCE_METRICS.PROPERTIES) {
    const headquarters = rankBy(
      active.filter((sector) => sector.presence === SECTOR_PRESENCE.HEADQUARTERS),
      field,
    );
    const hotels = rankBy(
      active.filter((sector) => sector.presence !== SECTOR_PRESENCE.HEADQUARTERS),
      field,
    );
    // Se um grupo tiver menos que a metade, o outro completa.
    const hotelCount = Math.min(
      hotels.length,
      Math.max(Math.ceil(safeLimit / 2), safeLimit - headquarters.length),
    );

    selected = rankBy(
      [
        ...hotels.slice(0, hotelCount),
        ...headquarters.slice(0, safeLimit - hotelCount),
      ],
      field,
    );
  } else {
    selected = rankBy(active, field).slice(0, safeLimit);
  }

  const items = selected.map((sector) => ({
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
