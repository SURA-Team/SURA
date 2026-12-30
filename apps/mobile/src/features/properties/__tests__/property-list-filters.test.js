const {
  EMPTY_PROPERTY_FILTERS,
  PROPERTY_STATUS_CHIP_OPTIONS,
  REGION_OPTIONS_STATE,
  STATUS_ALL_HINT,
  buildFilterChips,
  clearPanelFilters,
  buildPropertySelectFilterFields,
  buildRegionField,
  countActiveFilters,
  findPageOutOfRange,
  formatClearFiltersLabel,
  formatStatusPillLabel,
  formatPreviewLabel,
  hasActiveFilters,
  statusChipKey,
  statusFromChipKey,
  toPropertyListFilters,
} = require("../property-list-filters");

describe("filtros da lista de propriedades", () => {
  it("monta os chips dos filtros aplicados como no PROP 01.8", () => {
    const regionField = buildRegionField({
      state: REGION_OPTIONS_STATE.READY,
      regions: [{ label: "Sul", value: "south" }],
    });

    expect(
      buildFilterChips({ type: "hotel", region: "south", status: "" }, regionField),
    ).toEqual([
      { key: "type", label: "Tipo: Hotel" },
      { key: "region", label: "Região: Sul" },
    ]);
  });

  // SPEC-019, PROP 19.01 (DEC-114 q3): a situação vai na pílula da lista.
  it("rotula a pílula de situação e não repete a situação nos chips", () => {
    expect(formatStatusPillLabel("")).toBe("Situação: Todas");
    expect(formatStatusPillLabel("active")).toBe("Situação: Ativas");
    expect(formatStatusPillLabel("inactive")).toBe("Situação: Inativas");
    expect(STATUS_ALL_HINT).toBe('"Todas" inclui ativos e inativos.');
    expect(buildFilterChips({ ...EMPTY_PROPERTY_FILTERS, status: "inactive" })).toEqual([]);
  });

  it("limpar o painel volta tipo e região ao padrão e mantém a situação", () => {
    expect(clearPanelFilters({ type: "hotel", region: "south", status: "inactive" })).toEqual({
      ...EMPTY_PROPERTY_FILTERS,
      status: "inactive",
    });
  });

  it("sabe quando há filtro aplicado", () => {
    expect(hasActiveFilters(EMPTY_PROPERTY_FILTERS)).toBe(false);
    expect(hasActiveFilters({ ...EMPTY_PROPERTY_FILTERS, type: "hotel" })).toBe(true);
  });
});

describe("painel de filtros de propriedades (PROP 05.50, TASK-ORG-029)", () => {
  it("situação em chips, Todas, Ativas e Inativas; tipo e região no painel", () => {
    expect(PROPERTY_STATUS_CHIP_OPTIONS.map((option) => option.label)).toEqual([
      "Todas",
      "Ativas",
      "Inativas",
    ]);
    expect(
      buildPropertySelectFilterFields(buildRegionField({})).map((field) => field.key),
    ).toEqual(["type", "region"]);
  });

  it("a região vira lista com as opções do servidor; sem elas, o campo com o aviso", () => {
    const displays = (state, regions = []) =>
      buildPropertySelectFilterFields(buildRegionField({ state, regions })).map(
        (field) => field.display,
      );

    expect(displays(REGION_OPTIONS_STATE.READY, [{ label: "Sul", value: "south" }])).toEqual([
      "select",
      "list",
    ]);
    expect(displays(REGION_OPTIONS_STATE.LOADING)).toEqual(["select", "select"]);
    expect(displays(REGION_OPTIONS_STATE.ERROR)).toEqual(["select", "select"]);
  });

  // SPEC-019, história 1 (H1.1 e H1.3 no aplicativo; FR-012; D3).
  it("\"Todas\" é o padrão e envia `status=all`; \"Ativas\" e \"Inativas\" enviam `active` e `inactive`", () => {
    expect(statusFromChipKey("all")).toBe("");
    expect(statusFromChipKey("active")).toBe("active");
    expect(statusFromChipKey("inactive")).toBe("inactive");
    expect(statusChipKey("")).toBe("all");
    expect(statusChipKey("active")).toBe("active");
    expect(statusChipKey("inactive")).toBe("inactive");

    expect(toPropertyListFilters(EMPTY_PROPERTY_FILTERS).status).toBe("all");
    expect(toPropertyListFilters({ ...EMPTY_PROPERTY_FILTERS, status: "active" }).status).toBe("active");
    expect(toPropertyListFilters({ ...EMPTY_PROPERTY_FILTERS, status: "inactive" }).status).toBe(
      "inactive",
    );
  });

  it("a situação, na pílula, não conta no painel; ainda conta como lista filtrada", () => {
    expect(countActiveFilters({ ...EMPTY_PROPERTY_FILTERS, status: "active" })).toBe(0);
    expect(hasActiveFilters({ ...EMPTY_PROPERTY_FILTERS, status: "active" })).toBe(true);
  });

  it("\"Limpar (n)\" conta só o que difere do padrão", () => {
    expect(countActiveFilters(EMPTY_PROPERTY_FILTERS)).toBe(0);
    expect(formatClearFiltersLabel(EMPTY_PROPERTY_FILTERS)).toBe("Limpar");
    expect(formatClearFiltersLabel({ ...EMPTY_PROPERTY_FILTERS, type: "hotel" })).toBe("Limpar (1)");
    expect(
      formatClearFiltersLabel({ type: "hotel", region: "south", status: "inactive" }),
    ).toBe("Limpar (2)");
  });

  it("\"Ver N propriedades\" com o total, ou \"Ver propriedades\" sem ele", () => {
    expect(formatPreviewLabel(58)).toBe("Ver 58 propriedades");
    expect(formatPreviewLabel(1)).toBe("Ver 1 propriedade");
    expect(formatPreviewLabel(0)).toBe("Ver 0 propriedades");
    expect(formatPreviewLabel(null)).toBe("Ver propriedades");
  });
});

