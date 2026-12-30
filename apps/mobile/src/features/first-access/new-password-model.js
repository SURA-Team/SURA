// Regras de interface da troca obrigatória da senha temporária (FEAT-AUTH-009).
// Textos da seção 9 de "Conteúdo e Mensagens — Recuperação e Política de
// Senha" (docs-sura). O formulário é o mesmo da redefinição de senha
// (`features/auth/new-password-form.js`).

import { NEW_PASSWORD_FORM_MESSAGES } from "@/features/auth/new-password-form";

export { validateNewPasswordForm } from "@/features/auth/new-password-form";

export const NEW_PASSWORD_MESSAGES = Object.freeze({
  ...NEW_PASSWORD_FORM_MESSAGES,
  // `RN-AUTH-40`: nova senha igual à temporária.
  SAME_AS_TEMPORARY: "Escolha uma senha diferente da senha temporária.",
});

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
      // Proposto: texto só deste pop-up. A volta ao login na retomada não tem aviso.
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
