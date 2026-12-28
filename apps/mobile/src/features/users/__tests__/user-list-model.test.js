// Busca, filtros, ordem e páginas da lista de usuários (SPEC-015, T024).
const {
  DEFAULT_USER_SORT,
  EMPTY_USER_FILTERS,
  INVALID_DATE_MESSAGE,
  INVALID_PERIOD_MESSAGE,
  buildUserFilterChips,
  countUserFilters,
  describeSort,
  formatClearFiltersLabel,
  formatFiltersButtonLabel,
  formatPreviewLabel,
  formatSortFieldLabel,
  initialUserFilters,
  isListNarrowed,
  isSortReversed,
  removeUserFilter,
  toServiceFilters,
  toggleSortField,
  toggleSortOrder,
} = require("../user-list-model");
const {
  USER_LIST_PAGE_SIZE,
  formatLoadMoreLabel,
  formatLoadedUsers,
  formatUserTotal,
  hasMoreUsers,
  mergeUserPages,
} = require("../user-list-pages");

const draft = (changes) => ({ ...EMPTY_USER_FILTERS, ...changes });

describe("toServiceFilters", () => {
  it("sem filtro de situação não envia status: os inativos ficam ocultos", () => {
    expect(toServiceFilters(EMPTY_USER_FILTERS)).toEqual({ filters: {} });
  });

  it.each([
    ["active", "active"],
    ["inactive", "inactive"],
    ["pending-invitation", "pendingInvitation"],
    ["registration-pending", "registration_pending"],
  ])("a situação %s envia um só status", (statusKey, status) => {
    expect(toServiceFilters(draft({ statusKey }))).toEqual({ filters: { status } });
  });

  it("junta todos os filtros, com as datas no formato do contrato", () => {
    expect(
      toServiceFilters({
        statusKey: "active",
        propertyId: "property-1",
        sectorId: "sector-1",
        jobTitleId: "job-title-1",
        createdFrom: "01/10/2026",
        createdTo: "31/10/2026",
      }),
    ).toEqual({
      filters: {
        status: "active",
        propertyId: "property-1",
        sectorId: "sector-1",
        jobTitleId: "job-title-1",
        createdFrom: "2026-10-01",
        createdTo: "2026-10-31",
      },
    });
  });

  it("aceita o período de um dia só e o que tem só uma das datas", () => {
    expect(toServiceFilters(draft({ createdFrom: "01/10/2026", createdTo: "01/10/2026" }))).toEqual({
      filters: { createdFrom: "2026-10-01", createdTo: "2026-10-01" },
    });
    expect(toServiceFilters(draft({ createdTo: "01/10/2026" }))).toEqual({
      filters: { createdTo: "2026-10-01" },
    });
  });

  it("recusa período invertido, inclusive na virada do ano", () => {
    const refused = { error: INVALID_PERIOD_MESSAGE, fields: ["createdFrom", "createdTo"] };

    expect(INVALID_PERIOD_MESSAGE).toBe("A data inicial não pode ser depois da final");
    expect(toServiceFilters(draft({ createdFrom: "02/10/2026", createdTo: "01/10/2026" }))).toEqual(
      refused,
    );
    expect(toServiceFilters(draft({ createdFrom: "01/01/2026", createdTo: "31/12/2025" }))).toEqual(
      refused,
    );
  });

  it("recusa data incompleta ou que não existe, com o campo a corrigir", () => {
    expect(toServiceFilters(draft({ createdFrom: "01/10", createdTo: "01/10/2026" }))).toEqual({
      error: INVALID_DATE_MESSAGE,
      fields: ["createdFrom"],
    });
    expect(toServiceFilters(draft({ createdTo: "31/02/2026" }))).toEqual({
      error: INVALID_DATE_MESSAGE,
      fields: ["createdTo"],
    });
  });

  it("sabe quando a lista está restrita", () => {
    expect(isListNarrowed("", {})).toBe(false);
    expect(isListNarrowed(" ana ", {})).toBe(true);
    expect(isListNarrowed("", { status: "inactive" })).toBe(true);
  });
});

