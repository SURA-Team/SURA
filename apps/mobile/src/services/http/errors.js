export class ApiRequestError extends Error {
  constructor(message, { status = 0, code, details, cause } = {}) {
    super(message, cause ? { cause } : undefined);
    this.name = "ApiRequestError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

export function getLoginErrorMessage(error) {
  if (!(error instanceof ApiRequestError)) {
    return "Não foi possível entrar agora. Tente novamente em alguns instantes.";
  }

  // Exceção à resposta neutra: só aparece com a senha temporária correta
  // (FEAT-AUTH-009). O texto serve ao convidado e ao reativado (DEC-108 q1).
  if (error.code === "AUTH_TEMPORARY_PASSWORD_EXPIRED") {
    return 'Sua senha temporária venceu. Se você recebeu um convite, peça um novo a quem convidou. Se o seu acesso foi reativado, toque em "Esqueci minha senha".';
  }

  if (error.status === 400 || error.status === 401) {
    return "E-mail ou senha incorretos. Confira os dados e tente novamente.";
  }

  if (error.status === 0) {
    return "Não foi possível conectar. Verifique sua internet e tente novamente.";
  }

  return "Não foi possível entrar agora. Tente novamente em alguns instantes.";
}
