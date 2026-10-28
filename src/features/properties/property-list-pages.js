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

/** "Mostrando X de Y propriedades". */
export function formatLoadedSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} propriedades`;
}

/** "Mostrar mais N": as que a próxima carga traz, até 10 (PROP 01). */
export function formatLoadMoreLabel(loadedCount, totalItems) {
  const nextCount = Math.min(PROPERTY_LIST_PAGE_SIZE, Math.max(0, totalItems - loadedCount));
  return `Mostrar mais ${nextCount}`;
}

export function hasMoreProperties(loadedCount, totalItems) {
  return loadedCount < totalItems;
}
