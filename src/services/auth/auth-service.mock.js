import { ApiRequestError } from "../http/errors";
import { mockLatency, mockTimeoutLatency } from "../mocks/mock-latency";
import {
  MOCK_EXPIRED_RESET_TOKEN,
  MOCK_FORGOT_PASSWORD_ERROR_EMAIL,
  MOCK_MIN_PASSWORD_LENGTH,
  MOCK_PASSWORD,
  MOCK_SCENARIOS,
  MOCK_TEMPORARY_PASSWORD,
  MOCK_VALID_RESET_TOKEN,
  buildMockLoginPayload,
  findMockAccount,
  parseMockRefreshToken,
} from "../mocks/fixtures/auth-fixtures";
import { USER_STATUS } from "../users/user-status";
import { findUserForLogin } from "../users/users-service.mock";
import { parseSessionResponse } from "./parse-session-response";

// Senhas trocadas nesta execução por quem entrou com a senha temporária,
// pelo e-mail. Nada é gravado: recarregar o app volta à senha temporária.
const changedPasswords = new Map();

/** Volta ao estado inicial. Só para os testes automatizados. */
export function resetAuthMock() {
  changedPasswords.clear();
}

// Papel dado ao convidado no mock. No backend ele recebe uma cópia dos perfis
// do cargo (ADR-030).
const INVITEE_ROLES = Object.freeze(["employee"]);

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

  if (!account) {
    const invitee = findUserForLogin({ email: normalizedEmail });
    if (invitee) {
      await mockLatency();
      return loginInvitee(invitee, password);
    }
  }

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

/**
 * Login de quem está nas fixtures de usuários (FEAT-AUTH-009 e ADR-026):
 *
 * - convidado com a senha temporária: sessão restrita, com
 *   `passwordChangeRequired: true`;
 * - convite expirado com a senha temporária: `AUTH_TEMPORARY_PASSWORD_EXPIRED`;
 * - quem já trocou a senha nesta execução entra com a nova; o cadastro
 *   pendente das fixtures, sem troca registrada, entra com `MOCK_PASSWORD`;
 * - qualquer outro caso: a mesma resposta neutra do login comum.
 */
function loginInvitee(invitee, password) {
  const sessionAccount = { id: invitee.id, email: invitee.email, roles: INVITEE_ROLES };
  const changedPassword = changedPasswords.get(invitee.email);

  if (invitee.status === USER_STATUS.INVITED && !changedPassword) {
    if (password !== MOCK_TEMPORARY_PASSWORD) throw invalidCredentialsError();

    return parseSessionResponse({
      ...buildMockLoginPayload(sessionAccount),
      passwordChangeRequired: true,
    });
  }

  if (invitee.status === USER_STATUS.INVITATION_EXPIRED) {
    if (password !== MOCK_TEMPORARY_PASSWORD) throw invalidCredentialsError();

    throw new ApiRequestError(
      "Sua senha temporária venceu. Peça um novo convite ao seu gestor ou a quem cuidou da sua contratação.",
      { status: 401, code: "AUTH_TEMPORARY_PASSWORD_EXPIRED" },
    );
  }

  const canSignIn = [USER_STATUS.REGISTRATION_PENDING, USER_STATUS.ACTIVE].includes(
    invitee.status,
  );
  const expectedPassword = changedPassword ?? MOCK_PASSWORD;
  if (!canSignIn || password !== expectedPassword) throw invalidCredentialsError();

  return parseSessionResponse(buildMockLoginPayload(sessionAccount));
}

// Composição da nova senha (ADR-006), como o servidor confere.
function meetsPasswordPolicy(value) {
  return (
    [...value].length >= 8 &&
    /\p{Lu}/u.test(value) &&
    /\p{Ll}/u.test(value) &&
    /\p{Nd}/u.test(value) &&
    /[^\p{L}\p{N}\s]/u.test(value)
  );
}

function accessTokenFailedError() {
  return new ApiRequestError("Não foi possível validar o token de acesso.", {
    status: 401,
    code: "AUTH_ACCESS_TOKEN_FAILED",
  });
}

/**
 * `changePassword`. No mock só os convidados das fixtures de usuários trocam
 * a senha; para as contas de teste fixas a operação responde como se a senha
 * atual estivesse errada.
 */
export async function changePassword({ accessToken, currentPassword, newPassword } = {}) {
  await mockLatency();

  const [prefix, userId] = String(accessToken ?? "").split(".");
  if (prefix !== "mock-access-token" || !userId) throw accessTokenFailedError();

  const invitee = findUserForLogin({ id: userId });
  if (!invitee) throw accessTokenFailedError();

  const expectedPassword =
    changedPasswords.get(invitee.email) ??
    (invitee.status === USER_STATUS.INVITED ? MOCK_TEMPORARY_PASSWORD : MOCK_PASSWORD);
  if (currentPassword !== expectedPassword) throw accessTokenFailedError();

  // Igual à atual (`RN-AUTH-40`) ou fora da política: o campo recusado é
  // `newPassword`, sem repetir o valor (ADR-011).
  if (
    typeof newPassword !== "string" ||
    newPassword === currentPassword ||
    !meetsPasswordPolicy(newPassword)
  ) {
    throw new ApiRequestError("Um ou mais campos são inválidos.", {
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "newPassword" },
    });
  }

  changedPasswords.set(invitee.email, newPassword);

  return { message: "Senha alterada com sucesso." };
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
