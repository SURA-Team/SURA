const {
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} = require("../property-presentation");

describe("apresentacao da propriedade", () => {
  it.each([
    ["headquarters", "Sede administrativa"],
    ["hotel", "Hotel"],
  ])("traduz o tipo %s", (type, label) => {
    expect(getPropertyTypeLabel(type)).toBe(label);
  });

  it("usa um rotulo seguro para tipo desconhecido", () => {
    expect(getPropertyTypeLabel("unknown")).toBe("Tipo n\u00e3o informado");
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
});
