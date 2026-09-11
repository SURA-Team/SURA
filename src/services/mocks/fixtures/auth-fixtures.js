/**
 * Cenarios deterministicos de autenticacao usados no modo mock.
 *
 * Os payloads seguem exatamente o formato PascalCase documentado em
 * `docs/api-contract.md`, para que o mesmo normalizador atenda mock e API real.
 */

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
});

/** Papeis que o backend devolve em `User.Roles`. */
export const MOCK_ROLES = Object.freeze({
  ADMIN: "admin",
  HR: "hr",
  MANAGER: "manager",
  EMPLOYEE: "employee",
});

export const MOCK_ACCOUNTS = Object.freeze([
  Object.freeze({
    id: "11111111-1111-4111-8111-111111111111",
    email: "admin@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([MOCK_ROLES.ADMIN]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "66666666-6666-4666-8666-666666666666",
    email: "rh@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([MOCK_ROLES.HR]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "22222222-2222-4222-8222-222222222222",
    email: "gestor@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SUCCESS,
    roles: Object.freeze([MOCK_ROLES.MANAGER]),
    // Exercita o fluxo de confirmacao periodica de atividade.
    requiresActivityConfirmation: true,
  }),
  Object.freeze({
    id: "33333333-3333-4333-8333-333333333333",
    email: "inativo@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.INACTIVE,
    scenario: MOCK_SCENARIOS.INACTIVE,
    roles: Object.freeze([MOCK_ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "44444444-4444-4444-8444-444444444444",
    email: "erro@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.SERVER_ERROR,
    roles: Object.freeze([MOCK_ROLES.EMPLOYEE]),
    requiresActivityConfirmation: false,
  }),
  Object.freeze({
    id: "55555555-5555-4555-8555-555555555555",
    email: "timeout@sura.test",
    password: MOCK_PASSWORD,
    status: MOCK_ACCOUNT_STATUS.ACTIVE,
    scenario: MOCK_SCENARIOS.TIMEOUT,
    roles: Object.freeze([MOCK_ROLES.EMPLOYEE]),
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

/**
 * Monta o payload de login no mesmo formato PascalCase da API real.
 * O sufixo dos tokens facilita identificar uma sessao mockada em depuracao.
 */
export function buildMockLoginPayload(account, { now = Date.now() } = {}) {
  const sessionExpiresAt = new Date(
    now + MOCK_SESSION_TIMINGS.sessionExpiresIn * 1000,
  ).toISOString();

  return {
    AccessToken: `mock-access-token.${account.id}`,
    RefreshToken: `mock-refresh-token.${account.id}`,
    TokenType: "Bearer",
    ExpiresIn: MOCK_SESSION_TIMINGS.expiresIn,
    RefreshExpiresIn: MOCK_SESSION_TIMINGS.refreshExpiresIn,
    SessionExpiresAt: sessionExpiresAt,
    SessionExpiresIn: MOCK_SESSION_TIMINGS.sessionExpiresIn,
    ActivityPromptAfter: MOCK_SESSION_TIMINGS.activityPromptAfter,
    RequiresActivityConfirmation: account.requiresActivityConfirmation,
    User: {
      Id: account.id,
      Email: account.email,
      Roles: [...account.roles],
    },
  };
}
