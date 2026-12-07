// Regras de interface do autocadastro (FEAT-USER-013 e seção 8 da
// Especificação de UX/UI — Usuários). O servidor valida de novo; aqui só se
// evita enviar o que seria recusado e se traduzem as respostas.

import {
  isValidCpf,
  isValidPhone,
  isValidPostalCode,
  onlyDigits,
} from "@/services/users/user-input";

export const REGISTRATION_STEPS = Object.freeze([
  { key: "data", label: "Dados" },
  { key: "address", label: "Endereço" },
  { key: "photo", label: "Perfil" },
  { key: "review", label: "Revisão" },
]);

export const STEP = Object.freeze({ DATA: 0, ADDRESS: 1, PHOTO: 2, REVIEW: 3 });

export const EMPTY_REGISTRATION = Object.freeze({
  firstName: "",
  lastName: "",
  phone: "",
  cpf: "",
  postalCode: "",
  street: "",
  district: "",
  // "Cidade / UF" é um campo só (decisão de 2026-10-09, seção 8.1).
  cityState: "",
  number: "",
  complement: "",
});

export const PHOTO_MAX_BYTES = 10 * 1024 * 1024;

export const MESSAGES = Object.freeze({
  REQUIRED: "Campo obrigatório.",
  PHONE: "Informe um telefone com DDD.",
  CPF: "Informe um CPF válido.",
  CPF_IN_USE: "Este CPF já tem uma conta na rede.",
  POSTAL_CODE_INVALID: "CEP inválido. Confira os números digitados.",
  POSTAL_CODE_NOT_FOUND: "CEP não encontrado. Preencha o endereço abaixo.",
  // Proposto: a separação de "Cidade / UF" ainda é pendência da spec.
  CITY_STATE: "Informe a cidade e a UF, como Curitiba / PR.",
  PHOTO_TOO_LARGE: "O arquivo tem mais de 10 MB. Escolha outra foto.",
  // Mesmo texto do `ImagePickerField`.
  PHOTO_PERMISSION_DENIED:
    "Permita o acesso às fotos nas configurações do aparelho para escolher a imagem.",
});

/**
 * `(12) 34567-8901` enquanto a pessoa digita. Aceita o prefixo +55; sem o
 * "+", o "55" é DDD (SPEC-021, US2, cenário 3).
 */
export function maskPhone(text) {
  const trimmed = String(text ?? "").trim();
  let digits = onlyDigits(trimmed);

  if (trimmed.startsWith("+")) {
    // Mantém "+", "+5" e "+55" enquanto a pessoa digita o código do país.
    if ("55".startsWith(digits)) return `+${digits}`;
    if (digits.startsWith("55")) digits = digits.slice(2);
  }

  digits = digits.slice(0, 11);
  if (digits.length <= 2) return digits ? `(${digits}` : "";

  const ddd = digits.slice(0, 2);
  const rest = digits.slice(2);
  const split = rest.length > 8 ? 5 : 4;

  return rest.length > split
    ? `(${ddd}) ${rest.slice(0, split)}-${rest.slice(split)}`
    : `(${ddd}) ${rest}`;
}

/** `000.000.000-00` enquanto a pessoa digita. */
export function maskCpf(text) {
  const digits = onlyDigits(text).slice(0, 11);

  return [digits.slice(0, 3), digits.slice(3, 6), digits.slice(6, 9)]
    .filter(Boolean)
    .join(".")
    .concat(digits.length > 9 ? `-${digits.slice(9)}` : "");
}

/** `00000-000` enquanto a pessoa digita. */
export function maskPostalCode(text) {
  const digits = onlyDigits(text).slice(0, 8);

  return digits.length > 5 ? `${digits.slice(0, 5)}-${digits.slice(5)}` : digits;
}

/** Se o CEP tem o formato válido (8 dígitos) e pode ser consultado (SPEC-021). */
export function isPostalCodeComplete(value) {
  return isValidPostalCode(value);
}

/**
 * "Curitiba / PR" → `{ city, state }`. Aceita barra ou hífen antes da UF.
 * `null` quando não dá para separar.
 */
export function splitCityState(value) {
  const match = /^(.+?)\s*[/-]\s*([A-Za-z]{2})\s*$/.exec(String(value ?? "").trim());
  if (!match) return null;

  return { city: match[1].trim(), state: match[2].toUpperCase() };
}

export function joinCityState({ city, state } = {}) {
  return city && state ? `${city} / ${state}` : "";
}

