// TASK-AUTH-019: um teste por critério de aceite, com `fetch` espionado e os
// módulos nativos do Expo em memória.

const mockSecureStore = new Map();
const mockFiles = new Set();
let mockUuidCounter = 0;

jest.mock("expo-secure-store", () => ({
  WHEN_UNLOCKED_THIS_DEVICE_ONLY: "WHEN_UNLOCKED_THIS_DEVICE_ONLY",
  getItemAsync: jest.fn(async (key) => mockSecureStore.get(key) ?? null),
  setItemAsync: jest.fn(async (key, value) => {
    mockSecureStore.set(key, value);
  }),
  deleteItemAsync: jest.fn(async (key) => {
    mockSecureStore.delete(key);
  }),
}));

jest.mock("expo-crypto", () => ({
  randomUUID: jest.fn(() => {
    mockUuidCounter += 1;
    return `00000000-0000-4000-8000-${String(mockUuidCounter).padStart(12, "0")}`;
  }),
}));

jest.mock("expo-file-system", () => ({
  Paths: { document: "document://" },
  File: class {
    constructor(directory, name) {
      this.uri = `${directory}${name}`;
    }

    get exists() {
      return mockFiles.has(this.uri);
    }

    create() {
      mockFiles.add(this.uri);
    }

    write() {}
  },
}));

jest.mock("expo-local-authentication", () => ({
  SecurityLevel: { NONE: 0, SECRET: 1, BIOMETRIC_WEAK: 2, BIOMETRIC_STRONG: 3 },
  getEnrolledLevelAsync: jest.fn(),
  authenticateAsync: jest.fn(),
}));

jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(),
}));

const LocalAuthentication = require("expo-local-authentication");
const Network = require("expo-network");
const Crypto = require("expo-crypto");
const { login } = require("../auth/auth-service");
const { renewSession } = require("../auth/session-renewal");
const {
  attemptSessionResume,
  RESUME_MESSAGES,
  RESUME_OUTCOMES,
} = require("../auth/session-resume");
const {
  isLocalSessionActive,
  markAuthenticatedActivity,
  markSessionStarted,
  resetSessionActivity,
} = require("../auth/session-activity");
const {
  apiRequest,
  setAuthenticationRecoveryHandler,
  setSessionEndedHandler,
} = require("../http/client");
const { getOrCreateDeviceIdentifier } = require("../storage/device-identifier");
const { ensureFreshInstallState } = require("../storage/install-marker");
const { clearSession, saveSession } = require("../storage/token-storage");

const API_BASE_URL = "https://api.sura.test";
const DEVICE_IDENTIFIER_KEY = "sura.device.identifier";
const REFRESH_TOKEN_KEY = "sura.auth.refresh-token";
const ACCESS_TOKEN_KEY = "sura.auth.access-token";

function tokenPayload({ access, refresh, user }) {
  return {
    accessToken: access,
    refreshToken: refresh,
    tokenType: "Bearer",
    expiresIn: 900,
    refreshExpiresIn: 604800,
    sessionInactivityTimeout: 1800,
    sessionAbsoluteTimeout: 43200,
    ...(user ? { user } : {}),
  };
}

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => JSON.stringify(body),
  };
}

function deferred() {
  let resolve;
  const promise = new Promise((done) => {
    resolve = done;
  });
  return { promise, resolve };
}

let fetchSpy;
let refreshGeneration;

function defaultFetch(url, init) {
  if (url.endsWith("/auth/login")) {
    return jsonResponse(200, {
      success: true,
      data: tokenPayload({
        access: "access-login",
        refresh: "refresh-login",
        user: { id: "user-1", email: "usuario@sura.test" },
      }),
    });
  }

  if (url.endsWith("/auth/refresh")) {
    refreshGeneration += 1;
    return jsonResponse(200, {
      success: true,
      data: tokenPayload({
        access: `access-renovado-${refreshGeneration}`,
        refresh: `refresh-renovado-${refreshGeneration}`,
      }),
    });
  }

  throw new Error(`Rota inesperada: ${init?.method} ${url}`);
}

function refreshCalls() {
  return fetchSpy.mock.calls.filter(([url]) => url.endsWith("/auth/refresh"));
}

