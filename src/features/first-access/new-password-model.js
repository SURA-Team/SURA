// Regras de interface da troca obrigatória da senha temporária (FEAT-AUTH-009).
// Textos da seção 9 de "Conteúdo e Mensagens — Recuperação e Política de
// Senha" (docs-sura), com a política da TASK-AUTH-020.

import {
  PASSWORD_TOO_LONG_MESSAGE,
  isPasswordTooLong,
  validateNewPassword,
} from "@/features/auth/password-policy";

export const NEW_PASSWORD_MESSAGES = Object.freeze({
  REQUIRED: "Digite a nova senha.",
  // `RN-AUTH-40`: nova senha igual à temporária.
  SAME_AS_TEMPORARY: "Escolha uma senha diferente da senha temporária.",
  // Proposto: o acervo não define o texto da confirmação divergente.
  MISMATCH: "As senhas não são iguais.",
  CONFIRMATION_REQUIRED: "Digite a senha de novo para confirmar.",
});

/**
 * Erros antes do envio. A composição não vira mensagem de campo: os
 * requisitos que faltam já aparecem abaixo dele (`PasswordRequirements`), e o
 * envio fica bloqueado até cumpri-los.
 */
export function validateNewPasswordForm({ newPassword, confirmation }) {
  const errors = {};
  const { canSubmit } = validateNewPassword(newPassword);

  if (!newPassword) errors.newPassword = NEW_PASSWORD_MESSAGES.REQUIRED;
  else if (isPasswordTooLong(newPassword)) errors.newPassword = PASSWORD_TOO_LONG_MESSAGE;
  else if (!canSubmit) errors.composition = true;

  if (!confirmation) errors.confirmation = NEW_PASSWORD_MESSAGES.CONFIRMATION_REQUIRED;
  else if (isPasswordTooLong(confirmation)) errors.confirmation = PASSWORD_TOO_LONG_MESSAGE;
  else if (newPassword && confirmation !== newPassword) {
    errors.confirmation = NEW_PASSWORD_MESSAGES.MISMATCH;
  }

  return errors;
}

export const NEW_PASSWORD_FEEDBACK = Object.freeze({
  FIELD: "field",
  SESSION_ENDED: "session-ended",
  UNAVAILABLE: "unavailable",
});

/**
 * Como a tela reage a uma recusa do `changePassword`.
 *
 * O formulário só envia senha que cumpre a política, então um
 * `VALIDATION_ERROR` em `newPassword` é a senha igual à temporária
 * (`RN-AUTH-40`). `AUTH_ACCESS_TOKEN_FAILED` encerra a sessão restrita: a
 * pessoa volta ao login.
 */
export function getNewPasswordErrorFeedback(error) {
  if (error?.code === "VALIDATION_ERROR" && error.details?.field === "newPassword") {
    return { type: NEW_PASSWORD_FEEDBACK.FIELD, message: NEW_PASSWORD_MESSAGES.SAME_AS_TEMPORARY };
  }

  if (error?.code === "AUTH_ACCESS_TOKEN_FAILED") {
    return {
      type: NEW_PASSWORD_FEEDBACK.SESSION_ENDED,
      // Proposto: mesma orientação da retomada que não pode ser concluída.
      title: "Entre novamente",
      description: "Entre com seu e-mail e sua senha para continuar.",
      actionLabel: "Ir para o login",
    };
  }

  return {
    type: NEW_PASSWORD_FEEDBACK.UNAVAILABLE,
    // Proposto, no padrão das falhas de envio da spec de Usuários.
    title: "Não foi possível criar a senha",
    description: "Verifique sua conexão e tente novamente.",
    actionLabel: "Fechar",
  };
}
