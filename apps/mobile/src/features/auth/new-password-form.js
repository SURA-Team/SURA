// Formulário de nova senha (frame AUTH 03.3), compartilhado pela redefinição
// de senha (TASK-AUTH-033) e pela troca obrigatória do primeiro acesso
// (FEAT-AUTH-009). A política vem de `password-policy.js` (TASK-AUTH-020).

import {
  PASSWORD_TOO_LONG_MESSAGE,
  isPasswordTooLong,
  validateNewPassword,
} from "@/features/auth/password-policy";

export const NEW_PASSWORD_FORM_MESSAGES = Object.freeze({
  REQUIRED: "Digite a nova senha.",
  // Proposto: o acervo não define o texto da confirmação divergente.
  MISMATCH: "As senhas não são iguais.",
  CONFIRMATION_REQUIRED: "Digite a senha de novo para confirmar.",
});

/**
 * Erros antes do envio. A composição não vira mensagem de campo: os
 * requisitos que faltam já aparecem abaixo dele (`PasswordRequirements`), e o
 * envio fica bloqueado até cumpri-los. Acima de 72 bytes em UTF-8, a nova
 * senha e a confirmação são recusadas sem truncagem.
 */
export function validateNewPasswordForm({ newPassword, confirmation }) {
  const errors = {};
  const { canSubmit } = validateNewPassword(newPassword);

  if (!newPassword) errors.newPassword = NEW_PASSWORD_FORM_MESSAGES.REQUIRED;
  else if (isPasswordTooLong(newPassword)) errors.newPassword = PASSWORD_TOO_LONG_MESSAGE;
  else if (!canSubmit) errors.composition = true;

  if (!confirmation) errors.confirmation = NEW_PASSWORD_FORM_MESSAGES.CONFIRMATION_REQUIRED;
  else if (isPasswordTooLong(confirmation)) errors.confirmation = PASSWORD_TOO_LONG_MESSAGE;
  else if (newPassword && confirmation !== newPassword) {
    errors.confirmation = NEW_PASSWORD_FORM_MESSAGES.MISMATCH;
  }

  return errors;
}
