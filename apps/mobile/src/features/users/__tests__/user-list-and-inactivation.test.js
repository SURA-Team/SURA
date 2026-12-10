const {
  EMPTY_USER_FILTERS,
  INVALID_PERIOD_MESSAGE,
  buildUserFilterChips,
  initialUserFilters,
  isListNarrowed,
  removeUserFilter,
  toServiceFilters,
} = require("../user-list-model");
const {
  INACTIVATION_OUTCOME,
  canInactivateUser,
  getInactivationOutcome,
  validateInactivationReason,
} = require("../user-inactivation");
const {
  describeInvitationSummary,
  formatAddress,
  formatCpf,
  formatPhone,
  getDisplayName,
  getInitials,
} = require("../user-presentation");

describe("toServiceFilters", () => {
  it("sem filtro de situação não envia status: os inativos ficam ocultos", () => {
    expect(toServiceFilters(EMPTY_USER_FILTERS)).toEqual({ filters: {} });
  });

  it("traduz os chips e as datas", () => {
    expect(
      toServiceFilters({
        ...EMPTY_USER_FILTERS,
        statusKey: "inactive",
        propertyId: "property-1",
        createdFrom: "01/10/2026",
        createdTo: "31/10/2026",
      }),
    ).toEqual({
      filters: {
        status: "inactive",
        propertyId: "property-1",
        createdFrom: "2026-10-01",
        createdTo: "2026-10-31",
      },
    });
  });

  it("reúne as duas situações de convite pendente", () => {
    expect(toServiceFilters({ ...EMPTY_USER_FILTERS, statusKey: "pending-invitation" })).toEqual({
      filters: { status: ["invited", "invitation_expired"] },
    });
  });

  it("recusa período invertido", () => {
    expect(
      toServiceFilters({ ...EMPTY_USER_FILTERS, createdFrom: "02/10/2026", createdTo: "01/10/2026" }),
    ).toEqual({ error: INVALID_PERIOD_MESSAGE });
  });

  it("sabe quando a lista está restrita", () => {
    expect(isListNarrowed("", {})).toBe(false);
    expect(isListNarrowed(" ana ", {})).toBe(true);
    expect(isListNarrowed("", { status: "inactive" })).toBe(true);
  });
});

describe("chips dos filtros aplicados", () => {
  const options = {
    sectors: [{ id: "sector-1", name: "Governança" }],
    jobTitles: [],
    properties: [{ id: "property-1", name: "Sede Curitiba" }],
  };

  it("sem filtros, não mostra chips; Todos não vira chip", () => {
    expect(buildUserFilterChips(EMPTY_USER_FILTERS, options)).toEqual([]);
  });

  it("mostra a situação, os nomes e as datas como foram escolhidos", () => {
    expect(
      buildUserFilterChips(
        {
          ...EMPTY_USER_FILTERS,
          statusKey: "active",
          sectorId: "sector-1",
          propertyId: "property-1",
          createdFrom: "01/10/2026",
          createdTo: "31/10/2026",
        },
        options,
      ),
    ).toEqual([
      { key: "statusKey", label: "Status: Ativo" },
      { key: "sectorId", label: "Setor: Governança" },
      { key: "propertyId", label: "Propriedade: Sede Curitiba" },
      { key: "createdFrom", label: "Cadastro de: 01/10/2026" },
      { key: "createdTo", label: "Cadastro até: 31/10/2026" },
    ]);
  });

  it("retirar um chip volta só aquele filtro ao padrão", () => {
    const applied = { ...EMPTY_USER_FILTERS, statusKey: "inactive", sectorId: "sector-1" };

    expect(removeUserFilter(applied, "statusKey")).toEqual({
      ...EMPTY_USER_FILTERS,
      sectorId: "sector-1",
    });
  });
});

describe("inativação", () => {
  it("só é oferecida para usuário ativo e com a permissão", () => {
    expect(canInactivateUser({ status: "active" }, true)).toBe(true);
    expect(canInactivateUser({ status: "active" }, false)).toBe(false);
    expect(canInactivateUser({ status: "inactive" }, true)).toBe(false);
  });

  it("exige motivo", () => {
    expect(validateInactivationReason("  ")).toBe("Informe o motivo da inativação.");
    expect(validateInactivationReason("Desligamento")).toBe("");
  });

  it("indisponibilidade não aparece como concluída e mantém o formulário", () => {
    const outcome = getInactivationOutcome({ code: "SERVICE_UNAVAILABLE" }, { name: "Ana" });

    expect(outcome.type).toBe(INACTIVATION_OUTCOME.DIALOG);
    expect(outcome.dialog).toEqual(
      expect.objectContaining({ title: "Inativação indisponível", action: "stay" }),
    );
  });

  it("último responsável cita o nome e a propriedade", () => {
    const outcome = getInactivationOutcome(
      { code: "USER_IS_LAST_PROPERTY_MANAGER" },
      { name: "Ana Prado" },
      ["Sede Curitiba"],
    );

    expect(outcome.dialog.description).toContain("Ana Prado");
    expect(outcome.dialog.description).toContain("Sede Curitiba");
  });

  it("motivo recusado pelo servidor volta ao campo", () => {
    expect(getInactivationOutcome({ code: "VALIDATION_ERROR" }, {})).toEqual({
      type: INACTIVATION_OUTCOME.FIELD,
      message: "Informe o motivo da inativação.",
    });
  });
});

describe("apresentação", () => {
  it("usa o e-mail quando o usuário ainda não tem nome", () => {
    expect(getDisplayName({ email: "a@b.com" })).toBe("a@b.com");
    expect(getInitials({ name: "Marina Souza" })).toBe("MS");
    expect(getInitials({ email: "joao@b.com" })).toBe("J");
  });

  it("formata CPF, telefone e endereço", () => {
    expect(formatCpf("52998224725")).toBe("529.982.247-25");
    expect(formatPhone("+5541999998888")).toBe("(41) 99999-8888");
    expect(
      formatAddress({ street: "Rua XV de Novembro", number: "1200", city: "Curitiba", state: "PR" }),
    ).toBe("Rua XV de Novembro, 1200 — Curitiba/PR");
  });

  it("resume os convites", () => {
    expect(describeInvitationSummary({ total: 3, invited: 2, expired: 1 })).toBe(
      "3 convites • 2 pendentes • 1 expirado",
    );
  });

  it("omite do resumo a situação sem convites", () => {
    expect(describeInvitationSummary({ total: 2, invited: 2, expired: 0 })).toBe(
      "2 convites • 2 pendentes",
    );
    expect(describeInvitationSummary({ total: 1, invited: 0, expired: 1 })).toBe(
      "1 convite • 1 expirado",
    );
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
