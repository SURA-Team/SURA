// Regras de entrada do convite e do autocadastro que o mock (como o servidor)
// e os formulários aplicam da mesma forma. Só importa o módulo folha das
// regras de formato da SPEC-021.

import { normalizePhone, normalizePostalCode } from "../validation/brazilian-formats";

export const MIN_ADMISSION_DATE = "2000-01-01";

export const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

/** Espaços das pontas removidos e minúsculas, como o contrato normaliza. */
export function normalizeEmail(value) {
  return String(value ?? "").trim().toLowerCase();
}

export function onlyDigits(value) {
  return String(value ?? "").replace(/\D/g, "");
}

/**
 * CPF com 11 dígitos, dígitos verificadores válidos e sem todos os números
 * iguais, como `completeMyRegistration` exige.
 */
export function isValidCpf(value) {
  const digits = onlyDigits(value);
  if (digits.length !== 11 || /^(\d)\1{10}$/.test(digits)) return false;

  const checkDigit = (length) => {
    const sum = [...digits.slice(0, length)].reduce(
      (total, digit, index) => total + Number(digit) * (length + 1 - index),
      0,
    );
    const rest = (sum * 10) % 11;

    return rest === 10 ? 0 : rest;
  };

  return checkDigit(9) === Number(digits[9]) && checkDigit(10) === Number(digits[10]);
}

/**
 * Telefone com DDD da lista da Anatel: fixo com 10 dígitos ou celular com 11,
 * o terceiro igual a 9; aceita máscara e `+55` (SPEC-021).
 */
export function isValidPhone(value) {
  return normalizePhone(String(value ?? "")).ok;
}

/** CEP com 8 dígitos, com ou sem máscara (SPEC-021). */
export function isValidPostalCode(value) {
  return normalizePostalCode(String(value ?? "")).ok;
}

/** Data local de hoje, `AAAA-MM-DD`. */
export function todayIsoDate(now = new Date()) {
  const pad = (value) => String(value).padStart(2, "0");

  return `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
}