describe("filtros aplicados", () => {
  const options = {
    sectors: [{ id: "sector-1", name: "Governança" }],
    jobTitles: [{ id: "job-title-1", name: "Camareira" }],
    properties: [{ id: "property-1", name: "Sede Curitiba" }],
  };
  const applied = {
    statusKey: "pending-invitation",
    sectorId: "sector-1",
    jobTitleId: "job-title-1",
    propertyId: "property-1",
    createdFrom: "01/11/2026",
    createdTo: "30/11/2026",
  };

  // O período do ano atual sai sem o ano: o teste fixa 2026.
  beforeEach(() => jest.useFakeTimers({ now: new Date(2026, 10, 15) }));
  afterEach(() => jest.useRealTimers());

  it("sem filtros, não mostra chips; Todos não vira chip", () => {
    expect(buildUserFilterChips(EMPTY_USER_FILTERS, options)).toEqual([]);
  });

  it("mostra só os valores, na ordem do painel, e o período num chip só", () => {
    expect(buildUserFilterChips(applied, options)).toEqual([
      { key: "statusKey", label: "Convite pendente" },
      { key: "propertyId", label: "Sede Curitiba" },
      { key: "sectorId", label: "Governança" },
      { key: "jobTitleId", label: "Camareira" },
      { key: "period", label: "01/11 a 30/11" },
    ]);
  });

  it("mostra as datas completas fora do ano atual e diz qual é a única data", () => {
    const label = (changes) => buildUserFilterChips(draft(changes), options)[0].label;

    expect(label({ createdFrom: "01/11/2025", createdTo: "30/01/2026" })).toBe(
      "01/11/2025 a 30/01/2026",
    );
    expect(label({ createdFrom: "01/11/2023", createdTo: "30/11/2023" })).toBe(
      "01/11/2023 a 30/11/2023",
    );
    expect(label({ createdFrom: "01/11/2025" })).toBe("Cadastro de: 01/11/2025");
    expect(label({ createdTo: "30/01/2026" })).toBe("Cadastro até: 30/01/2026");
  });

  it("enquanto o nome não chega, mostra o filtro, e nunca o identificador", () => {
    expect(buildUserFilterChips(draft({ propertyId: "property-1" }), undefined)).toEqual([
      { key: "propertyId", label: "Propriedade" },
    ]);
  });

  it("conta o período como um filtro", () => {
    expect(countUserFilters(EMPTY_USER_FILTERS)).toBe(0);
    expect(countUserFilters(applied)).toBe(5);
    expect(countUserFilters(draft({ createdFrom: "01/11/2026" }))).toBe(1);
    expect(formatClearFiltersLabel(EMPTY_USER_FILTERS)).toBe("Limpar");
    expect(formatClearFiltersLabel(draft({ createdFrom: "1", createdTo: "2" }))).toBe("Limpar (1)");
    expect(formatFiltersButtonLabel(EMPTY_USER_FILTERS)).toBe("Filtros");
    expect(formatFiltersButtonLabel(applied)).toBe("Filtros (5)");
  });

  it("retirar um chip volta só aquele filtro ao padrão", () => {
    expect(removeUserFilter(applied, "statusKey")).toEqual({ ...applied, statusKey: "all" });
    expect(removeUserFilter(applied, "sectorId")).toEqual({ ...applied, sectorId: "" });
    expect(removeUserFilter(applied, "period")).toEqual({
      ...applied,
      createdFrom: "",
      createdTo: "",
    });
  });

  it("mostra no botão o total que a lista terá", () => {
    expect(formatPreviewLabel(null)).toBe("Ver usuários");
    expect(formatPreviewLabel(0)).toBe("Ver 0 usuários");
    expect(formatPreviewLabel(1)).toBe("Ver 1 usuário");
    expect(formatPreviewLabel(122)).toBe("Ver 122 usuários");
  });
});

describe("ordem da lista (DOC-056)", () => {
  it("abre pelo nome, de A a Z, e cada critério começa na sua direção", () => {
    expect(DEFAULT_USER_SORT).toEqual({ sortBy: "name", sortOrder: "asc" });
    expect(formatSortFieldLabel(DEFAULT_USER_SORT)).toBe("Nome");

    const byDate = toggleSortField(DEFAULT_USER_SORT);
    expect(byDate).toEqual({ sortBy: "createdAt", sortOrder: "desc" });
    expect(describeSort(byDate)).toBe("Data, mais recentes primeiro");
    expect(toggleSortField(byDate)).toEqual(DEFAULT_USER_SORT);
  });

  it("a seta inverte só a direção", () => {
    const descending = toggleSortOrder(DEFAULT_USER_SORT);

    expect(descending).toEqual({ sortBy: "name", sortOrder: "desc" });
    expect(describeSort(descending)).toBe("Nome, de Z a A");
    expect(toggleSortOrder(descending)).toEqual(DEFAULT_USER_SORT);
  });

  it.each([
    ["name", "asc", false],
    ["name", "desc", true],
    ["createdAt", "desc", false],
    ["createdAt", "asc", true],
  ])("%s em %s: ordem inversa da inicial = %s", (sortBy, sortOrder, isReversed) => {
    expect(isSortReversed({ sortBy, sortOrder })).toBe(isReversed);
  });
});