/** Erros da etapa Dados (USR 03.13). */
export function validateDataStep(values) {
  const errors = {};

  if (!values.firstName.trim()) errors.firstName = MESSAGES.REQUIRED;
  if (!values.lastName.trim()) errors.lastName = MESSAGES.REQUIRED;
  if (!isValidPhone(values.phone)) errors.phone = MESSAGES.PHONE;
  if (!isValidCpf(values.cpf)) errors.cpf = MESSAGES.CPF;

  return errors;
}

/** Erros da etapa Endereço. Número e complemento são opcionais. */
export function validateAddressStep(values) {
  const errors = {};

  if (!isValidPostalCode(values.postalCode)) errors.postalCode = MESSAGES.POSTAL_CODE_INVALID;
  if (!values.street.trim()) errors.street = MESSAGES.REQUIRED;
  if (!values.district.trim()) errors.district = MESSAGES.REQUIRED;
  if (!splitCityState(values.cityState)) errors.cityState = MESSAGES.CITY_STATE;

  return errors;
}

/** Corpo do `completeMyRegistration`. */
export function toRegistrationInput(values, photoFileId) {
  const { city, state } = splitCityState(values.cityState) ?? {};
  const number = values.number.trim();
  const complement = values.complement.trim();

  return {
    firstName: values.firstName.trim(),
    lastName: values.lastName.trim(),
    cpf: onlyDigits(values.cpf),
    phone: `+55${onlyDigits(values.phone)}`,
    address: {
      postalCode: onlyDigits(values.postalCode),
      street: values.street.trim(),
      district: values.district.trim(),
      city,
      state,
      ...(number ? { number } : {}),
      ...(complement ? { complement } : {}),
    },
    ...(photoFileId ? { photoFileId } : {}),
  };
}

// `details.field` do contrato → campo e etapa do formulário.
const FIELD_STEPS = Object.freeze({
  firstName: ["firstName", STEP.DATA],
  lastName: ["lastName", STEP.DATA],
  cpf: ["cpf", STEP.DATA],
  phone: ["phone", STEP.DATA],
  "address.postalCode": ["postalCode", STEP.ADDRESS],
  "address.street": ["street", STEP.ADDRESS],
  "address.district": ["district", STEP.ADDRESS],
  "address.city": ["cityState", STEP.ADDRESS],
  "address.state": ["cityState", STEP.ADDRESS],
});

const FIELD_MESSAGES = Object.freeze({
  cpf: MESSAGES.CPF,
  phone: MESSAGES.PHONE,
  postalCode: MESSAGES.POSTAL_CODE_INVALID,
  cityState: MESSAGES.CITY_STATE,
});

export const REGISTRATION_FEEDBACK = Object.freeze({
  FIELD: "field",
  UNAVAILABLE: "unavailable",
  ALREADY_ACTIVE: "already-active",
});

/**
 * Como a tela reage a uma recusa do `completeMyRegistration` (seção 8.3):
 *
 * - `field`: volta à etapa do campo recusado e o indica;
 * - `unavailable`: alerta "Não foi possível criar sua conta" na Revisão, com
 *   "Tentar novamente";
 * - `already-active`: `USER_INVALID_STATE`, o app segue para as funções.
 */
export function getRegistrationErrorFeedback(error) {
  if (error?.code === "USER_CPF_ALREADY_IN_USE") {
    return {
      type: REGISTRATION_FEEDBACK.FIELD,
      field: "cpf",
      step: STEP.DATA,
      message: MESSAGES.CPF_IN_USE,
      showSignInLink: true,
    };
  }

  if (error?.code === "USER_INVALID_STATE") return { type: REGISTRATION_FEEDBACK.ALREADY_ACTIVE };

  if (error?.code === "VALIDATION_ERROR") {
    const [field, step] = FIELD_STEPS[error.details?.field] ?? [];

    if (field) {
      return {
        type: REGISTRATION_FEEDBACK.FIELD,
        field,
        step,
        message: FIELD_MESSAGES[field] ?? MESSAGES.REQUIRED,
      };
    }
  }

  return { type: REGISTRATION_FEEDBACK.UNAVAILABLE };
}

/** "marina.jpg · 1,8 MB" (USR 03.6). */
export function describePhotoFile(photo) {
  if (!photo) return "";

  const name = photo.fileName || "Foto escolhida";
  if (!photo.fileSize) return name;

  // Sem `toLocaleString`: o Hermes nem sempre traz os dados de localidade.
  const megabytes = (photo.fileSize / (1024 * 1024)).toFixed(1).replace(".", ",");

  return `${name} · ${megabytes} MB`;
}
