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
      expect.objectContaining({ title: "A inativação não foi concluída", action: "retry" }),
    );
  });

  it("último responsável cita o nome e a propriedade", () => {
    const outcome = getInactivationOutcome(
      { code: "USER_IS_LAST_PROPERTY_MANAGER" },
      { name: "Ana Prado" },
      { propertyNames: ["Sede Curitiba"] },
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
    expect(getInitials({ email: "joao@b.com" })).toBe("JO");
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
