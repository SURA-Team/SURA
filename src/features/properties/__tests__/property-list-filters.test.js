const {
  EMPTY_PROPERTY_FILTERS,
  buildFilterChips,
  findPageOutOfRange,
  hasActiveFilters,
} = require("../property-list-filters");
const { describeInactivationBlock } = require("../property-presentation");

describe("filtros da lista de propriedades", () => {
  it("monta os chips dos filtros aplicados como no PROP 01.8", () => {
    expect(
      buildFilterChips({ type: "hotel", region: "south", status: "" }),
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

describe("bloqueio da inativação (PROP 03.2)", () => {
  it("soma usuários e convites pendentes", () => {
    expect(
      describeInactivationBlock({ linkedUsersCount: 10, pendingInvitationsCount: 2 }),
    ).toBe(
      "Esta propriedade ainda tem 12 usuários ativos ou convites pendentes. Inative ou transfira esses vínculos antes de inativá-la.",
    );
  });

  it("usa o singular do Conteúdo e Mensagens", () => {
    expect(describeInactivationBlock({ linkedUsersCount: 0, pendingInvitationsCount: 1 })).toMatch(
      /^Esta propriedade ainda tem 1 usuário ativo ou convite pendente\./,
    );
  });
});

// TASK-ORG-027: o contrato aceita uma situação por vez, então não há "Todas".
describe("filtro de situação das listas de Estrutura Organizacional", () => {
  const { PROPERTY_FILTER_FIELDS } = require("../property-list-filters");
  const { SECTOR_FILTER_FIELDS } = require("@/features/sectors/sector-list-filters");

  it.each([
    ["propriedades", PROPERTY_FILTER_FIELDS],
    ["setores", SECTOR_FILTER_FIELDS],
  ])("oferece só Ativas, o padrão sem `status`, e Inativas em %s", (_name, fields) => {
    const status = fields.find((field) => field.key === "status");

    expect(status.placeholder).toBe("Ativas");
    expect(status.options).toEqual([
      { label: "Ativas", value: "" },
      { label: "Inativas", value: "inactive" },
    ]);
  });
});
