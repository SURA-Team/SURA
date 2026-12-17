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

export function getLoginErrorMessage(error) {
  if (!(error instanceof ApiRequestError)) {
    return "Não foi possível entrar agora. Tente novamente em alguns instantes.";
  }

  // Exceção à resposta neutra: só aparece com a senha temporária correta
  // (FEAT-AUTH-009; mensagens de primeiro acesso, seção 9).
  if (error.code === "AUTH_TEMPORARY_PASSWORD_EXPIRED") {
    return "Sua senha temporária venceu. Peça um novo convite ao seu gestor ou a quem cuidou da sua contratação.";
  }

  if (error.status === 400 || error.status === 401) {
    return "E-mail ou senha incorretos. Confira os dados e tente novamente.";
  }

  if (error.status === 0) {
    return "Não foi possível conectar. Verifique sua internet e tente novamente.";
  }

  return "Não foi possível entrar agora. Tente novamente em alguns instantes.";
}
