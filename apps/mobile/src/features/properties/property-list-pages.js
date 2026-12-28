// Carregamento acumulado da lista de propriedades (TASK-ORG-029; PROP 01):
// "Mostrando X de Y propriedades" e "Mostrar mais", no lugar da paginação
// numerada. Cada carga pede a página seguinte do contrato, com 10 itens.

export const PROPERTY_LIST_PAGE_SIZE = 10;

/**
 * Junta as páginas carregadas, sem repetir propriedades. Uma página pedida além
 * da última volta como a última (FEAT-ORG-007), e os itens dela já estão na
 * lista.
 */
export function mergePropertyPages(currentItems, nextItems) {
  const loadedIds = new Set(currentItems.map((item) => item.id));

  return [
    ...currentItems,
    ...nextItems.filter((item) => !loadedIds.has(item.id)),
  ];
}

/** "Mostrando X de Y propriedades", ou "propriedade" quando o total é 1. */
export function formatLoadedSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} ${totalItems === 1 ? "propriedade" : "propriedades"}`;
}

/**
 * "Mostrar mais N": as que a próxima página traz, até 10 (PROP 01). Conta pelas
 * páginas, e não pelos itens na tela, que podem ter perdido repetidos.
 */
export function formatLoadMoreLabel(loadedPages, totalItems) {
  const remaining = totalItems - loadedPages * PROPERTY_LIST_PAGE_SIZE;
  return `Mostrar mais ${Math.min(PROPERTY_LIST_PAGE_SIZE, Math.max(1, remaining))}`;
}

/**
 * Há página seguinte enquanto a última carregada não é a última do contrato.
 * Comparar a contagem de itens travaria o botão quando um cadastro entre duas
 * cargas desloca a ordem e um item volta repetido.
 */
export function hasMoreProperties(loadedPages, totalPages) {
  return loadedPages < totalPages;
}

// Ordenação pelo nome (`sortBy=name`): "Ordenar: A–Z" alterna com "Z–A".
export const PROPERTY_SORT_ORDERS = Object.freeze({ ASC: "asc", DESC: "desc" });

export function formatSortLabel(sortOrder) {
  return sortOrder === PROPERTY_SORT_ORDERS.DESC ? "Ordenar: Z–A" : "Ordenar: A–Z";
}

export function toggleSortOrder(sortOrder) {
  return sortOrder === PROPERTY_SORT_ORDERS.DESC
    ? PROPERTY_SORT_ORDERS.ASC
    : PROPERTY_SORT_ORDERS.DESC;
}

/**
 * Total acima da lista: "70 propriedades" (PROP 01) ou, com busca ou filtros,
 * "3 propriedades encontradas" (PROP 01.8).
 */
export function formatListTotal(totalItems, isFiltering) {
  if (totalItems === 1) return isFiltering ? "1 propriedade encontrada" : "1 propriedade";
  return isFiltering
    ? `${totalItems} propriedades encontradas`
    : `${totalItems} propriedades`;
}
