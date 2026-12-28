// Normalização e validação de CNPJ, CEP e telefone (SPEC-021), iguais às do
// servidor em `packages/python/sura-common/src/sura_common/formats/`. As regras e a
// tabela de casos estão em
// `specs/021-validacao-de-cnpj-cep-e-telefone/contracts/regras-de-formato.md`.
// Módulo folha, sem imports.
//
// Cada função devolve `{ ok: true, value }`, com o valor na forma gravada, ou
// `{ ok: false, reason }`, com o mesmo motivo que o servidor põe em
// `details.reason`.

export const REASON_INVALID_FORMAT = "invalid_format";
export const REASON_INVALID_CHECK_DIGIT = "invalid_check_digit";
export const REASON_INVALID_AREA_CODE = "invalid_area_code";

/** Lista oficial da Anatel, com 67 códigos. */
export const AREA_CODES = new Set(
  (
    "11 12 13 14 15 16 17 18 19 21 22 24 27 28 31 32 33 34 35 37 38 41 42 43 44 45 46 47 48 " +
    "49 51 53 54 55 61 62 63 64 65 66 67 68 69 71 73 74 75 77 79 81 82 83 84 85 86 87 88 89 " +
    "91 92 93 94 95 96 97 98 99"
  ).split(" "),
);

// Caracteres de máscara: espaço, `.`, `/`, `-`, `(` e `)`.
const MASK = /[ ./()-]/g;
const CNPJ_PATTERN = /^[0-9A-Z]{12}[0-9]{2}$/;
const POSTAL_CODE_PATTERN = /^[0-9]{8}$/;
const PHONE_PATTERN = /^[0-9]{2}(?:9[0-9]{8}|[0-9]{8})$/;
const COUNTRY_CODE = "+55";
// Pesos do cálculo da Receita Federal, da esquerda para a direita.
const FIRST_WEIGHTS = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];
const SECOND_WEIGHTS = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2];

const accepted = (value) => ({ ok: true, value });
const refused = (reason) => ({ ok: false, reason });

/**
 * CNPJ sem máscara e em maiúsculas, com o dígito verificador conferido. Cada
 * caractere vale o seu código ASCII menos 48; os 14 caracteres iguais são
 * recusados.
 */
export function normalizeCnpj(value) {
  if (typeof value !== "string") return refused(REASON_INVALID_FORMAT);

  // Só as letras de `a` a `z` passam a maiúsculas; letra acentuada continua inválida.
  const document = stripMask(value).replace(/[a-z]/g, (letter) => letter.toUpperCase());
  if (!CNPJ_PATTERN.test(document)) return refused(REASON_INVALID_FORMAT);

  const values = [...document].map((char) => char.charCodeAt(0) - 48);
  const first = checkDigit(values.slice(0, 12), FIRST_WEIGHTS);
  const second = checkDigit([...values.slice(0, 12), first], SECOND_WEIGHTS);
  const allEqual = new Set(document).size === 1;
  if (allEqual || values[12] !== first || values[13] !== second) {
    return refused(REASON_INVALID_CHECK_DIGIT);
  }

  return accepted(document);
}

/**
 * Só os números e as letras de `A` a `Z`, em maiúsculas, para a máscara do
 * campo enquanto o CNPJ é digitado. Não valida: quem valida é `normalizeCnpj`.
 */
export function toCnpjCharacters(value) {
  return String(value ?? "")
    .replace(/[^0-9A-Za-z]/g, "")
    .replace(/[a-z]/g, (letter) => letter.toUpperCase());
}

/** CEP com 8 dígitos, sem máscara. A existência do CEP não é verificada. */
export function normalizePostalCode(value) {
  if (typeof value !== "string") return refused(REASON_INVALID_FORMAT);

  const postalCode = stripMask(value);

  return POSTAL_CODE_PATTERN.test(postalCode) ? accepted(postalCode) : refused(REASON_INVALID_FORMAT);
}

/**
 * Telefone com DDD, sem máscara e sem o código do país: fixo com 10 dígitos ou
 * celular com 11, o terceiro igual a `9`. O `+55` só é reconhecido com o `+`.
 */
export function normalizePhone(value) {
  if (typeof value !== "string") return refused(REASON_INVALID_FORMAT);

  let phone = value.trim();
  if (phone.startsWith("+")) {
    if (!phone.startsWith(COUNTRY_CODE)) return refused(REASON_INVALID_FORMAT);
    phone = phone.slice(COUNTRY_CODE.length);
  }

  phone = stripMask(phone);
  if (!PHONE_PATTERN.test(phone)) return refused(REASON_INVALID_FORMAT);
  if (!AREA_CODES.has(phone.slice(0, 2))) return refused(REASON_INVALID_AREA_CODE);

  return accepted(phone);
}

function stripMask(value) {
  return value.trim().replace(MASK, "");
}

function checkDigit(values, weights) {
  const remainder = values.reduce((total, value, index) => total + value * weights[index], 0) % 11;

  return remainder < 2 ? 0 : 11 - remainder;
}