async function storeLoggedInSession() {
  await saveSession({
    accessToken: "access-guardado",
    refreshToken: "refresh-guardado",
    tokenType: "Bearer",
    user: { id: "user-1", email: "usuario@sura.test", roles: ["employee"] },
  });
}

beforeEach(() => {
  process.env.EXPO_PUBLIC_USE_MOCKS = "false";
  process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;

  mockSecureStore.clear();
  mockFiles.clear();
  mockUuidCounter = 0;
  refreshGeneration = 0;
  jest.clearAllMocks();
  resetSessionActivity();

  fetchSpy = jest.fn(async (url, init) => defaultFetch(url, init));
  globalThis.fetch = fetchSpy;

  LocalAuthentication.getEnrolledLevelAsync.mockResolvedValue(
    LocalAuthentication.SecurityLevel.BIOMETRIC_STRONG,
  );
  LocalAuthentication.authenticateAsync.mockResolvedValue({ success: true });
  Network.getNetworkStateAsync.mockResolvedValue({
    isConnected: true,
    isInternetReachable: true,
  });
});

afterEach(() => {
  setAuthenticationRecoveryHandler(null);
  setSessionEndedHandler(null);
  delete globalThis.fetch;
});

describe("critério 1 — identificador gerado no primeiro uso", () => {
  it("gera um UUID de fonte criptográfica e o grava no armazenamento seguro", async () => {
    const identifier = await getOrCreateDeviceIdentifier();

    expect(Crypto.randomUUID).toHaveBeenCalledTimes(1);
    expect(identifier).toMatch(/^[0-9a-f-]{36}$/);
    expect(mockSecureStore.get(DEVICE_IDENTIFIER_KEY)).toBe(identifier);
  });
});

describe("critério 2 — o mesmo identificador nos logins seguintes", () => {
  it("o segundo login envia o identificador do primeiro", async () => {
    await login({ email: "usuario@sura.test", password: "senha" });
    await login({ email: "usuario@sura.test", password: "senha" });

    const bodies = fetchSpy.mock.calls.map(([, init]) => JSON.parse(init.body));
    expect(bodies[0].deviceIdentifier).toEqual(expect.any(String));
    expect(bodies[1].deviceIdentifier).toBe(bodies[0].deviceIdentifier);
    expect(Crypto.randomUUID).toHaveBeenCalledTimes(1);
  });

  it("logout apaga os tokens, mas não o identificador", async () => {
    const identifier = await getOrCreateDeviceIdentifier();
    await storeLoggedInSession();

    await clearSession();

    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBeUndefined();
    expect(mockSecureStore.get(DEVICE_IDENTIFIER_KEY)).toBe(identifier);
  });
});

describe("critério 3 — reinstalação", () => {
  it("sem o marcador de instalação, apaga identificador e tokens e gera um identificador novo", async () => {
    // Simula o iOS: o Keychain sobrou, o arquivo marcador não.
    const previousIdentifier = await getOrCreateDeviceIdentifier();
    await storeLoggedInSession();

    await ensureFreshInstallState();

    expect(mockSecureStore.get(DEVICE_IDENTIFIER_KEY)).toBeUndefined();
    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBeUndefined();
    expect(mockSecureStore.get(ACCESS_TOKEN_KEY)).toBeUndefined();

    // Sem refresh token, a retomada termina no login por e-mail e senha.
    await expect(attemptSessionResume()).resolves.toEqual({
      outcome: RESUME_OUTCOMES.LOGIN_REQUIRED,
    });

    await login({ email: "usuario@sura.test", password: "senha" });
    const body = JSON.parse(fetchSpy.mock.calls[0][1].body);
    expect(body.deviceIdentifier).not.toBe(previousIdentifier);
  });

  it("com o marcador presente, não apaga nada", async () => {
    await ensureFreshInstallState();
    const identifier = await getOrCreateDeviceIdentifier();
    await storeLoggedInSession();

    await ensureFreshInstallState();

    expect(mockSecureStore.get(DEVICE_IDENTIFIER_KEY)).toBe(identifier);
    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBe("refresh-guardado");
  });
});

