// Regras de interface do autocadastro (FEAT-USER-013 e seção 8 da
// Especificação de UX/UI — Usuários). O servidor valida de novo; aqui só se
// evita enviar o que seria recusado e se traduzem as respostas.

import {
  isValidCpf,
  isValidPhone,
  isValidPostalCode,
  onlyDigits,
} from "@/services/users/user-input";
import { FILE_MAX_SIZE_BYTES } from "@/services/files/file-rules";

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
  // Estado e Cidade separados, como no USR 17.08 (SPEC-017, T080).
  state: "",
  city: "",
  street: "",
  number: "",
  district: "",
  complement: "",
});

/** "Etapa X de 4 · cerca de 3 min" (USR 17.01; seção 4.3 da especificação de UX/UI). */
export function formatRegistrationProgress(stepIndex) {
  return `Etapa ${stepIndex + 1} de ${REGISTRATION_STEPS.length} · cerca de 3 min`;
}

/** Título e subtítulo de cada etapa (USR 17.01, 17.07, 17.12 e 17.17). */
export const STEP_HEADINGS = Object.freeze({
  [STEP.DATA]: Object.freeze({
    title: "Seus dados pessoais",
    description: "Seus dados são protegidos e usados só para o seu acesso.",
  }),
  [STEP.ADDRESS]: Object.freeze({
    title: "Seu endereço",
    description: "Digite o CEP e preenchemos o endereço para você.",
  }),
  [STEP.PHOTO]: Object.freeze({
    title: "Sua foto de perfil",
    description: "Adicione uma foto para a equipe te reconhecer. É opcional.",
  }),
  [STEP.REVIEW]: Object.freeze({
    title: "Confira seus dados",
    description: "Confira tudo antes de criar a conta.",
  }),
});

/** Rótulo do botão principal da barra fixa (USR 17.01, 17.08, 17.12 e 17.17). */
export const NEXT_LABELS = Object.freeze({
  [STEP.DATA]: "Continuar: Endereço",
  [STEP.ADDRESS]: "Continuar: Perfil",
  [STEP.PHOTO]: "Continuar: Revisão",
  [STEP.REVIEW]: "Criar conta",
});

// As 27 UFs, para a lista "Estado" do USR 17.08.
const STATE_NAMES = Object.freeze([
  ["AC", "Acre"],
  ["AL", "Alagoas"],
  ["AP", "Amapá"],
  ["AM", "Amazonas"],
  ["BA", "Bahia"],
  ["CE", "Ceará"],
  ["DF", "Distrito Federal"],
  ["ES", "Espírito Santo"],
  ["GO", "Goiás"],
  ["MA", "Maranhão"],
  ["MT", "Mato Grosso"],
  ["MS", "Mato Grosso do Sul"],
  ["MG", "Minas Gerais"],
  ["PA", "Pará"],
  ["PB", "Paraíba"],
  ["PR", "Paraná"],
  ["PE", "Pernambuco"],
  ["PI", "Piauí"],
  ["RJ", "Rio de Janeiro"],
  ["RN", "Rio Grande do Norte"],
  ["RS", "Rio Grande do Sul"],
  ["RO", "Rondônia"],
  ["RR", "Roraima"],
  ["SC", "Santa Catarina"],
  ["SP", "São Paulo"],
  ["SE", "Sergipe"],
  ["TO", "Tocantins"],
]);

export const STATE_OPTIONS = Object.freeze(
  STATE_NAMES.map(([value, name]) => Object.freeze({ label: `${value} — ${name}`, value })),
);

/** "PR — Paraná" para a sigla; a própria sigla se não for conhecida. */
export function describeState(state) {
  return STATE_OPTIONS.find((option) => option.value === state)?.label ?? state ?? "";
}

/** O limite do contrato de Arquivos (ADR-015), o mesmo que o servidor aplica. */
export const PHOTO_MAX_BYTES = FILE_MAX_SIZE_BYTES;

