const {
  EMPTY_PROPERTY_FILTERS,
  PROPERTY_STATUS_CHIP_OPTIONS,
  REGION_OPTIONS_STATE,
  buildFilterChips,
  buildPropertySelectFilterFields,
  buildRegionField,
  countActiveFilters,
  findPageOutOfRange,
  formatClearFiltersLabel,
  formatPreviewLabel,
  hasActiveFilters,
  statusChipKey,
  statusFromChipKey,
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

  it("rotula o filtro de situação", () => {
    expect(buildFilterChips({ ...EMPTY_PROPERTY_FILTERS, status: "inactive" })).toEqual([
      { key: "status", label: "Situação: Inativas" },
    ]);
  });

  it("sabe quando há filtro aplicado", () => {
    expect(hasActiveFilters(EMPTY_PROPERTY_FILTERS)).toBe(false);
    expect(hasActiveFilters({ ...EMPTY_PROPERTY_FILTERS, type: "hotel" })).toBe(true);
  });
});

describe("painel de filtros de propriedades (PROP 01.1, TASK-ORG-029)", () => {
  it("situação em chips, só Ativas e Inativas; tipo e região em seletores", () => {
    expect(PROPERTY_STATUS_CHIP_OPTIONS.map((option) => option.label)).toEqual([
      "Ativas",
      "Inativas",
    ]);
    expect(
      buildPropertySelectFilterFields(buildRegionField({})).map((field) => field.key),
    ).toEqual(["type", "region"]);
  });

  it("\"Ativas\" não envia `status`; \"Inativas\" envia `inactive`", () => {
    expect(statusFromChipKey("active")).toBe("");
    expect(statusFromChipKey("inactive")).toBe("inactive");
    expect(statusChipKey("")).toBe("active");
    expect(statusChipKey("inactive")).toBe("inactive");
  });

  it("\"Limpar (n)\" conta só o que difere do padrão", () => {
    expect(countActiveFilters(EMPTY_PROPERTY_FILTERS)).toBe(0);
    expect(formatClearFiltersLabel(EMPTY_PROPERTY_FILTERS)).toBe("Limpar");
    expect(formatClearFiltersLabel({ ...EMPTY_PROPERTY_FILTERS, type: "hotel" })).toBe("Limpar (1)");
    expect(
      formatClearFiltersLabel({ type: "hotel", region: "south", status: "inactive" }),
    ).toBe("Limpar (3)");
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

// TASK-ORG-027: o contrato aceita uma situação por vez. A lista de setores tem
// "Todas" (`status=all`, SPEC-006, D7); propriedades e Vínculos → Setores, não.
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

  it.each([
    ["propriedades", PROPERTY_FILTER_FIELDS],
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
