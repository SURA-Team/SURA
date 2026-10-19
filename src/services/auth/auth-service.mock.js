import { ApiRequestError } from "../http/errors";
import { mockLatency, mockTimeoutLatency } from "../mocks/mock-latency";
import {
  MOCK_EXPIRED_RESET_TOKEN,
  MOCK_FORGOT_PASSWORD_ERROR_EMAIL,
  MOCK_MIN_PASSWORD_LENGTH,
  MOCK_SCENARIOS,
  MOCK_VALID_RESET_TOKEN,
  buildMockLoginPayload,
  findMockAccount,
  parseMockRefreshToken,
} from "../mocks/fixtures/auth-fixtures";
import { parseSessionResponse } from "./parse-session-response";

const EMAIL_PATTERN = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function invalidCredentialsError() {
  // Mesma resposta para e-mail inexistente e senha incorreta, para nao permitir
  // enumeracao de contas.
  return new ApiRequestError(
    "E-mail ou senha inválidos.",
    { status: 401, code: "INVALID_CREDENTIALS" },
  );
}

function timeoutError() {
  return new ApiRequestError("A requisição excedeu o tempo limite.", {
    status: 0,
    code: "REQUEST_TIMEOUT",
  });
}

export async function login({ email, password } = {}) {
  const normalizedEmail = String(email ?? "").trim();

  if (!normalizedEmail || !password) {
    await mockLatency();
    throw new ApiRequestError("Informe e-mail e senha.", {
      status: 400,
      code: "VALIDATION_ERROR",
    });
  }

  const account = findMockAccount(normalizedEmail);

  // O cenario de timeout precisa ser avaliado antes da senha, porque simula uma
  // falha de transporte, anterior a qualquer validacao do servidor.
  if (account?.scenario === MOCK_SCENARIOS.TIMEOUT) {
    await mockTimeoutLatency();
    throw timeoutError();
  }

  await mockLatency();

  if (!account || account.password !== password) {
    throw invalidCredentialsError();
  }

  if (account.scenario === MOCK_SCENARIOS.SERVER_ERROR) {
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }

  if (account.scenario === MOCK_SCENARIOS.INACTIVE) {
    throw new ApiRequestError("Usuário sem acesso ativo.", {
      status: 403,
      code: "ACCOUNT_INACTIVE",
    });
  }

  return parseSessionResponse(buildMockLoginPayload(account));
}

function refreshFailedError() {
  // Mesma resposta para token expirado, revogado ou desconhecido, como na API.
  return new ApiRequestError(
    "Nao foi possivel renovar a sessao com o token informado.",
    { status: 401, code: "AUTH_REFRESH_FAILED" },
  );
}

export async function refreshSession({ refreshToken } = {}) {
  const parsedToken = parseMockRefreshToken(refreshToken);

  if (parsedToken?.account.scenario === MOCK_SCENARIOS.REFRESH_TIMEOUT) {
    await mockTimeoutLatency();
    throw timeoutError();
  }

  await mockLatency();

  if (
    !parsedToken ||
    parsedToken.account.scenario === MOCK_SCENARIOS.REFRESH_REJECTED
  ) {
    throw refreshFailedError();
  }

  return parseSessionResponse(
    buildMockLoginPayload(parsedToken.account, {
      generation: parsedToken.generation + 1,
      includeUser: false,
    }),
  );
}

export async function logout({ accessToken } = {}) {
  await mockLatency();

  const accountId = String(accessToken ?? "").split(".")[1];
  if (!String(accessToken ?? "").startsWith("mock-access-token.") || !accountId) {
    throw new ApiRequestError("Não foi possível validar o token de acesso.", {
      status: 401,
      code: "AUTH_ACCESS_TOKEN_FAILED",
    });
  }

  return { loggedOut: true, sessionId: `mock-session.${accountId}` };
}

export async function forgotPassword({ email } = {}) {
  const normalizedEmail = String(email ?? "").trim();

  if (!EMAIL_PATTERN.test(normalizedEmail)) {
    await mockLatency();
    throw new ApiRequestError("Informe um e-mail válido.", {
      status: 400,
      code: "VALIDATION_ERROR",
    });
  }

  if (normalizedEmail.toLowerCase() === MOCK_FORGOT_PASSWORD_ERROR_EMAIL) {
    await mockLatency();
    throw new ApiRequestError("Erro interno do servidor.", {
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  }

  await mockLatency();

  // Sucesso para qualquer e-mail valido, sem revelar se a conta existe.
  return {
    message:
      "Se os dados estiverem cadastrados, um link de redefinição será enviado.",
    resetToken: MOCK_VALID_RESET_TOKEN,
  };
}

export async function resetPassword({ resetToken, newPassword } = {}) {
  const normalizedToken = String(resetToken ?? "").trim();

  await mockLatency();

  if (!normalizedToken) {
    throw new ApiRequestError("Informe o token de redefinição.", {
      status: 400,
      code: "VALIDATION_ERROR",
    });
  }

  // Códigos e status do contrato de Autenticação e Acessos (resetPassword).
  if (normalizedToken === MOCK_EXPIRED_RESET_TOKEN) {
    throw new ApiRequestError("O token de redefinição expirou.", {
      status: 400,
      code: "PASSWORD_RESET_TOKEN_EXPIRED",
    });
  }

  if (normalizedToken !== MOCK_VALID_RESET_TOKEN) {
    throw new ApiRequestError("O token de redefinição é inválido.", {
      status: 400,
      code: "PASSWORD_RESET_TOKEN_INVALID",
    });
  }

  if (
    typeof newPassword !== "string" ||
    newPassword.length < MOCK_MIN_PASSWORD_LENGTH
  ) {
    throw new ApiRequestError(
      `A nova senha deve ter ao menos ${MOCK_MIN_PASSWORD_LENGTH} caracteres.`,
      { status: 400, code: "VALIDATION_ERROR", details: { field: "newPassword" } },
    );
  }

  return {
    message: "Senha redefinida com sucesso.",
  };
}