export const MESSAGES = Object.freeze({
  REQUIRED: "Campo obrigatório.",
  FIRST_NAME: "Informe seu nome.",
  LAST_NAME: "Informe seu sobrenome.",
  PHONE: "Informe um telefone com DDD.",
  CPF: "Informe um CPF válido.",
  CPF_IN_USE: "Este CPF já tem uma conta na rede.",
  // DEC-062 q1.
  POSTAL_CODE_INVALID: "Confira o CEP: são 8 números.",
  POSTAL_CODE_FOUND: "Endereço encontrado.",
  POSTAL_CODE_LOADING: "Buscando o endereço…",
  POSTAL_CODE_NOT_FOUND: "CEP não encontrado. Preencha o endereço abaixo.",
  // USR 17.10: o próprio Serviço de Usuários não respondeu (D7 do plano).
  POSTAL_CODE_UNAVAILABLE: "Não foi possível buscar o endereço agora. Preencha abaixo.",
  // USR 17.22 (FR-015). Só aparecem depois do merge do ADR-057.
  CPF_ATTEMPTS_TITLE: "Muitas tentativas com CPF já cadastrado",
  CPF_ATTEMPTS_DESCRIPTION: "Tente de novo amanhã ou fale com o RH.",
  // USR 17.06.
  REJECTED_TITLE: "A conta não foi criada",
  REJECTED_DESCRIPTION: "Corrija os campos destacados para criar a conta.",
  // USR 17.19.
  SUBMIT_FAILED_TITLE: "Não foi possível criar sua conta",
  SUBMIT_FAILED_DESCRIPTION: "Confira sua internet e tente novamente. O que você preencheu continua aqui.",
  PHOTO_TOO_LARGE: "O arquivo tem mais de 10 MB. Escolha outra foto.",
  // Tipo fora do ADR-015: nenhum frame desenha o texto (q3 do pedido à UX/UI no
  // PR da SPEC-017). Até a resposta, vale a orientação dos frames USR 17.12 a 17.16.
  PHOTO_UNSUPPORTED_TYPE: "JPEG, PNG, WebP ou HEIC, até 10 MB.",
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

/** Campos de cada etapa com validação, para manter os erros das outras ao avançar. */
export const STEP_FIELDS = Object.freeze({
  [STEP.DATA]: Object.freeze(["firstName", "lastName", "cpf", "phone"]),
  [STEP.ADDRESS]: Object.freeze(["postalCode", "state", "city", "street", "district"]),
});

/** Erros da etapa Dados (USR 17.03 e 17.04). */
export function validateDataStep(values) {
  const errors = {};

  if (!values.firstName.trim()) errors.firstName = MESSAGES.FIRST_NAME;
  if (!values.lastName.trim()) errors.lastName = MESSAGES.LAST_NAME;
  if (!isValidPhone(values.phone)) errors.phone = MESSAGES.PHONE;
  if (!isValidCpf(values.cpf)) errors.cpf = MESSAGES.CPF;

  return errors;
}

/** Erros da etapa Endereço. Número e complemento são opcionais. */
export function validateAddressStep(values) {
  const errors = {};

  if (!isValidPostalCode(values.postalCode)) errors.postalCode = MESSAGES.POSTAL_CODE_INVALID;
  if (!STATE_OPTIONS.some((option) => option.value === values.state)) errors.state = MESSAGES.REQUIRED;
  if (!values.city.trim()) errors.city = MESSAGES.REQUIRED;
  if (!values.street.trim()) errors.street = MESSAGES.REQUIRED;
  if (!values.district.trim()) errors.district = MESSAGES.REQUIRED;

  return errors;
}

/** Corpo do `completeMyRegistration`. */
export function toRegistrationInput(values, photoFileId) {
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
      city: values.city.trim(),
      state: values.state,
      ...(number ? { number } : {}),
      ...(complement ? { complement } : {}),
    },
    ...(photoFileId ? { photoFileId } : {}),
  };
}

