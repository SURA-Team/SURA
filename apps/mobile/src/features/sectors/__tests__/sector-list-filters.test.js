// Filtros da lista de setores e de Vínculos → Setores (SPEC-006, D7; SET 01.1,
// 01.7 e 01.9). Casos da seção 1 de specs/006-setores/contracts/regras-do-aplicativo.md.
const {
  EMPTY_SECTOR_FILTERS,
  SECTOR_LIST_DEFAULT_FILTERS,
  buildSectorFilterChips,
  buildSectorFilterFields,
  buildSectorListFilterFields,
  formatSectorPreviewLabel,
  hasActiveSectorListFilters,
} = require("../sector-list-filters");

// Tipos de `getSectorFormOptions`, diferentes das fixtures, para provar que vêm
// do servidor.
const SERVER_TYPES = [
  { label: "Operacional", value: "operational" },
  { label: "Comercial (novo)", value: "commercial" },
];

function field(fields, key) {
  return fields.find((item) => item.key === key);
}

describe("filtros da lista de setores (história 1, cenários 4 e 5)", () => {
  const fields = buildSectorListFilterFields(SERVER_TYPES);

  it("\"Tipo de propriedade\" com Todos os tipos, Hotel (`hotels`) e Sede (`headquarters`)", () => {
    expect(field(fields, "presence")).toMatchObject({
      label: "Tipo de propriedade",
      options: [
        { label: "Todos os tipos", value: "" },
        { label: "Hotel", value: "hotels" },
        { label: "Sede", value: "headquarters" },
      ],
    });
  });

  it("\"Tipo de setor\" com as opções recebidas do servidor", () => {
    expect(field(fields, "type").options).toEqual([
      { label: "Todos os tipos", value: "" },
      ...SERVER_TYPES,
    ]);
  });

  it("\"Situação\" com Todas (`all`, padrão), Ativas e Inativas", () => {
    expect(field(fields, "status")).toMatchObject({
      label: "Situação",
      placeholder: "Todas",
      options: [
        { label: "Todas", value: "all" },
        { label: "Ativas", value: "active" },
        { label: "Inativas", value: "inactive" },
      ],
    });
    expect(SECTOR_LIST_DEFAULT_FILTERS).toEqual({ presence: "", type: "", status: "all" });
  });

  it("os chips mostram os filtros aplicados, e \"Todas\" não vira chip", () => {
    expect(buildSectorFilterChips(SECTOR_LIST_DEFAULT_FILTERS, fields)).toEqual([]);
    expect(
      buildSectorFilterChips(
        { presence: "hotels", type: "commercial", status: "inactive" },
        fields,
      ),
    ).toEqual([
      { key: "presence", label: "Tipo de propriedade: Hotel" },
      { key: "type", label: "Tipo: Comercial (novo)" },
      { key: "status", label: "Situação: Inativas" },
    ]);
  });

  it("\"Limpar\" volta a `status=all`, sem filtro ativo", () => {
    expect(hasActiveSectorListFilters(SECTOR_LIST_DEFAULT_FILTERS)).toBe(false);
    expect(hasActiveSectorListFilters({ ...SECTOR_LIST_DEFAULT_FILTERS, status: "active" })).toBe(
      true,
    );
    expect(hasActiveSectorListFilters({ ...SECTOR_LIST_DEFAULT_FILTERS, type: "commercial" })).toBe(
      true,
    );
  });

  it("\"Ver N setores\", com o singular, e \"Ver setores\" sem o total", () => {
    expect(formatSectorPreviewLabel(0)).toBe("Ver 0 setores");
    expect(formatSectorPreviewLabel(1)).toBe("Ver 1 setor");
    expect(formatSectorPreviewLabel(12)).toBe("Ver 12 setores");
    expect(formatSectorPreviewLabel(null)).toBe("Ver setores");
  });
});

describe("filtros de Vínculos → Setores (D7)", () => {
  const fields = buildSectorFilterFields(SERVER_TYPES);

  it("continua sem \"Todas\", com Ativas sem `status` e Inativas", () => {
    expect(EMPTY_SECTOR_FILTERS.status).toBe("");
    expect(field(fields, "status").options).toEqual([
      { label: "Ativas", value: "" },
      { label: "Inativas", value: "inactive" },
    ]);
  });

  it("também usa os tipos de setor recebidos", () => {
    expect(field(fields, "type").options).toEqual([
      { label: "Todos os tipos", value: "" },
      ...SERVER_TYPES,
    ]);
  });
});
