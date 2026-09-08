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

  if (error.status === 400 || error.status === 401) {
    return "E-mail ou senha incorretos. Confira os dados e tente novamente.";
  }

  if (error.status === 0) {
    return "Não foi possível conectar. Verifique sua internet e tente novamente.";
  }

  return "Não foi possível entrar agora. Tente novamente em alguns instantes.";
}