describe("critério 4 — desbloqueio antes de qualquer renovação", () => {
  it("não chama /auth/refresh antes de o desbloqueio terminar com sucesso", async () => {
    await storeLoggedInSession();
    const unlock = deferred();
    LocalAuthentication.authenticateAsync.mockReturnValue(unlock.promise);

    const resume = attemptSessionResume();
    await new Promise((done) => setTimeout(done, 0));

    expect(LocalAuthentication.authenticateAsync).toHaveBeenCalledWith(
      expect.objectContaining({ promptMessage: RESUME_MESSAGES.UNLOCK_PROMPT }),
    );
    expect(LocalAuthentication.authenticateAsync.mock.calls[0][0]
      .disableDeviceFallback).not.toBe(true);
    expect(fetchSpy).not.toHaveBeenCalled();

    unlock.resolve({ success: true });
    const result = await resume;

    expect(result.outcome).toBe(RESUME_OUTCOMES.RESUMED);
    expect(refreshCalls()).toHaveLength(1);
    expect(JSON.parse(refreshCalls()[0][1].body)).toEqual({
      refreshToken: "refresh-guardado",
    });
    // O par novo é gravado e o usuário da sessão é preservado.
    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBe("refresh-renovado-1");
    expect(result.session.user).toEqual({
      id: "user-1",
      email: "usuario@sura.test",
      roles: ["employee"],
    });
  });

  it("aceita o PIN do aparelho quando não há biometria", async () => {
    await storeLoggedInSession();
    LocalAuthentication.getEnrolledLevelAsync.mockResolvedValue(
      LocalAuthentication.SecurityLevel.SECRET,
    );

    const result = await attemptSessionResume();

    expect(LocalAuthentication.authenticateAsync).toHaveBeenCalledTimes(1);
    expect(result.outcome).toBe(RESUME_OUTCOMES.RESUMED);
  });
});

describe("critério 5 — desbloqueio recusado ou cancelado", () => {
  it.each(["user_cancel", "system_cancel", "authentication_failed", "lockout"])(
    "com %s, não envia o refresh token e leva ao login",
    async (error) => {
      await storeLoggedInSession();
      LocalAuthentication.authenticateAsync.mockResolvedValue({
        success: false,
        error,
      });

      const result = await attemptSessionResume();

      expect(result.outcome).toBe(RESUME_OUTCOMES.LOGIN_REQUIRED);
      // Desbloqueio cancelado não encerra a sessão (SPEC-014, D5).
      expect(result.sessionEnded).toBeUndefined();
      expect(fetchSpy).not.toHaveBeenCalled();
    },
  );
});

