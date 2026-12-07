// Carregamento acumulado da lista de setores (SPEC-006, D6; SET 01): textos de
// "Mostrar mais", "Mostrando X de Y setores", total e ordenação. Casos da
// seção 1 de specs/006-setores/contracts/regras-do-aplicativo.md.
const {
  SECTOR_LIST_PAGE_SIZE,
  SECTOR_SORT_ORDERS,
  formatListTotal,
  formatLoadMoreLabel,
  formatLoadedSummary,
  formatSortLabel,
  hasMoreSectors,
  toggleSortOrder,
} = require("../sector-list-pages");

describe("textos da lista de setores (história 1, cenário 3)", () => {
  it("carrega 10 por vez", () => {
    expect(SECTOR_LIST_PAGE_SIZE).toBe(10);
  });

  it("\"Mostrar mais 10\", depois \"Mostrar mais 3\", e o botão some na última página", () => {
    expect(formatLoadMoreLabel(1, 23)).toBe("Mostrar mais 10");
    expect(formatLoadMoreLabel(2, 23)).toBe("Mostrar mais 3");
    expect(hasMoreSectors(2, 3)).toBe(true);
    expect(hasMoreSectors(3, 3)).toBe(false);
  });

  it("\"Mostrando X de Y setores\" acumula, com o singular no total 1", () => {
    expect(formatLoadedSummary(10, 23)).toBe("Mostrando 10 de 23 setores");
    expect(formatLoadedSummary(20, 23)).toBe("Mostrando 20 de 23 setores");
    expect(formatLoadedSummary(1, 1)).toBe("Mostrando 1 de 1 setor");
  });

  it("total acima da lista: \"N setores\" e, com busca ou filtro, \"N setores encontrados\"", () => {
    expect(formatListTotal(23, false)).toBe("23 setores");
    expect(formatListTotal(3, true)).toBe("3 setores encontrados");
    expect(formatListTotal(1, false)).toBe("1 setor");
    expect(formatListTotal(1, true)).toBe("1 setor encontrado");
  });

  it("\"Ordenar: A–Z\" alterna com \"Z–A\"", () => {
    expect(formatSortLabel(SECTOR_SORT_ORDERS.ASC)).toBe("Ordenar: A–Z");
    expect(formatSortLabel(SECTOR_SORT_ORDERS.DESC)).toBe("Ordenar: Z–A");
    expect(toggleSortOrder(SECTOR_SORT_ORDERS.ASC)).toBe(SECTOR_SORT_ORDERS.DESC);
  });
});
