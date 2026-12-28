/**
 * Cenarios deterministicos de autenticacao usados no modo mock.
 *
 * Os payloads têm o mesmo formato da API real (`docs/api-contract.md`).
 */
import { ROLES } from "../../permissions/roles";

export const MOCK_PASSWORD = "123456";

// Senha temporária de todos os convites do mock (ADR-026). Vale para quem está
// na situação `invited` em `users-fixtures.js` — inclusive os convidados pela
// tela de convite na execução atual.
export const MOCK_TEMPORARY_PASSWORD = "Convite@2026";

export const MOCK_ACCOUNT_STATUS = Object.freeze({
  ACTIVE: "active",
  INACTIVE: "inactive",
});

export const MOCK_SCENARIOS = Object.freeze({
  SUCCESS: "success",
  INACTIVE: "inactive",
  SERVER_ERROR: "server-error",
  TIMEOUT: "timeout",
  // Cenários da retomada: o login funciona, e a renovação...
  REFRESH_REJECTED: "refresh-rejected", // ...é recusada (HTTP 401)
  REFRESH_TIMEOUT: "refresh-timeout", // ...fica sem resposta
  OFFLINE_ONCE: "offline-once", // ...começa sem conexão uma vez por execução
});

export const MOCK_ACCOUNTS = Object.freeze([
  Object.freeze({
    id: "11111111-1111-4111-8111-111111111111",
    email: "admin@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.ADMIN]),
  }),
  Object.freeze({
    id: "66666666-6666-4666-8666-666666666666",
    email: "rh@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.HR]),
  }),
  Object.freeze({
    id: "22222222-2222-4222-8222-222222222222",
    email: "gestor@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.MANAGER]),
  }),
  // Mesmo papel do gestor de hotel, com o convite travado também no setor
  // (`users-fixtures.js`, escopo da permissão de convite).
  Object.freeze({
    id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    email: "gestor-setor@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.MANAGER]),
  }),
  Object.freeze({
    id: "33333333-3333-4333-8333-333333333333",
    email: "inativo@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.INACTIVE,
    scenario: MOCK_SCENARIOS.INACTIVE,
    roles: Object.freeze([ROLES.EMPLOYEE]),
  }),
  Object.freeze({
    id: "44444444-4444-4444-8444-444444444444",
    email: "erro@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SERVER_ERROR,
    roles: Object.freeze([ROLES.EMPLOYEE]),
  }),
  Object.freeze({
    id: "55555555-5555-4555-8555-555555555555",
    email: "timeout@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.TIMEOUT,
    roles: Object.freeze([ROLES.EMPLOYEE]),
  }),
  Object.freeze({
    id: "77777777-7777-4777-8777-777777777777",
    email: "retomada-recusada@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.REFRESH_REJECTED,
    roles: Object.freeze([ROLES.EMPLOYEE]),
  }),
  Object.freeze({
    id: "88888888-8888-4888-8888-888888888888",
    email: "retomada-sem-resposta@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.REFRESH_TIMEOUT,
    roles: Object.freeze([ROLES.EMPLOYEE]),
  }),
  Object.freeze({
    id: "99999999-9999-4999-8999-999999999999",
    email: "retomada-sem-conexao@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.OFFLINE_ONCE,
    roles: Object.freeze([ROLES.EMPLOYEE]),
  }),
]);

/** E-mail que faz `forgotPassword` falhar de forma deterministica. */
export const MOCK_FORGOT_PASSWORD_ERROR_EMAIL = "erro@sura.test";

/** E-mail cujo pedido de código é recusado por excesso (HTTP 429). */
export const MOCK_FORGOT_PASSWORD_RATE_LIMITED_EMAIL = "limite@sura.test";

/** Token aceito por `resetPassword` no modo mock. */
export const MOCK_VALID_RESET_TOKEN = "sura-mock-reset-token";

/** Token reconhecido, porem tratado como expirado. */
export const MOCK_EXPIRED_RESET_TOKEN = "sura-mock-reset-token-expirado";

