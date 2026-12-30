import { isNetworkFailure } from "./network-failure";

export class ApiRequestError extends Error {
  constructor(message, { status = 0, code, details, retryAfterSeconds, cause } = {}) {
    super(message, cause ? { cause } : undefined);
    this.name = "ApiRequestError";
    this.status = status;
    this.code = code;
    this.details = details;
    // Cabeçalho `Retry-After` em segundos, quando a resposta o traz.
    if (retryAfterSeconds !== undefined) this.retryAfterSeconds = retryAfterSeconds;
  }
}

/**
 * Título e texto do pop-up de uma falha do login. O título acompanha a causa:
 * só a falta de resposta fala em conexão. `isWrongCredential` diz se os campos
 * também ficam em erro.
 */
export function getLoginErrorFeedback(error) {
  if (isNetworkFailure(error)) {
    return {
      title: "Não foi possível conectar",
      description: "Verifique sua internet e tente novamente.",
      isWrongCredential: false,
    };
  }

  // Exceção à resposta neutra: só aparece com a senha temporária correta
  // (FEAT-AUTH-009). O texto serve ao convidado e ao reativado (DEC-108 q1).
  if (error?.code === "AUTH_TEMPORARY_PASSWORD_EXPIRED") {
    return {
      title: "Não foi possível entrar",
      description:
        'Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha".',
      isWrongCredential: false,
    };
  }

  // Resposta neutra: e-mail inexistente, senha errada e conta sem acesso (403)
  // têm o mesmo aviso, para não revelar se a conta existe (RNF-SEG-07).
  if ([400, 401, 403].includes(error?.status)) {
    return {
      title: "Não foi possível entrar",
      description: "Confira seu e-mail e sua senha.",
      isWrongCredential: true,
    };
  }

  // Bloqueio por tentativas (ADR-041) e limite de requisições (ADR-009).
  if (error?.status === 429) {
    return {
      title: "Muitas tentativas",
      description: "Aguarde alguns minutos e tente novamente.",
      isWrongCredential: false,
    };
  }

  return {
    title: "Não foi possível entrar agora",
    description: "Tente novamente em alguns instantes.",
    isWrongCredential: false,
  };
}