describe("páginas acumuladas", () => {
  it("junta as páginas sem repetir quem já está na tela", () => {
    expect(mergeUserPages([{ id: "a" }, { id: "b" }], [{ id: "b" }, { id: "c" }])).toEqual([
      { id: "a" },
      { id: "b" },
      { id: "c" },
    ]);
  });

  it("conta de 10 em 10", () => {
    expect(USER_LIST_PAGE_SIZE).toBe(10);
    expect(formatLoadedUsers(10, 122)).toBe("Mostrando 10 de 122 usuários");
    expect(formatLoadedUsers(1, 1)).toBe("Mostrando 1 de 1 usuários");
    expect(formatLoadMoreLabel(1, 122)).toBe("Mostrar mais 10");
    expect(formatLoadMoreLabel(12, 122)).toBe("Mostrar mais 2");
    expect(hasMoreUsers(1, 13)).toBe(true);
    expect(hasMoreUsers(13, 13)).toBe(false);
    expect(formatUserTotal(1)).toBe("1 usuário");
    expect(formatUserTotal(122)).toBe("122 usuários");
  });
});

// "Ver colaboradores" do bloqueio da inativação abre a lista já filtrada pela
// propriedade (SPEC-005, história 3, cenário 5; DOC-066, a13).
describe("filtros iniciais pela rota", () => {
  it("com `propertyId`, abre com o filtro de propriedade aplicado", () => {
    expect(initialUserFilters({ propertyId: "property-3" })).toEqual({
      ...EMPTY_USER_FILTERS,
      propertyId: "property-3",
    });
    expect(toServiceFilters(initialUserFilters({ propertyId: "property-3" }))).toEqual({
      filters: { propertyId: "property-3" },
    });
  });

  it("aceita o parâmetro repetido, como o expo-router o entrega", () => {
    expect(initialUserFilters({ propertyId: ["property-3"] }).propertyId).toBe("property-3");
  });

  it("sem parâmetro, abre sem filtro", () => {
    expect(initialUserFilters({})).toEqual(EMPTY_USER_FILTERS);
    expect(initialUserFilters()).toEqual(EMPTY_USER_FILTERS);
  });
});

// "Ver colaboradores" do bloqueio da inativação do cargo (SPEC-007, história 4,
// cenário 2; D12) e a função única para as três chaves (plano, conflito 7).
describe("filtros iniciais pela rota (SPEC-007)", () => {
  it("com `jobTitleId`, abre com o filtro de cargo aplicado", () => {
    expect(initialUserFilters({ jobTitleId: "job-title-concierge" })).toEqual({
      ...EMPTY_USER_FILTERS,
      jobTitleId: "job-title-concierge",
    });
    expect(toServiceFilters(initialUserFilters({ jobTitleId: "job-title-concierge" }))).toEqual({
      filters: { jobTitleId: "job-title-concierge" },
    });
  });

  it("aceita `sectorId` e ignora chaves que não são filtro", () => {
    expect(initialUserFilters({ sectorId: ["sector-1"], outra: "x" })).toEqual({
      ...EMPTY_USER_FILTERS,
      sectorId: "sector-1",
    });
  });
});

// "Ver colaboradores" do bloqueio da inativação do setor (SPEC-006, D15).
describe("filtros iniciais pela rota (SPEC-006)", () => {
  it("com `sectorId`, abre com o filtro de setor aplicado (SPEC-006, D15)", () => {
    expect(initialUserFilters({ sectorId: "sector-recepcao" })).toEqual({
      ...EMPTY_USER_FILTERS,
      sectorId: "sector-recepcao",
    });
    expect(toServiceFilters(initialUserFilters({ sectorId: ["sector-recepcao"] }))).toEqual({
      filters: { sectorId: "sector-recepcao" },
    });
  });
});
