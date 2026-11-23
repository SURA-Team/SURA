import {
  SECTOR_WITHOUT_PRESENCE_LABEL,
  formatCollaboratorsCount,
  formatSectorPropertiesCount,
  getSectorPresenceLabel,
  getSectorStatusPresentation,
  getSectorTypeLabel,
  isHeadquartersOnly,
} from "../sector-presentation";

describe("formatSectorPropertiesCount", () => {
  it("usa o nome do que é contado quando a presença é um tipo só", () => {
    expect(formatSectorPropertiesCount(70, ["hotels"])).toBe("70 hotéis");
    expect(formatSectorPropertiesCount(2, ["headquarters"])).toBe("2 sedes");
  });

  it("concorda com o singular", () => {
    expect(formatSectorPropertiesCount(1, ["hotels"])).toBe("1 hotel");
    expect(formatSectorPropertiesCount(1, ["headquarters"])).toBe("1 sede");
  });

  it("conta propriedades nos dois tipos ou sem presença", () => {
    expect(formatSectorPropertiesCount(30, ["hotels", "headquarters"])).toBe(
      "30 propriedades",
    );
    expect(formatSectorPropertiesCount(0, [])).toBe("0 propriedades");
  });
});

describe("formatCollaboratorsCount", () => {
  it("concorda com o número", () => {
    expect(formatCollaboratorsCount(1)).toBe("1 colaborador");
    expect(formatCollaboratorsCount(999)).toBe("999 colaboradores");
  });
});

describe("getSectorPresenceLabel (ADR-017)", () => {
  it("mostra a lista: Hotéis, Sedes ou Hotéis e sedes", () => {
    expect(getSectorPresenceLabel(["hotels"])).toBe("Hotéis");
    expect(getSectorPresenceLabel(["headquarters"])).toBe("Sedes");
    expect(getSectorPresenceLabel(["headquarters", "hotels"])).toBe("Hotéis e sedes");
  });

  it("dá o texto das Mensagens ao setor sem vínculo, sem erro", () => {
    expect(SECTOR_WITHOUT_PRESENCE_LABEL).toBe("Não vinculado a hotéis nem a sedes");
    expect(getSectorPresenceLabel([])).toBe(SECTOR_WITHOUT_PRESENCE_LABEL);
    expect(getSectorPresenceLabel(undefined)).toBe(SECTOR_WITHOUT_PRESENCE_LABEL);
    expect(getSectorPresenceLabel(["outro"])).toBe(SECTOR_WITHOUT_PRESENCE_LABEL);
  });
});

describe("isHeadquartersOnly", () => {
  it("só é verdadeiro com presença exclusiva em sedes", () => {
    expect(isHeadquartersOnly(["headquarters"])).toBe(true);
    expect(isHeadquartersOnly(["hotels", "headquarters"])).toBe(false);
    expect(isHeadquartersOnly([])).toBe(false);
  });
});

describe("rótulos", () => {
  it("traduz o tipo, com um texto para o que não se conhece", () => {
    expect(getSectorTypeLabel("administrative")).toBe("Administrativo");
    expect(getSectorTypeLabel("x")).toBe("Não informado");
  });

  it("trata status desconhecido como inativo", () => {
    expect(getSectorStatusPresentation("active").label).toBe("Ativo");
    expect(getSectorStatusPresentation("x").label).toBe("Inativo");
  });
});
