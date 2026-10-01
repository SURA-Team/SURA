/**
 * Cenarios deterministicos de autenticacao usados no modo mock.
 *
 * Os payloads seguem exatamente o formato da API real documentado em
 * `docs/api-contract.md` (tokens em camelCase, janela de sessão ainda em
 * PascalCase), para que o mesmo normalizador atenda mock e API real.
 */
import { ROLES } from "../../permissions/roles";

export const MOCK_PASSWORD = "123456";

export const MOCK_ACCOUNT_STATUS = Object.freeze({
  ACTIVE: "active",
  INACTIVE: "inactive",
});

export const MOCK_SCENARIOS = Object.freeze({
  SUCCESS: "success",
  INACTIVE: "inactive",
  SERVER_ERROR: "server-error",
  TIMEOUT: "timeout",
  // O login funciona; a renovação é recusada (HTTP 401, AUTH_REFRESH_FAILED).
  REFRESH_REJECTED: "refresh-rejected",
  // O login funciona; a renovação perde a resposta (estado 4.6 da retomada).
  REFRESH_TIMEOUT: "refresh-timeout",
  // O login funciona; na primeira retomada de cada execução o aparelho parece
  // sem conexão (estado 4.4). "Tentar novamente" conclui a retomada.
  OFFLINE_ONCE: "offline-once",
});

export const MOCK_ACCOUNTS = Object.freeze([
  Object.freeze({
    id: "11111111-1111-4111-8111-111111111111",
    email: "admin@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.ADMIN]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "66666666-6666-4666-8666-666666666666",
    email: "rh@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.HR]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "22222222-2222-4222-8222-222222222222",
    email: "gestor@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([ROLES.MANAGER]),
    // Exercita o fluxo de confirmacao periodica de atividade.
    requiresActivityConfirmation: true,
  }),
  Object.freeze({
    id: "33333333-3333-4333-8333-333333333333",
    email: "inativo@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.INACTIVE,
    scenario: MOCK_SCENARIOS.INACTIVE,
    roles: Object.freeze([ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "44444444-4444-4444-8444-444444444444",
    email: "erro@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SERVER_ERROR,
    roles: Object.freeze([ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "55555555-5555-4555-8555-555555555555",
    email: "timeout@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.TIMEOUT,
    roles: Object.freeze([ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "77777777-7777-4777-8777-777777777777",
    email: "retomada-recusada@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.REFRESH_REJECTED,
    roles: Object.freeze([ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "88888888-8888-4888-8888-888888888888",
    email: "retomada-sem-resposta@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.REFRESH_TIMEOUT,
    roles: Object.freeze([ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "99999999-9999-4999-8999-999999999999",
    email: "retomada-sem-conexao@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.OFFLINE_ONCE,
    roles: Object.freeze([ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
]);

/** E-mail que faz `forgotPassword` falhar de forma deterministica. */
export const MOCK_FORGOT_PASSWORD_ERROR_EMAIL = "erro@sura.test";

/** Token aceito por `resetPassword` no modo mock. */
export const MOCK_VALID_RESET_TOKEN = "sura-mock-reset-token";

/** Token reconhecido, porem tratado como expirado. */
export const MOCK_EXPIRED_RESET_TOKEN = "sura-mock-reset-token-expirado";

export const MOCK_MIN_PASSWORD_LENGTH = 6;

// Duracoes em segundos, espelhando os campos numericos do contrato da API.
export const MOCK_SESSION_TIMINGS = Object.freeze({
  expiresIn: 3600,
  refreshExpiresIn: 86400,
  sessionExpiresIn: 3600,
  activityPromptAfter: 900,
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

/**
 * Lê a conta e a geração de um refresh token mockado
 * (`mock-refresh-token.<id da conta>.<geração>`). Devolve `null` para qualquer
 * outro valor.
 */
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

/**
 * Monta o payload de login ou de renovação no mesmo formato da API real.
 * A geração no refresh token imita a rotação: cada renovação devolve um valor
 * novo. A renovação não traz `user`, como na API real.
 */
export function buildMockLoginPayload(
  account,
  { now = Date.now(), generation = 0, includeUser = true } = {},
) {
  const sessionExpiresAt = new Date(
    now + MOCK_SESSION_TIMINGS.sessionExpiresIn * 1000,
  ).toISOString();

  return {
    accessToken: `mock-access-token.${account.id}.${generation}`,
    refreshToken: `${MOCK_REFRESH_TOKEN_PREFIX}${account.id}.${generation}`,
    tokenType: "Bearer",
    expiresIn: MOCK_SESSION_TIMINGS.expiresIn,
    refreshExpiresIn: MOCK_SESSION_TIMINGS.refreshExpiresIn,
    SessionExpiresAt: sessionExpiresAt,
    SessionExpiresIn: MOCK_SESSION_TIMINGS.sessionExpiresIn,
    ActivityPromptAfter: MOCK_SESSION_TIMINGS.activityPromptAfter,
    RequiresActivityConfirmation: account.requiresActivityConfirmation,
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
