// Regras puras do rascunho dos formulários (SPEC-014, data-model.md; D1, D10
// e D12).
const {
  draftKey,
  isEmptyValue,
  isExpired,
  joinParts,
  splitIntoParts,
  utf8Length,
} = require("../drafts/draft-policy");

const DAY_MS = 24 * 60 * 60 * 1000;

describe("isEmptyValue", () => {
  it.each([
    ["null", null],
    ["undefined", undefined],
    ["texto vazio", ""],
    ["texto só com espaços", "   "],
    ["lista vazia", []],
    ["lista de vazios", ["", null]],
    ["objeto sem valor preenchido", { cep: "", numero: null }],
  ])("%s é vazio", (_, value) => {
    expect(isEmptyValue(value)).toBe(true);
  });

  it.each([
    ["texto", "Hotel Joinville"],
    ["CNPJ incompleto, guardado como está (FR-014)", "12.345"],
    ["número zero", 0],
    ["falso", false],
    ["lista com um valor", ["a"]],
    ["objeto com um valor", { cep: "89200-000", numero: "" }],
  ])("%s não é vazio", (_, value) => {
    expect(isEmptyValue(value)).toBe(false);
  });
});

describe("draftKey", () => {
  it("monta a chave por usuário, tipo e parte", () => {
    expect(draftKey("u-1", "property", 0)).toBe("sura.draft.u-1.property.0");
    expect(draftKey("u-1", "jobTitle", 3)).toBe("sura.draft.u-1.jobTitle.3");
  });
});

describe("splitIntoParts e joinParts", () => {
  it("texto curto fica numa parte só", () => {
    expect(splitIntoParts("abc")).toEqual(["abc"]);
    expect(splitIntoParts("")).toEqual([""]);
  });

  it("divide em partes de até 2.000 bytes em UTF-8 e junta de volta", () => {
    const text = "ação-".repeat(1500);
    const parts = splitIntoParts(text);

    expect(parts.length).toBeGreaterThan(1);
    parts.forEach((part) => expect(utf8Length(part)).toBeLessThanOrEqual(2000));
    expect(joinParts(parts)).toBe(text);
  });

  it("não corta um caractere de vários bytes ao meio", () => {
    const parts = splitIntoParts("ééé", 3);

    expect(parts).toEqual(["é", "é", "é"]);
  });
});

describe("isExpired", () => {
  const now = Date.UTC(2026, 11, 13, 12, 0, 0);

  it("vale até 7 dias e vence depois deles", () => {
    expect(isExpired(now - 7 * DAY_MS, now)).toBe(false);
    expect(isExpired(now - 7 * DAY_MS - 1, now)).toBe(true);
  });

  it("usa o número de dias da configuração (D12)", () => {
    expect(isExpired(now - 2 * DAY_MS, now, 3)).toBe(false);
    expect(isExpired(now - 4 * DAY_MS, now, 3)).toBe(true);
  });

  it("vence com o relógio mais de 24 horas no futuro (D10)", () => {
    expect(isExpired(now + DAY_MS, now)).toBe(false);
    expect(isExpired(now + DAY_MS + 1, now)).toBe(true);
  });

  it("sem data válida, vence", () => {
    expect(isExpired(undefined, now)).toBe(true);
    expect(isExpired(Number.NaN, now)).toBe(true);
  });
});
