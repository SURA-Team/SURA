// Regras de interface da redefinição de senha em três etapas (TASK-AUTH-033,
// ADR-014): pedido do código (AUTH 03.1), verificação do código (AUTH 03.2) e
// nova senha (AUTH 03.3).
//
// Os textos das seções 3.2 e 3.3 de "Conteúdo e Mensagens — Recuperação e
// Política de Senha" (docs-sura) estão marcados como definidos. Os demais estão
// marcados como "Proposto": o acervo ainda não os define (pendências da
// TASK-AUTH-033). Nenhuma mensagem repete o e-mail, o código, a senha ou o
// `resetToken`, nem interpola o texto recebido do backend (seção 7).

export const RESET_CODE_LENGTH = 6;

// Intervalo mínimo entre dois pedidos de código (ADR-014).
export const RESEND_INTERVAL_SECONDS = 60;

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

export const PASSWORD_RESET_MESSAGES = Object.freeze({
  // Definidos: seção 3.2.
  REQUEST_SENT_TITLE: "Confira seu e-mail",
  REQUEST_SENT_DESCRIPTION: "Se esse e-mail estiver cadastrado, enviaremos um código de 6 dígitos.",
  REQUEST_SENT_ACTION: "Digitar código",
  // Definido: seção 3.3.
  RESEND_SENT: "Se esse e-mail estiver cadastrado, enviaremos um novo código.",

  EMAIL_REQUIRED: "Digite seu e-mail.",
  EMAIL_INVALID: "Digite um e-mail válido.",
  // Proposto.
  CODE_INCOMPLETE: "Digite os 6 dígitos do código.",
});

/** Só os dígitos do que foi digitado ou colado, até seis. */
export function sanitizeResetCode(value) {
  return String(value ?? "")
    .replace(/\D/g, "")
    .slice(0, RESET_CODE_LENGTH);
}

export function isValidResetCode(value) {
  return /^[0-9]{6}$/.test(String(value ?? ""));
}

export function validateRecoveryEmail(value) {
  const email = String(value ?? "").trim();

  if (!email) return PASSWORD_RESET_MESSAGES.EMAIL_REQUIRED;
  if (!EMAIL_PATTERN.test(email)) return PASSWORD_RESET_MESSAGES.EMAIL_INVALID;
  return null;
}

/**
 * Segundos que faltam para liberar o reenvio, a partir do último pedido aceito.
 * Um `now` anterior ao pedido, ainda não atualizado pela contagem, vale como o
 * próprio instante do pedido.
 */
export function getResendSecondsLeft(lastSentAt, now = Date.now()) {
  if (!lastSentAt) return 0;

  const elapsedSeconds = Math.floor(Math.max(0, now - lastSentAt) / 1000);
  return Math.max(0, RESEND_INTERVAL_SECONDS - elapsedSeconds);
}

/** "0:42", para o contador do reenvio. */
export function formatCountdown(seconds) {
  const minutes = Math.floor(seconds / 60);
  return `${minutes}:${String(seconds % 60).padStart(2, "0")}`;
}

/**
 * Como a tela reage a uma recusa:
 *
 * - `FIELD`: mensagem no campo, a pessoa continua na mesma etapa;
 * - `DIALOG`: pop-up, e a pessoa continua na mesma etapa;
 * - `RESTART`: pop-up cuja ação volta ao pedido do código (AUTH 03.1), com o
 *   e-mail preenchido. Nenhuma recusa deixa a pessoa presa numa etapa.
 */
export const PASSWORD_RESET_FEEDBACK = Object.freeze({
  FIELD: "field",
  DIALOG: "dialog",
  RESTART: "restart",
});

// Proposto: excesso de pedidos à rota (HTTP 429, ADR-009).
const RATE_LIMITED = Object.freeze({
  type: PASSWORD_RESET_FEEDBACK.DIALOG,
  title: "Muitas tentativas",
  description: "Aguarde alguns minutos e tente novamente.",
  actionLabel: "Fechar",
});

