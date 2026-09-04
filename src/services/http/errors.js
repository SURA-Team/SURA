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
    return "Não foi possível realizar o login. Tente novamente em instantes.";
  }

  const errorText = `${error.code ?? ""} ${error.message}`.toLowerCase();
  const inactivePatterns = [
    "inactive",
    "blocked",
    "disabled",
    "not active",
    "access inactive",
    "sem acesso ativo",
    "nao possui acesso ativo",
    "usuário inativo",
    "usuario inativo",
  ];

  if (
    error.status === 403 ||
    inactivePatterns.some((pattern) => errorText.includes(pattern))
  ) {
    return "Este usuário não possui acesso ativo ao sistema. Verifique o status do cadastro com o suporte.";
  }

  if (error.status === 400 || error.status === 401) {
    return "Usuário ou senha inválidos.";
  }

  if (error.status === 0) {
    return "Não foi possível conectar ao servidor. Verifique sua conexão e a configuração da API.";
  }

  return "Não foi possível realizar o login. Tente novamente em instantes.";
}
