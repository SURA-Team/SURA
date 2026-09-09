import { mockLatency } from "../mocks/mock-latency";
import {
  MOCK_PROPERTIES,
  PROPERTIES_PAGE_SIZE,
} from "../mocks/fixtures/properties-fixtures";

function normalizeSearchValue(value = "") {
  return value
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

// Simula o payload paginado que sera retornado pelo backend.
export async function listProperties({
  page = 1,
  pageSize = PROPERTIES_PAGE_SIZE,
  search = "",
  filters = {},
} = {}) {
  await mockLatency();

  const normalizedSearch = normalizeSearchValue(search);
  const filteredProperties = MOCK_PROPERTIES.filter((property) => {
    const matchesSearch =
      !normalizedSearch ||
      normalizeSearchValue(property.name).includes(normalizedSearch) ||
      normalizeSearchValue(property.document).includes(normalizedSearch);
    const matchesType = !filters.type || property.type === filters.type;
    const matchesRegion = !filters.region || property.region === filters.region;

    return matchesSearch && matchesType && matchesRegion;
  });
  const totalItems = filteredProperties.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: filteredProperties.slice(start, start + pageSize),
    pagination: {
      page: safePage,
      pageSize,
      totalItems,
      totalPages,
    },
  };
}