describe("critério 6 — aparelho sem biometria nem PIN", () => {
  it("não pede desbloqueio, não envia o refresh token e leva ao login", async () => {
    await storeLoggedInSession();
    LocalAuthentication.getEnrolledLevelAsync.mockResolvedValue(
      LocalAuthentication.SecurityLevel.NONE,
    );

    const result = await attemptSessionResume();

    expect(result.outcome).toBe(RESUME_OUTCOMES.LOGIN_REQUIRED);
    expect(LocalAuthentication.authenticateAsync).not.toHaveBeenCalled();
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});

describe("critério 7 — o identificador só vai para a Auth API", () => {
  it("não aparece em console e só é enviado no login", async () => {
    const consoleSpies = ["log", "info", "warn", "error", "debug"].map((method) =>
      jest.spyOn(console, method).mockImplementation(() => {}),
    );

    try {
      await login({ email: "usuario@sura.test", password: "senha" });
      await attemptSessionResume();
      fetchSpy.mockImplementationOnce(async () =>
        jsonResponse(401, {
          success: false,
          error: { code: "AUTH_REFRESH_FAILED", message: "falha" },
        }),
      );
      await attemptSessionResume();

      const identifier = mockSecureStore.get(DEVICE_IDENTIFIER_KEY);
      expect(identifier).toEqual(expect.any(String));

      for (const spy of consoleSpies) {
        for (const args of spy.mock.calls) {
          expect(JSON.stringify(args)).not.toContain(identifier);
        }
      }

      const callsWithIdentifier = fetchSpy.mock.calls.filter((call) =>
        JSON.stringify(call).includes(identifier),
      );
      expect(callsWithIdentifier).toHaveLength(1);
      expect(callsWithIdentifier[0][0]).toBe(`${API_BASE_URL}/api/v1/auth/login`);
    } finally {
      consoleSpies.forEach((spy) => spy.mockRestore());
    }
  });
});

describe("critério 8 — uma só renovação por vez", () => {
  it("duas renovações simultâneas geram uma só requisição", async () => {
    await storeLoggedInSession();

    const [first, second] = await Promise.all([renewSession(), renewSession()]);

    expect(refreshCalls()).toHaveLength(1);
    expect(second).toBe(first);
  });

  it("duas chamadas autenticadas que expiram juntas disparam uma só renovação", async () => {
    await storeLoggedInSession();
    let protectedCalls = 0;
    fetchSpy.mockImplementation(async (url, init) => {
      if (url.endsWith("/recurso")) {
        protectedCalls += 1;
        return init.headers.Authorization === "Bearer access-guardado"
          ? jsonResponse(401, {
              success: false,
              error: { code: "AUTH_ACCESS_TOKEN_FAILED", message: "falha" },
            })
          : jsonResponse(200, { success: true, data: { ok: true } });
      }
      return defaultFetch(url, init);
    });
    setAuthenticationRecoveryHandler(() => renewSession().then(() => true));

    const results = await Promise.all([
      apiRequest("/recurso", { authenticated: true }),
      apiRequest("/recurso", { authenticated: true }),
    ]);

    expect(results).toEqual([{ ok: true }, { ok: true }]);
    expect(refreshCalls()).toHaveLength(1);
    expect(protectedCalls).toBe(4);
  });
});

describe("estados da retomada (Especificação de UX/UI — Retomada de Acesso)", () => {
  it("4.4 — sem conexão antes do envio: não envia o refresh token e mantém os tokens", async () => {
    await storeLoggedInSession();
    Network.getNetworkStateAsync.mockResolvedValue({
      isConnected: false,
      isInternetReachable: false,
    });

    const result = await attemptSessionResume();

    expect(result.outcome).toBe(RESUME_OUTCOMES.OFFLINE);
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBe("refresh-guardado");
  });

  it("4.6 — conexão perdida depois do envio: não repete e apaga os tokens, não o identificador", async () => {
    const identifier = await getOrCreateDeviceIdentifier();
    await storeLoggedInSession();
    fetchSpy.mockImplementation(async () => {
      throw new TypeError("Network request failed");
    });

    const result = await attemptSessionResume();

    expect(result.outcome).toBe(RESUME_OUTCOMES.CONNECTION_LOST);
    // Falha de rede não encerra a sessão para o rascunho (SPEC-014, D5).
    expect(result.sessionEnded).toBeUndefined();
    expect(refreshCalls()).toHaveLength(1);
    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBeUndefined();
    expect(mockSecureStore.get(DEVICE_IDENTIFIER_KEY)).toBe(identifier);
  });

  it("4.8 — renovação recusada (HTTP 401): apaga os tokens, não o identificador, e leva ao login", async () => {
    const identifier = await getOrCreateDeviceIdentifier();
    await storeLoggedInSession();
    fetchSpy.mockImplementation(async () =>
      jsonResponse(401, {
        success: false,
        error: { code: "AUTH_REFRESH_FAILED", message: "falha" },
      }),
    );

    const result = await attemptSessionResume();

    expect(result.outcome).toBe(RESUME_OUTCOMES.LOGIN_REQUIRED);
    // A sessão terminou: os rascunhos dos formulários saem (SPEC-014, D5).
    expect(result.sessionEnded).toBe(true);
    expect(mockSecureStore.get(REFRESH_TOKEN_KEY)).toBeUndefined();
    expect(mockSecureStore.get(DEVICE_IDENTIFIER_KEY)).toBe(identifier);
  });

  it("sem desbloqueio exigido, renova direto (sessão local ativa)", async () => {
    await storeLoggedInSession();

    const result = await attemptSessionResume({ requireUnlock: false });

    expect(LocalAuthentication.authenticateAsync).not.toHaveBeenCalled();
    expect(result.outcome).toBe(RESUME_OUTCOMES.RESUMED);
  });
});

describe("HTTP 401 nas chamadas autenticadas", () => {
  it("sem recuperação, encerra com SESSION_ENDED e não repete a chamada", async () => {
    await storeLoggedInSession();
    fetchSpy.mockImplementation(async () =>
      jsonResponse(401, {
        success: false,
        error: { code: "AUTH_ACCESS_TOKEN_FAILED", message: "falha" },
      }),
    );
    setAuthenticationRecoveryHandler(async () => false);

    await expect(
      apiRequest("/recurso", { authenticated: true }),
    ).rejects.toMatchObject({ status: 401, code: "SESSION_ENDED" });
    expect(fetchSpy).toHaveBeenCalledTimes(1);
  });

  it("401 também na repetição encerra a sessão, sem renovar de novo", async () => {
    await storeLoggedInSession();
    let protectedCalls = 0;
    fetchSpy.mockImplementation(async (url, init) => {
      if (url.endsWith("/recurso")) {
        protectedCalls += 1;
        return jsonResponse(401, {
          success: false,
          error: { code: "AUTH_ACCESS_TOKEN_FAILED", message: "falha" },
        });
      }
      return defaultFetch(url, init);
    });
    const recoveryHandler = jest.fn(() => renewSession().then(() => true));
    const sessionEnded = jest.fn(async () => {});
    setAuthenticationRecoveryHandler(recoveryHandler);
    setSessionEndedHandler(sessionEnded);

    await expect(
      apiRequest("/recurso", { authenticated: true }),
    ).rejects.toMatchObject({ status: 401, code: "SESSION_ENDED" });
    expect(protectedCalls).toBe(2);
    expect(recoveryHandler).toHaveBeenCalledTimes(1);
    expect(refreshCalls()).toHaveLength(1);
    expect(sessionEnded).toHaveBeenCalledTimes(1);
  });

  it("chamada com access token informado (logout) não passa pela recuperação", async () => {
    const handler = jest.fn(async () => true);
    setAuthenticationRecoveryHandler(handler);
    fetchSpy.mockImplementation(async () =>
      jsonResponse(401, {
        success: false,
        error: { code: "AUTH_ACCESS_TOKEN_FAILED", message: "falha" },
      }),
    );

    await expect(
      apiRequest("/auth/logout", {
        method: "POST",
        authenticated: true,
        accessToken: "access-vencido",
      }),
    ).rejects.toMatchObject({ status: 401, code: "AUTH_ACCESS_TOKEN_FAILED" });
    expect(handler).not.toHaveBeenCalled();
    expect(fetchSpy.mock.calls[0][1].headers.Authorization).toBe("Bearer access-vencido");
  });

  it("chamadas não autenticadas não passam pela recuperação", async () => {
    const handler = jest.fn(async () => true);
    setAuthenticationRecoveryHandler(handler);
    fetchSpy.mockImplementation(async () =>
      jsonResponse(401, {
        success: false,
        error: { code: "AUTH_REFRESH_FAILED", message: "falha" },
      }),
    );

    await expect(
      apiRequest("/auth/refresh", { method: "POST", body: { refreshToken: "x" } }),
    ).rejects.toMatchObject({ status: 401, code: "AUTH_REFRESH_FAILED" });
    expect(handler).not.toHaveBeenCalled();
  });
});

describe("estimativa local da sessão (decisão 1)", () => {
  const WINDOW = { sessionInactivityTimeout: 1800, sessionAbsoluteTimeout: 43200 };

  it("sem a janela da TASK-AUTH-015, trata a sessão como encerrada", () => {
    markSessionStarted(0);
    expect(isLocalSessionActive({}, 1000)).toBe(false);
  });

  it("encerra após 30 minutos sem requisição autenticada", () => {
    markSessionStarted(0);
    expect(isLocalSessionActive(WINDOW, 29 * 60 * 1000)).toBe(true);
    expect(isLocalSessionActive(WINDOW, 30 * 60 * 1000)).toBe(false);
  });

  it("encerra após 12 horas desde o login, mesmo com uso contínuo", () => {
    markSessionStarted(0);
    const twelveHours = 12 * 60 * 60 * 1000;
    markAuthenticatedActivity(twelveHours - 1000);
    expect(isLocalSessionActive(WINDOW, twelveHours - 500)).toBe(true);
    expect(isLocalSessionActive(WINDOW, twelveHours)).toBe(false);
  });
});