// `details.field` e `details.fields` do contrato → campo e etapa do formulário.
const FIELD_STEPS = Object.freeze({
  firstName: ["firstName", STEP.DATA],
  lastName: ["lastName", STEP.DATA],
  cpf: ["cpf", STEP.DATA],
  phone: ["phone", STEP.DATA],
  "address.postalCode": ["postalCode", STEP.ADDRESS],
  "address.street": ["street", STEP.ADDRESS],
  "address.district": ["district", STEP.ADDRESS],
  "address.city": ["city", STEP.ADDRESS],
  "address.state": ["state", STEP.ADDRESS],
  // Foto recusada na verificação: volta à etapa Perfil no estado do USR 17.16 (D2).
  photoFileId: ["photoFileId", STEP.PHOTO],
});

const FIELD_MESSAGES = Object.freeze({
  firstName: MESSAGES.FIRST_NAME,
  lastName: MESSAGES.LAST_NAME,
  cpf: MESSAGES.CPF,
  phone: MESSAGES.PHONE,
  postalCode: MESSAGES.POSTAL_CODE_INVALID,
});

export const REGISTRATION_FEEDBACK = Object.freeze({
  FIELD: "field",
  UNAVAILABLE: "unavailable",
  ALREADY_ACTIVE: "already-active",
  CPF_ATTEMPTS: "cpf-attempts",
});

/**
 * Como a tela reage a uma recusa do `completeMyRegistration` (seção 8.3 e
 * `plan.md`, tabela de respostas):
 *
 * - `field`: marca os campos recusados (`errors`), vai à etapa do primeiro
 *   (`step`) e, com campos em mais de uma etapa, mostra o aviso do USR 17.06
 *   (`showNotice`);
 * - `unavailable`: alerta do USR 17.19 na Revisão, com "Tentar novamente";
 * - `already-active`: `USER_INVALID_STATE`, o app segue para as funções;
 * - `cpf-attempts`: `USER_CPF_ATTEMPTS_EXCEEDED`, aviso do USR 17.22 na etapa
 *   Dados (FR-015, ADR-057). Outro 429, como o do gateway, é `unavailable`.
 *
 * O CPF em uso não traz mais o link "Já tenho conta — Entrar" (DEC-074 q1).
 */
export function getRegistrationErrorFeedback(error) {
  if (error?.code === "USER_CPF_ATTEMPTS_EXCEEDED") {
    return { type: REGISTRATION_FEEDBACK.CPF_ATTEMPTS, step: STEP.DATA };
  }

  if (error?.code === "USER_CPF_ALREADY_IN_USE") {
    return {
      type: REGISTRATION_FEEDBACK.FIELD,
      errors: { cpf: MESSAGES.CPF_IN_USE },
      step: STEP.DATA,
      showNotice: false,
    };
  }

  if (error?.code === "USER_INVALID_STATE") return { type: REGISTRATION_FEEDBACK.ALREADY_ACTIVE };

  if (error?.code === "VALIDATION_ERROR") {
    // `fields` traz todos os recusados; sem ele, vale só `field` (D3 do plano).
    const paths = Array.isArray(error.details?.fields) && error.details.fields.length > 0
      ? error.details.fields
      : [error.details?.field];
    const known = paths.map((path) => FIELD_STEPS[path]).filter(Boolean);

    if (known.length > 0) {
      const steps = new Set(known.map(([, step]) => step));

      return {
        type: REGISTRATION_FEEDBACK.FIELD,
        // A foto não tem mensagem de campo: a etapa Perfil mostra o estado recusado.
        errors: Object.fromEntries(
          known
            .filter(([field]) => field !== "photoFileId")
            .map(([field]) => [field, FIELD_MESSAGES[field] ?? MESSAGES.REQUIRED]),
        ),
        step: Math.min(...steps),
        showNotice: steps.size > 1,
        photoRejected: known.some(([field]) => field === "photoFileId"),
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
