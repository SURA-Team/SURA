const {
  getVisiblePages,
  getVisibleRange,
} = require("../Pagination");

describe("getVisiblePages", () => {
  it("mostra todas as páginas quando cabem na régua", () => {
    expect(getVisiblePages(1, 1)).toEqual([1]);
    expect(getVisiblePages(2, 4)).toEqual([1, 2, 3, 4]);
  });

  it("mantém a janela em quatro páginas quando há mais que isso", () => {
    expect(getVisiblePages(1, 10)).toEqual([1, 2, 3, 4]);
    expect(getVisiblePages(5, 10)).toEqual([4, 5, 6, 7]);
  });

  it("não ultrapassa a última página no fim da lista", () => {
    expect(getVisiblePages(10, 10)).toEqual([7, 8, 9, 10]);
  });
});

describe("getVisibleRange", () => {
  it("calcula o intervalo da página atual", () => {
    expect(getVisibleRange({ page: 1, pageSize: 6, totalItems: 70 })).toEqual([
      1, 6,
    ]);
    expect(getVisibleRange({ page: 3, pageSize: 6, totalItems: 70 })).toEqual([
      13, 18,
    ]);
  });

  it("para no total quando a última página está incompleta", () => {
    expect(getVisibleRange({ page: 12, pageSize: 6, totalItems: 70 })).toEqual([
      67, 70,
    ]);
  });

  it("começa em zero quando não há itens", () => {
    expect(getVisibleRange({ page: 1, pageSize: 6, totalItems: 0 })).toEqual([
      0, 0,
    ]);
  });
});
