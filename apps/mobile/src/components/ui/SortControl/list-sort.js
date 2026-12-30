// Ordem das listas (seção 4.4 da especificação de UX/UI de Estrutura
// Organizacional; AJUSTE-034), igual em todas: critério "Nome" ou "Data" e a
// direção. `sortBy` e `sortOrder` vão como estão para o serviço.

export const SORT_ORDERS = Object.freeze({ ASC: "asc", DESC: "desc" });

const NAME_FIELD = "name";
// Arquivos chama a data de `uploadedAt`.
export const DEFAULT_DATE_FIELD = "createdAt";

/** Ordem em que as listas abrem, menos a de Arquivos: por nome, de A a Z. */
export const DEFAULT_LIST_SORT = Object.freeze({
  sortBy: NAME_FIELD,
  sortOrder: SORT_ORDERS.ASC,
});

const isByName = (sort) => sort.sortBy === NAME_FIELD;

/** "Nome" ou "Data". */
export function formatSortCriterion(sort) {
  return isByName(sort) ? "Nome" : "Data";
}

/** Critério e direção por extenso, para leitores de tela: "Nome, de A a Z". */
export function describeSort(sort) {
  const isAscending = sort.sortOrder === SORT_ORDERS.ASC;
  if (isByName(sort)) return isAscending ? "Nome, de A a Z" : "Nome, de Z a A";
  return isAscending ? "Data, mais antigos primeiro" : "Data, mais recentes primeiro";
}

/** Troca o critério: "Nome" começa de A a Z e "Data", dos mais recentes. */
export function toggleSortCriterion(sort, dateField = DEFAULT_DATE_FIELD) {
  return isByName(sort) ? { sortBy: dateField, sortOrder: SORT_ORDERS.DESC } : DEFAULT_LIST_SORT;
}

/** Inverte a direção, mantendo o critério. */
export function toggleSortOrder(sort) {
  return {
    ...sort,
    sortOrder: sort.sortOrder === SORT_ORDERS.ASC ? SORT_ORDERS.DESC : SORT_ORDERS.ASC,
  };
}
