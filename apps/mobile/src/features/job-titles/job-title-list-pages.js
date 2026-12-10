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

// Controle "Ordenar" (seção 4.4 da especificação de UX/UI, decisão da
// TASK-DOC-056): critérios "Nome" e "Data", e a seta para cima é crescente.
// A lista abre em "Nome" de A a Z, e a ordem escolhida não é guardada.
export const JOB_TITLE_SORT_CRITERIA = Object.freeze({
  NAME: { sortBy: "name", label: "Nome" },
  DATE: { sortBy: "createdAt", label: "Data" },
});

export const JOB_TITLE_DEFAULT_SORT = Object.freeze({ sortBy: "name", sortOrder: "asc" });

/** Troca o critério entre "Nome" e "Data", mantendo a direção da seta. */
export function toggleJobTitleSortCriterion(sort) {
  return { ...sort, sortBy: sort.sortBy === "name" ? "createdAt" : "name" };
}

/** Inverte a seta: crescente vira decrescente, e vice-versa. */
export function toggleJobTitleSortOrder(sort) {
  return { ...sort, sortOrder: sort.sortOrder === "asc" ? "desc" : "asc" };
}

export function getJobTitleSortCriterionLabel(sort) {
  return sort.sortBy === "createdAt"
    ? JOB_TITLE_SORT_CRITERIA.DATE.label
    : JOB_TITLE_SORT_CRITERIA.NAME.label;
}

/** Texto lido por tecnologias assistivas, como "Ordenado por nome, de A a Z". */
export function describeJobTitleSort(sort) {
  if (sort.sortBy === "createdAt") {
    return sort.sortOrder === "asc"
      ? "Ordenado por data, mais antigos primeiro"
      : "Ordenado por data, mais recentes primeiro";
  }
  return sort.sortOrder === "asc" ? "Ordenado por nome, de A a Z" : "Ordenado por nome, de Z a A";
}
