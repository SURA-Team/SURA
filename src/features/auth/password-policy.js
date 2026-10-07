// Política de senha na interface (TASK-AUTH-020), conforme o ADR-006:
// - toda entrada de senha (login, cadastro, alteração e redefinição) tem no
//   máximo 72 bytes em UTF-8, sem truncagem;
// - a composição (8 caracteres e quatro classes) vale só para a senha criada,
//   a nova senha da alteração e a nova senha da redefinição.
//
// É conveniência para o usuário: a validação do servidor (TASK-AUTH-017)
// continua sendo a fonte de verdade. As mensagens vêm do documento
// "Conteúdo e Mensagens — Recuperação e Política de Senha" do docs-sura e nunca
// repetem o valor digitado.

export const PASSWORD_MAX_BYTES = 72;
export const PASSWORD_MIN_LENGTH = 8;

export const PASSWORD_TOO_LONG_MESSAGE = "Sua senha é muito longa.";

export const PASSWORD_REQUIREMENTS = Object.freeze([
  Object.freeze({
    id: "minLength",
    message: "Use 8 caracteres ou mais.",
    isMet: (value) => [...value].length >= PASSWORD_MIN_LENGTH,
  }),
  Object.freeze({
    id: "uppercase",
    message: "Inclua uma letra maiúscula.",
    isMet: (value) => /\p{Lu}/u.test(value),
  }),
  Object.freeze({
    id: "lowercase",
    message: "Inclua uma letra minúscula.",
    isMet: (value) => /\p{Ll}/u.test(value),
  }),
  Object.freeze({
    id: "number",
    message: "Inclua um número.",
    // Dígito decimal, como o `isdigit()` do servidor (TASK-AUTH-017): frações
    // e algarismos romanos, como ½ e Ⅳ, não contam como número.
    isMet: (value) => /\p{Nd}/u.test(value),
  }),
  Object.freeze({
    id: "symbol",
    message: "Inclua um símbolo.",
    // Qualquer caractere que não seja letra, número ou espaço.
    isMet: (value) => /[^\p{L}\p{N}\s]/u.test(value),
  }),
]);

// Tamanho em bytes da codificação UTF-8, calculado por ponto de código. Um
// surrogate isolado conta 3 bytes, como o caractere de substituição que o
// `TextEncoder` produziria.
export function getUtf8ByteLength(value) {
  let bytes = 0;

  for (const character of String(value ?? "")) {
    const codePoint = character.codePointAt(0);

    if (codePoint <= 0x7f) bytes += 1;
    else if (codePoint <= 0x7ff) bytes += 2;
    else if (codePoint <= 0xffff) bytes += 3;
    else bytes += 4;
  }

  return bytes;
}

export function isPasswordTooLong(value) {
  return getUtf8ByteLength(value) > PASSWORD_MAX_BYTES;
}

// Requisitos de composição ainda não atendidos, na ordem de exibição.
export function getMissingPasswordRequirements(value) {
  const password = String(value ?? "");

  return PASSWORD_REQUIREMENTS.filter(
    (requirement) => !requirement.isMet(password),
  ).map(({ id, message }) => ({ id, message }));
}

// Senha digitada no login: só o limite de bytes. A composição da credencial
// existente não é reavaliada.
export function validateLoginPassword(value) {
  return isPasswordTooLong(value) ? PASSWORD_TOO_LONG_MESSAGE : null;
}

// Senha criada no cadastro ou nova senha na alteração e na redefinição.
export function validateNewPassword(value) {
  const tooLong = isPasswordTooLong(value);
  const missingRequirements = getMissingPasswordRequirements(value);

  return {
    tooLong,
    missingRequirements,
    canSubmit: !tooLong && missingRequirements.length === 0,
  };
}