function unavailable(title) {
  // Proposto, no padrão das falhas de envio já usadas no app.
  return {
    type: PASSWORD_RESET_FEEDBACK.DIALOG,
    title,
    description: "Verifique sua conexão e tente novamente.",
    actionLabel: "Fechar",
  };
}

function restart(title, description) {
  return {
    type: PASSWORD_RESET_FEEDBACK.RESTART,
    title,
    description,
    actionLabel: "Pedir novo código",
  };
}

/** Recusa do `forgotPassword`, no pedido e no reenvio do código. */
export function getForgotPasswordErrorFeedback(error) {
  if (error?.code === "VALIDATION_ERROR") {
    return { type: PASSWORD_RESET_FEEDBACK.FIELD, message: PASSWORD_RESET_MESSAGES.EMAIL_INVALID };
  }

  if (error?.status === 429) return RATE_LIMITED;

  return {
    type: PASSWORD_RESET_FEEDBACK.DIALOG,
    title: "Não foi possível enviar",
    description: "Houve um problema ao enviar seu pedido. Tente novamente em alguns instantes.",
    actionLabel: "Fechar",
  };
}

/**
 * Recusa do `verifyPasswordCode`. Código errado, vencido ou já usado fica no
 * campo, e o reenvio continua à mão; com as tentativas esgotadas, o código
 * deixa de valer e a pessoa volta ao pedido. Todos os textos são propostos.
 */
export function getVerifyCodeErrorFeedback(error) {
  switch (error?.code) {
    case "PASSWORD_CODE_INVALID":
    case "VALIDATION_ERROR":
      return {
        type: PASSWORD_RESET_FEEDBACK.FIELD,
        message: "Código incorreto. Confira o e-mail e digite de novo.",
      };
    case "PASSWORD_CODE_EXPIRED":
      return {
        type: PASSWORD_RESET_FEEDBACK.FIELD,
        message: "Este código expirou. Peça um novo código.",
      };
    case "PASSWORD_CODE_ALREADY_USED":
      return {
        type: PASSWORD_RESET_FEEDBACK.FIELD,
        message: "Este código não vale mais. Peça um novo código.",
      };
    case "PASSWORD_CODE_ATTEMPTS_EXCEEDED":
      return restart(
        "Muitas tentativas",
        "Este código não vale mais. Peça um novo código para continuar.",
      );
    default:
      return error?.status === 429 ? RATE_LIMITED : unavailable("Não foi possível verificar o código");
  }
}

/**
 * Recusa do `resetPassword`. Qualquer problema com o `resetToken` volta ao
 * pedido do código, porque só um código novo emite outro token. A nova senha
 * recusada mostra uma mensagem segura no campo, sem o valor digitado nem o
 * texto do servidor. Todos os textos são propostos.
 */
export function getResetPasswordErrorFeedback(error) {
  switch (error?.code) {
    case "PASSWORD_RESET_TOKEN_EXPIRED":
      return restart(
        "O tempo acabou",
        "O prazo para criar a nova senha terminou. Peça um novo código para continuar.",
      );
    case "PASSWORD_RESET_TOKEN_INVALID":
    case "PASSWORD_RESET_TOKEN_ALREADY_USED":
      return restart(
        "Não foi possível criar a senha",
        "Peça um novo código para continuar.",
      );
    case "VALIDATION_ERROR":
      return {
        type: PASSWORD_RESET_FEEDBACK.FIELD,
        message: "Esta senha não foi aceita. Escolha outra que siga todos os requisitos.",
      };
    default:
      return error?.status === 429 ? RATE_LIMITED : unavailable("Não foi possível criar a senha");
  }
}

// Proposto: conclusão da redefinição. Todas as sessões foram encerradas
// (ADR-014), então a pessoa volta ao login.
export const PASSWORD_RESET_DONE = Object.freeze({
  title: "Senha criada",
  description: "Entre com seu e-mail e a nova senha.",
  actionLabel: "Ir para o login",
});
