const {
  describeInactivationBlock,
  describePropertyChanges,
  formatCollaboratorsCount,
  formatPropertyMeta,
  formatRelativeDateTime,
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} = require("../property-presentation");

describe("apresentacao da propriedade", () => {
  it.each([
    ["headquarters", "Sede"],
    ["hotel", "Hotel"],
  ])("traduz o tipo %s como no Figma", (type, label) => {
    expect(getPropertyTypeLabel(type)).toBe(label);
  });

  it("usa um rotulo seguro para tipo desconhecido", () => {
    expect(getPropertyTypeLabel("unknown")).toBe("Tipo não informado");
  });

  it("combina rotulo e cores do status", () => {
    expect(getPropertyStatusPresentation("active")).toEqual({
      label: "Ativa",
      background: expect.any(String),
      color: expect.any(String),
    });
  });

  it("cai no estado inativo quando o status e desconhecido", () => {
    expect(getPropertyStatusPresentation("unknown").label).toBe("Inativa");
  });

  it("omite a quantidade de colaboradores que nao veio (Servico de Usuarios fora)", () => {
    expect(formatCollaboratorsCount(undefined)).toBeNull();
    expect(formatCollaboratorsCount(0)).toBe("Nenhum colaborador");
    expect(formatCollaboratorsCount(1)).toBe("1 colaborador");
    expect(formatCollaboratorsCount(120)).toBe("120 colaboradores");
  });

  it("monta a linha de tipo, local e situacao", () => {
    const property = { type: "headquarters", city: "Curitiba", state: "Paraná", status: "active" };

    expect(formatPropertyMeta(property)).toBe("Sede • Curitiba, Paraná");
    expect(formatPropertyMeta(property, { withStatus: true })).toBe(
      "Sede • Curitiba, Paraná • Ativa",
    );
  });

  it("lista os campos alterados por outra pessoa, na ordem do formulario (secao 4.3)", () => {
    const edited = { name: "Sede Curitiba", phone: "41999990001", city: "Curitiba", history: [] };
    const latest = { name: "Sede Batel", city: "Curitiba", history: [{ description: "x" }] };

    expect(describePropertyChanges(edited, latest)).toEqual(["Nome", "Telefone"]);
  });

  it("trata campo ausente e vazio como iguais e aceita a releitura que falhou", () => {
    expect(describePropertyChanges({ notes: "" }, { notes: undefined })).toEqual([]);
    expect(describePropertyChanges({ name: "A" }, null)).toEqual([]);
  });

  it("formata a data do historico de forma relativa", () => {
    const now = new Date(2026, 9, 14, 18, 0);

    expect(formatRelativeDateTime(new Date(2026, 9, 14, 14, 32).toISOString(), now)).toBe(
      "Hoje, 14:32",
    );
    expect(formatRelativeDateTime(new Date(2026, 9, 13, 16, 45).toISOString(), now)).toBe(
      "Ontem, 16:45",
    );
    expect(formatRelativeDateTime(new Date(2026, 7, 8, 9, 21).toISOString(), now)).toBe(
      "08 ago, 09:21",
    );
  });
});

// SPEC-005, história 3, cenário 5; seção 3 de
// specs/005-propriedades/contracts/regras-do-aplicativo.md e seção 4.4 das
// Mensagens de Estrutura Organizacional (D9).
describe("bloqueio da inativação", () => {
  it("separa os usuários e os convites, lidos de `details.effects`", () => {
    expect(
      describeInactivationBlock({ linkedUsersCount: 3, effects: { pendingInvitationsCount: 2 } }),
    ).toBe(
      "Esta propriedade ainda tem 3 usuários ativos. Transfira ou inative esses usuários antes de inativá-la.\n\n" +
        "Na inativação, 2 convites pendentes serão cancelados, e quem enviou cada um será avisado.",
    );
  });

  it("com um usuário e um convite, usa o singular", () => {
    expect(
      describeInactivationBlock({ linkedUsersCount: 1, effects: { pendingInvitationsCount: 1 } }),
    ).toBe(
      "Esta propriedade ainda tem 1 usuário ativo. Transfira ou inative esse usuário antes de inativá-la.\n\n" +
        "Na inativação, 1 convite pendente será cancelado, e quem o enviou será avisado.",
    );
  });

  it("sem convites, não mostra o complemento", () => {
    expect(
      describeInactivationBlock({ linkedUsersCount: 1, effects: { pendingInvitationsCount: 0 } }),
    ).toBe(
      "Esta propriedade ainda tem 1 usuário ativo. Transfira ou inative esse usuário antes de inativá-la.",
    );
  });

  it("sem `details.effects`, mostra só os usuários (antes da SPEC-010)", () => {
    expect(describeInactivationBlock({ linkedUsersCount: 5 })).toBe(
      "Esta propriedade ainda tem 5 usuários ativos. Transfira ou inative esses usuários antes de inativá-la.",
    );
  });

  it("não soma os convites aos usuários nem lê `details.pendingInvitationsCount`", () => {
    expect(
      describeInactivationBlock({ linkedUsersCount: 2, pendingInvitationsCount: 4 }),
    ).toBe(
      "Esta propriedade ainda tem 2 usuários ativos. Transfira ou inative esses usuários antes de inativá-la.",
    );
  });
});
