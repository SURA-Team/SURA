// Carregamento acumulado da lista de cargos (SPEC-007, D5; CARG 01): os textos
// com o substantivo "cargo". As funções sem substantivo vêm da lista de
// propriedades, sem movê-las (princípio IX da constituição).

export {
  PROPERTY_LIST_PAGE_SIZE as JOB_TITLE_LIST_PAGE_SIZE,
  formatLoadMoreLabel,
  hasMoreProperties as hasMoreJobTitles,
  mergePropertyPages as mergeJobTitlePages,
} from "@/features/properties/property-list-pages";

/** "Mostrando X de Y cargos", ou "cargo" quando o total é 1. */
export function formatLoadedSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} ${totalItems === 1 ? "cargo" : "cargos"}`;
}

/** "N cargos" acima da lista, também com filtros (CARG 01 e 01.8). */
export function formatJobTitleTotal(totalItems) {
  return `${totalItems} ${totalItems === 1 ? "cargo" : "cargos"}`;
}