describe("página fora do intervalo", () => {
  it("devolve a última página quando a aberta deixou de existir", () => {
    expect(findPageOutOfRange({ totalItems: 12, totalPages: 2 }, 3)).toBe(2);
  });

  it("volta à primeira quando não sobrou nenhum item", () => {
    expect(findPageOutOfRange({ totalItems: 0, totalPages: 0 }, 2)).toBe(1);
  });

  it("não muda a página que existe", () => {
    expect(findPageOutOfRange({ totalItems: 12, totalPages: 2 }, 2)).toBeNull();
    expect(findPageOutOfRange({ totalItems: 0, totalPages: 0 }, 1)).toBeNull();
  });
});

// Propriedades ganham "Todas" (SPEC-019, D3; ADR-048), e a lista de setores
// também (`status=all`, SPEC-006, D7). Vínculos → Setores continua só com uma
// situação por vez (TASK-ORG-027).
describe("filtro de situação das listas de Estrutura Organizacional", () => {
  const { PROPERTY_FILTER_FIELDS } = require("../property-list-filters");
  const {
    buildSectorFilterFields,
    buildSectorListFilterFields,
  } = require("@/features/sectors/sector-list-filters");

  it("a lista de setores oferece Todas, o padrão, Ativas e Inativas", () => {
    const status = buildSectorListFilterFields([]).find((field) => field.key === "status");

    expect(status.placeholder).toBe("Todas");
    expect(status.options.map((option) => option.value)).toEqual(["all", "active", "inactive"]);
  });

  it("oferece Todas, o padrão, Ativas e Inativas em propriedades", () => {
    const status = PROPERTY_FILTER_FIELDS.find((field) => field.key === "status");

    expect(status.placeholder).toBe("Todas");
    expect(status.options).toEqual([
      { label: "Todas", value: "" },
      { label: "Ativas", value: "active" },
      { label: "Inativas", value: "inactive" },
    ]);
  });

  it.each([
    ["Vínculos → Setores", buildSectorFilterFields([])],
  ])("oferece só Ativas, o padrão sem `status`, e Inativas em %s", (_name, fields) => {
    const status = fields.find((field) => field.key === "status");

    expect(status.placeholder).toBe("Ativas");
    expect(status.options).toEqual([
      { label: "Ativas", value: "" },
      { label: "Inativas", value: "inactive" },
    ]);
  });
});

// SPEC-005, história 5 (FR-025 e SC-007; D8).
describe("filtro de Região pelas opções do servidor", () => {
  const REGIONS = [
    { label: "Norte", value: "north" },
    { label: "Nordeste", value: "northeast" },
    { label: "Centro-Oeste", value: "center_west" },
    { label: "Sudeste", value: "southeast" },
    { label: "Sul", value: "south" },
  ];

  it("monta as opções a partir de `regions`, com \"Todas as regiões\" primeiro (cenário 1)", () => {
    const field = buildRegionField({ state: REGION_OPTIONS_STATE.READY, regions: REGIONS });

    expect(field).toMatchObject({ key: "region", label: "Região", placeholder: "Todas as regiões" });
    expect(field.options).toEqual([{ label: "Todas as regiões", value: "" }, ...REGIONS]);
  });

  it("\"Todas as regiões\" não envia `region`", () => {
    expect(EMPTY_PROPERTY_FILTERS.region).toBe("");
    expect(countActiveFilters({ ...EMPTY_PROPERTY_FILTERS, region: "" })).toBe(0);
  });

  it("um rótulo novo informado pelo servidor aparece sem mudar o código (cenário 3)", () => {
    const field = buildRegionField({
      state: REGION_OPTIONS_STATE.READY,
      regions: [{ label: "Região Centro-Oeste", value: "center_west" }],
    });

    expect(field.options[1]).toEqual({ label: "Região Centro-Oeste", value: "center_west" });
    expect(buildFilterChips({ region: "center_west" }, field)).toEqual([
      { key: "region", label: "Região: Região Centro-Oeste" },
    ]);
  });

  it("carregando ou com erro, o campo só oferece \"Todas as regiões\" (PROP 05.49 a 05.51)", () => {
    const loading = buildRegionField({ state: REGION_OPTIONS_STATE.LOADING });
    const failed = buildRegionField({ state: REGION_OPTIONS_STATE.ERROR });

    expect(loading.options).toEqual([{ label: "Todas as regiões", value: "" }]);
    expect(loading.placeholder).toBe("Carregando as opções…");
    expect(loading.hint).toBeUndefined();
    expect(failed.options).toEqual([{ label: "Todas as regiões", value: "" }]);
    expect(failed.placeholder).toBe("Indisponível");
    expect(failed.hint).toBe(
      "Não foi possível carregar as regiões. Os outros filtros e a lista continuam funcionando.",
    );
    expect(buildRegionField({ state: REGION_OPTIONS_STATE.READY }).hint).toBe(
      "A região vem do estado da propriedade.",
    );
  });

  it("não guarda lista própria de regiões", () => {
    expect(JSON.stringify(buildRegionField({}))).not.toContain("midwest");
    expect(JSON.stringify(buildRegionField({}))).not.toContain("north");
  });
});
