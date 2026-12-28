// Carregamento acumulado da lista de setores (SPEC-006, D6; SET 01): os textos
// com o substantivo "setor". As funções sem substantivo vêm da lista de
// propriedades, sem movê-las (princípio IX da constituição).

export {
  PROPERTY_LIST_PAGE_SIZE as SECTOR_LIST_PAGE_SIZE,
  PROPERTY_SORT_ORDERS as SECTOR_SORT_ORDERS,
  formatLoadMoreLabel,
  formatSortLabel,
  hasMoreProperties as hasMoreSectors,
  mergePropertyPages as mergeSectorPages,
  toggleSortOrder,
} from "@/features/properties/property-list-pages";

/** "Mostrando X de Y setores", ou "setor" quando o total é 1. */
export function formatLoadedSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} ${totalItems === 1 ? "setor" : "setores"}`;
}

/**
 * Total acima da lista: "23 setores" ou, com busca ou filtros, "3 setores
 * encontrados" (seção 4.4 da especificação de UX/UI).
 */
export function formatListTotal(totalItems, isFiltering) {
  if (totalItems === 1) return isFiltering ? "1 setor encontrado" : "1 setor";
  return isFiltering ? `${totalItems} setores encontrados` : `${totalItems} setores`;
}
