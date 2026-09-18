import { mockLatency } from "../mocks/mock-latency";
import {
  MOCK_SECTORS,
  SECTOR_STATUS,
  SECTORS_PAGE_SIZE,
} from "../mocks/fixtures/sectors-fixtures";

/** Base completa da execucao atual. */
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

// Simula o payload paginado que sera retornado pelo backend, no mesmo formato
// de `listProperties`.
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

/**
 * Ranking de alcance dos setores ativos, para o grafico de presenca.
 *
 * `metric` escolhe o que e contado: em quantas propriedades o setor existe ou
 * quantos colaboradores ele tem. O empate mantem a ordem da base, para o
 * grafico nao trocar de posicao entre duas chamadas.
 *
 * Um setor inativo nao entra: nao tem presenca a comparar.
 */
export async function getSectorPresenceRanking({
  metric = SECTOR_PRESENCE_METRICS.PROPERTIES,
  limit = 6,
} = {}) {
  await mockLatency();

  const field =
    COUNT_FIELD_BY_METRIC[metric] ??
    COUNT_FIELD_BY_METRIC[SECTOR_PRESENCE_METRICS.PROPERTIES];

  const items = allSectors()
    .filter((sector) => sector.status === SECTOR_STATUS.ACTIVE)
    .map((sector, index) => ({ sector, index }))
    .sort((a, b) => b.sector[field] - a.sector[field] || a.index - b.index)
    .slice(0, Math.max(0, Math.trunc(limit)))
    .map(({ sector }) => ({
      id: sector.id,
      name: sector.name,
      presence: sector.presence,
      value: sector[field],
    }));

  return {
    metric: COUNT_FIELD_BY_METRIC[metric] ? metric : SECTOR_PRESENCE_METRICS.PROPERTIES,
    items,
    max: items.reduce((max, item) => Math.max(max, item.value), 0),
  };
}

function csvCell(value) {
  const text = String(value ?? "");

  return /[;"\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

/**
 * Relatorio dos setores que a busca e os filtros atuais selecionam, sem
 * paginacao.
 *
 * O backend real devolveria um arquivo para download. Aqui o conteudo e montado
 * em CSV (separado por ponto e virgula, como o Excel em portugues espera) e
 * devolvido junto com o nome sugerido — salvar ou compartilhar fica para quando
 * o app tiver onde fazer isso.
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
