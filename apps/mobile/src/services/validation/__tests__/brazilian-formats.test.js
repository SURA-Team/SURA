// Tabela de casos da SPEC-021 (contracts/regras-de-formato.md, "Casos de teste").
// Os testes do sura-common implementam as mesmas linhas, para que servidor e
// aplicativo aceitem e recusem os mesmos valores (SC-005).
import {
  AREA_CODES,
  REASON_INVALID_AREA_CODE,
  REASON_INVALID_CHECK_DIGIT,
  REASON_INVALID_FORMAT,
  normalizeCnpj,
  normalizePhone,
  normalizePostalCode,
  toCnpjCharacters,
} from "../brazilian-formats";

const CNPJ_ACEITOS = [
  ["46905193000120", "46905193000120"],
  ["46.905.193/0001-20", "46905193000120"],
  [" 46 905 193 0001 20 ", "46905193000120"],
  ["12ABC34501DE35", "12ABC34501DE35"],
  ["12.abc.345/01de-35", "12ABC34501DE35"],
];

const CNPJ_RECUSADOS = [
  ["46905193000121", REASON_INVALID_CHECK_DIGIT],
  ["12ABC34501DE36", REASON_INVALID_CHECK_DIGIT],
  ["00000000000000", REASON_INVALID_CHECK_DIGIT],
  ["4690519300012", REASON_INVALID_FORMAT],
  ["469051930001200", REASON_INVALID_FORMAT],
  ["12ABC34501DEA5", REASON_INVALID_FORMAT],
  ["4690519300012#", REASON_INVALID_FORMAT],
  ["12ÁBC34501DE35", REASON_INVALID_FORMAT],
];

const CEP_ACEITOS = [
  ["80010000", "80010000"],
  ["80010-000", "80010000"],
  ["80.010-000", "80010000"],
  ["00000000", "00000000"],
];

const CEP_RECUSADOS = [
  ["8001000", REASON_INVALID_FORMAT],
  ["800100000", REASON_INVALID_FORMAT],
  ["8001A000", REASON_INVALID_FORMAT],
];

const TELEFONE_ACEITOS = [
  ["41999998888", "41999998888"],
  ["(41) 99999-8888", "41999998888"],
  ["+55 41 99999-8888", "41999998888"],
  ["+5541999998888", "41999998888"],
  ["4133334444", "4133334444"],
  ["(41) 3333-4444", "4133334444"],
  // DDD 55, do Rio Grande do Sul.
  ["55999998888", "55999998888"],
];

const TELEFONE_RECUSADOS = [
  // O `55` sem `+` não é código de país.
  ["5541999998888", REASON_INVALID_FORMAT],
  // Celular sem o 9 depois do DDD.
  ["41899998888", REASON_INVALID_FORMAT],
  ["419999988", REASON_INVALID_FORMAT],
  ["41 9999A-8888", REASON_INVALID_FORMAT],
  ["+1 415 555 0100", REASON_INVALID_FORMAT],
  ["+55", REASON_INVALID_FORMAT],
  ["20999998888", REASON_INVALID_AREA_CODE],
  ["0133334444", REASON_INVALID_AREA_CODE],
];

describe("CNPJ", () => {
  it.each(CNPJ_ACEITOS)("aceita %p e grava %p", (entrada, gravado) => {
    expect(normalizeCnpj(entrada)).toEqual({ ok: true, value: gravado });
  });

  it.each(CNPJ_RECUSADOS)("recusa %p com o motivo %p", (entrada, motivo) => {
    expect(normalizeCnpj(entrada)).toEqual({ ok: false, reason: motivo });
  });
});

describe("CEP", () => {
  it.each(CEP_ACEITOS)("aceita %p e grava %p", (entrada, gravado) => {
    expect(normalizePostalCode(entrada)).toEqual({ ok: true, value: gravado });
  });

  it.each(CEP_RECUSADOS)("recusa %p com o motivo %p", (entrada, motivo) => {
    expect(normalizePostalCode(entrada)).toEqual({ ok: false, reason: motivo });
  });
});

describe("Telefone", () => {
  it.each(TELEFONE_ACEITOS)("aceita %p e grava %p", (entrada, gravado) => {
    expect(normalizePhone(entrada)).toEqual({ ok: true, value: gravado });
  });

  it.each(TELEFONE_RECUSADOS)("recusa %p com o motivo %p", (entrada, motivo) => {
    expect(normalizePhone(entrada)).toEqual({ ok: false, reason: motivo });
  });
});

describe("toCnpjCharacters", () => {
  it("mantém só números e letras, em maiúsculas", () => {
    expect(toCnpjCharacters(" 12.abc.345/01de-35 ")).toBe("12ABC34501DE35");
    expect(toCnpjCharacters("1#2ç")).toBe("12");
    expect(toCnpjCharacters(undefined)).toBe("");
  });
});

describe("Lista de DDDs", () => {
  it("tem os 67 códigos da Anatel", () => {
    expect(AREA_CODES.size).toBe(67);
    expect(["11", "55", "99"].every((code) => AREA_CODES.has(code))).toBe(true);
    expect(
      ["10", "20", "23", "25", "26", "29", "30", "36", "39", "40", "50", "52"].some((code) =>
        AREA_CODES.has(code),
      ),
    ).toBe(false);
  });
});

describe("Valor que não é texto", () => {
  it.each([normalizeCnpj, normalizePostalCode, normalizePhone])(
    "é recusado por formato",
    (normalize) => {
      expect(normalize(41999998888)).toEqual({ ok: false, reason: REASON_INVALID_FORMAT });
      expect(normalize(undefined)).toEqual({ ok: false, reason: REASON_INVALID_FORMAT });
    },
  );
});
