// Textos da carga acumulada da lista de cargos (SPEC-007, cenário 2 da história
// 1; contracts/regras-do-aplicativo.md, seção 1).
import {
  JOB_TITLE_DEFAULT_SORT,
  JOB_TITLE_LIST_PAGE_SIZE,
  describeJobTitleSort,
  formatJobTitleTotal,
  formatLoadMoreLabel,
  getJobTitleSortCriterionLabel,
  toggleJobTitleSortCriterion,
  toggleJobTitleSortOrder,
  formatLoadedSummary,
  hasMoreJobTitles,
  mergeJobTitlePages,
} from "../job-title-list-pages";

describe("lista de cargos: carga de 10 em 10", () => {
  it("carrega 10 por vez", () => {
    expect(JOB_TITLE_LIST_PAGE_SIZE).toBe(10);
  });

  it("\"Mostrar mais 10\", depois \"Mostrar mais 3\" e some na última página (total 23)", () => {
    expect(formatLoadMoreLabel(1, 23)).toBe("Mostrar mais 10");
    expect(formatLoadMoreLabel(2, 23)).toBe("Mostrar mais 3");
    expect(hasMoreJobTitles(2, 3)).toBe(true);
    expect(hasMoreJobTitles(3, 3)).toBe(false);
  });

  it("\"Mostrando X de Y cargos\" acumulado, e no singular com total 1", () => {
    expect(formatLoadedSummary(10, 23)).toBe("Mostrando 10 de 23 cargos");
    expect(formatLoadedSummary(20, 23)).toBe("Mostrando 20 de 23 cargos");
    expect(formatLoadedSummary(1, 1)).toBe("Mostrando 1 de 1 cargo");
  });

  it("junta as páginas sem repetir um cargo já carregado", () => {
    const merged = mergeJobTitlePages([{ id: "a" }, { id: "b" }], [{ id: "b" }, { id: "c" }]);

    expect(merged.map((item) => item.id)).toEqual(["a", "b", "c"]);
  });
});

describe("lista de cargos: total e ordenação (CARG 01; seção 4.4)", () => {
  it("\"N cargos\", e no singular com 1", () => {
    expect(formatJobTitleTotal(26)).toBe("26 cargos");
    expect(formatJobTitleTotal(1)).toBe("1 cargo");
  });

  it("abre em Nome, de A a Z", () => {
    expect(JOB_TITLE_DEFAULT_SORT).toEqual({ sortBy: "name", sortOrder: "asc" });
    expect(getJobTitleSortCriterionLabel(JOB_TITLE_DEFAULT_SORT)).toBe("Nome");
    expect(describeJobTitleSort(JOB_TITLE_DEFAULT_SORT)).toBe("Ordenado por nome, de A a Z");
  });

  it("troca o critério sem mudar a seta, e a seta sem mudar o critério", () => {
    const byDate = toggleJobTitleSortCriterion(JOB_TITLE_DEFAULT_SORT);
    expect(byDate).toEqual({ sortBy: "createdAt", sortOrder: "asc" });
    expect(getJobTitleSortCriterionLabel(byDate)).toBe("Data");

    const newestFirst = toggleJobTitleSortOrder(byDate);
    expect(newestFirst).toEqual({ sortBy: "createdAt", sortOrder: "desc" });
    expect(describeJobTitleSort(newestFirst)).toBe("Ordenado por data, mais recentes primeiro");
  });
});
