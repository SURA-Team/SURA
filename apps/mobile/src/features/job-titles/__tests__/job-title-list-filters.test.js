// Filtro da lista de cargos (SPEC-007, cenário 3 da história 1; FR-006;
// contracts/regras-do-aplicativo.md, seção 1).
import {
  JOB_TITLE_LIST_DEFAULT_FILTERS,
  JOB_TITLE_LIST_FILTER_FIELDS,
  buildJobTitleFilterChips,
  formatJobTitlePreviewLabel,
  hasActiveJobTitleListFilters,
} from "../job-title-list-filters";

describe("filtro da lista de cargos", () => {
  it("tem só \"Situação\", com Todas (padrão), Ativas e Inativas", () => {
    expect(JOB_TITLE_LIST_FILTER_FIELDS.map((field) => field.label)).toEqual(["Situação"]);
    expect(JOB_TITLE_LIST_FILTER_FIELDS[0].options).toEqual([
      { label: "Todas", value: "all" },
      { label: "Ativas", value: "active" },
      { label: "Inativas", value: "inactive" },
    ]);
    expect(JOB_TITLE_LIST_DEFAULT_FILTERS).toEqual({ status: "all" });
  });

  it("chip só com Ativas ou Inativas; \"Todas\" não é filtro ativo", () => {
    expect(buildJobTitleFilterChips({ status: "all" })).toEqual([]);
    expect(buildJobTitleFilterChips({ status: "active" })).toEqual([
      { key: "status", label: "Situação: Ativas" },
    ]);
    expect(buildJobTitleFilterChips({ status: "inactive" })).toEqual([
      { key: "status", label: "Situação: Inativas" },
    ]);
    expect(hasActiveJobTitleListFilters(JOB_TITLE_LIST_DEFAULT_FILTERS)).toBe(false);
    expect(hasActiveJobTitleListFilters({ status: "inactive" })).toBe(true);
  });

  it("\"Ver N cargos\", \"Ver 1 cargo\", \"Ver 0 cargos\" e \"Ver cargos\" na falha", () => {
    expect(formatJobTitlePreviewLabel(12)).toBe("Ver 12 cargos");
    expect(formatJobTitlePreviewLabel(1)).toBe("Ver 1 cargo");
    expect(formatJobTitlePreviewLabel(0)).toBe("Ver 0 cargos");
    expect(formatJobTitlePreviewLabel(null)).toBe("Ver cargos");
  });
});