/** Token reconhecido, porém já utilizado. */
export const MOCK_USED_RESET_TOKEN = "sura-mock-reset-token-usado";

/** Token que o servidor não reconhece. */
export const MOCK_INVALID_RESET_TOKEN = "sura-mock-reset-token-invalido";

/**
 * Códigos de seis dígitos do `verifyPasswordCode` no mock (ADR-014), valendo
 * para qualquer e-mail. Cada um leva a um cenário fixo: um `resetToken` (que,
 * por sua vez, decide o resultado do `resetPassword`) ou um código de erro do
 * contrato. Qualquer outro código responde `PASSWORD_CODE_INVALID`.
 */
export const MOCK_PASSWORD_RESET_CODES = Object.freeze({
  "123456": Object.freeze({ resetToken: MOCK_VALID_RESET_TOKEN }),
  "111111": Object.freeze({ errorCode: "PASSWORD_CODE_EXPIRED" }),
  "222222": Object.freeze({ errorCode: "PASSWORD_CODE_ALREADY_USED" }),
  "333333": Object.freeze({ errorCode: "PASSWORD_CODE_ATTEMPTS_EXCEEDED" }),
  "444444": Object.freeze({ resetToken: MOCK_INVALID_RESET_TOKEN }),
  "555555": Object.freeze({ resetToken: MOCK_EXPIRED_RESET_TOKEN }),
  "666666": Object.freeze({ resetToken: MOCK_USED_RESET_TOKEN }),
});

/** Código que leva ao fluxo completo de redefinição. */
export const MOCK_VALID_RESET_CODE = "123456";

// Duracoes em segundos, espelhando os campos numericos do contrato da API.
export const MOCK_SESSION_TIMINGS = Object.freeze({
  expiresIn: 3600,
  refreshExpiresIn: 86400,
  // Janela de sessão (SessionWindow): os únicos valores aceitos pelo contrato.
  sessionInactivityTimeout: 1800,
  sessionAbsoluteTimeout: 43200,
});

export function findMockAccount(email) {
  const normalizedEmail = String(email ?? "")
    .trim()
    .toLowerCase();

  return (
    MOCK_ACCOUNTS.find((account) => account.email === normalizedEmail) ?? null
  );
}

const MOCK_REFRESH_TOKEN_PREFIX = "mock-refresh-token.";

// Formato: `mock-refresh-token.<id da conta>.<geração>`. Outro valor: `null`.
export function parseMockRefreshToken(refreshToken) {
  const value = String(refreshToken ?? "");
  if (!value.startsWith(MOCK_REFRESH_TOKEN_PREFIX)) return null;

  const [accountId, generationValue] = value
    .slice(MOCK_REFRESH_TOKEN_PREFIX.length)
    .split(".");
  const account = MOCK_ACCOUNTS.find((candidate) => candidate.id === accountId);
  const generation = Number(generationValue);

  if (!account || !Number.isInteger(generation)) return null;
  return { account, generation };
}

// Payload de login ou renovação. A `generation` muda o token a cada renovação.
export function buildMockLoginPayload(
  account,
  { generation = 0, includeUser = true } = {},
) {
  return {
    accessToken: `mock-access-token.${account.id}.${generation}`,
    refreshToken: `${MOCK_REFRESH_TOKEN_PREFIX}${account.id}.${generation}`,
    tokenType: "Bearer",
    expiresIn: MOCK_SESSION_TIMINGS.expiresIn,
    refreshExpiresIn: MOCK_SESSION_TIMINGS.refreshExpiresIn,
    sessionInactivityTimeout: MOCK_SESSION_TIMINGS.sessionInactivityTimeout,
    sessionAbsoluteTimeout: MOCK_SESSION_TIMINGS.sessionAbsoluteTimeout,
    passwordChangeRequired: false,
    ...(includeUser
      ? {
          user: {
            id: account.id,
            email: account.email,
            roles: [...account.roles],
          },
        }
      : {}),
  };
}
