const {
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
