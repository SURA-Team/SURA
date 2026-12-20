// Carregamento acumulado da lista de propriedades (TASK-ORG-029; PROP 01).
const {
  PROPERTY_LIST_PAGE_SIZE,
  PROPERTY_SORT_ORDERS,
  formatListTotal,
  formatLoadMoreLabel,
  formatSortLabel,
  toggleSortOrder,
  formatLoadedSummary,
  hasMoreProperties,
  mergePropertyPages,
} = require("../property-list-pages");

describe("carregamento acumulado da lista de propriedades", () => {
  it("carrega 10 propriedades por vez", () => {
    expect(PROPERTY_LIST_PAGE_SIZE).toBe(10);
  });

  it("junta a página seguinte às já carregadas, na ordem", () => {
    expect(
      mergePropertyPages([{ id: "a" }, { id: "b" }], [{ id: "c" }]).map((item) => item.id),
    ).toEqual(["a", "b", "c"]);
  });

  it("não repete a última página quando o servidor a devolve de novo", () => {
    expect(
      mergePropertyPages([{ id: "a" }, { id: "b" }], [{ id: "b" }]).map((item) => item.id),
    ).toEqual(["a", "b"]);
  });

  it("monta \"Mostrando X de Y propriedades\"", () => {
    expect(formatLoadedSummary(10, 70)).toBe("Mostrando 10 de 70 propriedades");
    expect(formatLoadedSummary(1, 1)).toBe("Mostrando 1 de 1 propriedade");
  });

  it("\"Mostrar mais N\" diz quantas a próxima carga traz, até 10", () => {
    // Conta pelas páginas carregadas: 1 página de 10.
    expect(formatLoadMoreLabel(1, 70)).toBe("Mostrar mais 10");
    expect(formatLoadMoreLabel(1, 15)).toBe("Mostrar mais 5");
    // Com a página seguinte ainda devida, nunca "Mostrar mais 0".
    expect(formatLoadMoreLabel(2, 20)).toBe("Mostrar mais 1");
  });

  it("oferece \"Mostrar mais\" só enquanto faltam propriedades", () => {
    expect(hasMoreProperties(1, 7)).toBe(true);
    expect(hasMoreProperties(7, 7)).toBe(false);
  });

  it("\"70 propriedades\" sem busca nem filtros e \"3 propriedades encontradas\" com eles", () => {
    expect(formatListTotal(70, false)).toBe("70 propriedades");
    expect(formatListTotal(3, true)).toBe("3 propriedades encontradas");
    expect(formatListTotal(1, false)).toBe("1 propriedade");
    expect(formatListTotal(1, true)).toBe("1 propriedade encontrada");
  });

  it("\"Ordenar: A–Z\" alterna com \"Ordenar: Z–A\"", () => {
    expect(formatSortLabel(PROPERTY_SORT_ORDERS.ASC)).toBe("Ordenar: A–Z");
    expect(toggleSortOrder(PROPERTY_SORT_ORDERS.ASC)).toBe(PROPERTY_SORT_ORDERS.DESC);
    expect(formatSortLabel(PROPERTY_SORT_ORDERS.DESC)).toBe("Ordenar: Z–A");
    expect(toggleSortOrder(PROPERTY_SORT_ORDERS.DESC)).toBe(PROPERTY_SORT_ORDERS.ASC);
  });
});
