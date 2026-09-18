import {
  formatCollaboratorsCount,
  formatSectorPropertiesCount,
  getSectorPresenceLabel,
  getSectorStatusPresentation,
  getSectorTypeLabel,
} from "../sector-presentation";

describe("formatSectorPropertiesCount", () => {
  it("usa o nome do que é contado", () => {
    expect(formatSectorPropertiesCount(70, "hotels")).toBe("70 hotéis");
    expect(formatSectorPropertiesCount(2, "headquarters")).toBe("2 sedes");
  });

  it("concorda com o singular", () => {
    expect(formatSectorPropertiesCount(1, "hotels")).toBe("1 hotel");
    expect(formatSectorPropertiesCount(1, "headquarters")).toBe("1 sede");
  });

  it("conta propriedades quando o setor está nos dois tipos", () => {
    expect(formatSectorPropertiesCount(12, "both")).toBe("12 propriedades");
    expect(formatSectorPropertiesCount(0, undefined)).toBe("0 propriedades");
  });
});

describe("formatCollaboratorsCount", () => {
  it("concorda com o número", () => {
    expect(formatCollaboratorsCount(1)).toBe("1 colaborador");
    expect(formatCollaboratorsCount(999)).toBe("999 colaboradores");
  });
});

describe("rótulos", () => {
  it("traduz presença e tipo, com um texto para o que não se conhece", () => {
    expect(getSectorPresenceLabel("both")).toBe("Hotéis e sedes");
    expect(getSectorPresenceLabel(null)).toBe("Nenhuma propriedade");
    expect(getSectorTypeLabel("administrative")).toBe("Administrativo");
    expect(getSectorTypeLabel("x")).toBe("Não informado");
  });

  it("trata status desconhecido como inativo", () => {
    expect(getSectorStatusPresentation("active").label).toBe("Ativo");
    expect(getSectorStatusPresentation("x").label).toBe("Inativo");
  });
});
