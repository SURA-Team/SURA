import { MOCK_PASSWORD, MOCK_VALID_RESET_TOKEN } from "../mocks/fixtures/auth-fixtures";

// Modo mock, sem URL de API configurada: nenhuma chamada de rede pode acontecer
// e nenhum fluxo pode depender de EXPO_PUBLIC_API_BASE_URL.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
delete process.env.EXPO_PUBLIC_API_BASE_URL;

const {
  forgotPassword,
  login,
  resetPassword,
} = require("../auth/auth-service");
const { listProperties } = require("../properties/properties-service");
const { getUserPermissions } = require("../permissions/permissions-service");
const {
  getSectorPresenceRanking,
  listSectors,
} = require("../sectors/sectors-service");

describe("modo mock não executa rede", () => {
  let fetchSpy;
  let xhrOpenSpy;

  beforeEach(() => {
    fetchSpy = jest.fn(() => {
      throw new Error("fetch não deve ser chamado no modo mock.");
    });
    globalThis.fetch = fetchSpy;

    xhrOpenSpy = jest.fn(() => {
      throw new Error("XMLHttpRequest não deve ser usado no modo mock.");
    });
    if (globalThis.XMLHttpRequest) {
      jest
        .spyOn(globalThis.XMLHttpRequest.prototype, "open")
        .mockImplementation(xhrOpenSpy);
    }
  });

  afterEach(() => {
    jest.restoreAllMocks();
    delete globalThis.fetch;
  });

  it("percorre todos os fluxos offline sem chamar fetch", async () => {
    await expect(
      login({ email: "admin@sura.test", password: MOCK_PASSWORD }),
    ).resolves.toMatchObject({ user: { email: "admin@sura.test" } });

    await expect(
      login({ email: "admin@sura.test", password: "errada" }),
    ).rejects.toMatchObject({ status: 401 });

    await expect(
      forgotPassword({ email: "qualquer@exemplo.com" }),
    ).resolves.toBeTruthy();

    await expect(
      resetPassword({
        resetToken: MOCK_VALID_RESET_TOKEN,
        newPassword: "nova-senha-123",
      }),
    ).resolves.toBeTruthy();

    await expect(listProperties({ page: 2, search: "rede" })).resolves.toBeTruthy();
    await expect(getUserPermissions()).resolves.toBeTruthy();
    await expect(listSectors({ search: "rec" })).resolves.toBeTruthy();
    await expect(getSectorPresenceRanking()).resolves.toBeTruthy();

    expect(fetchSpy).not.toHaveBeenCalled();
    expect(xhrOpenSpy).not.toHaveBeenCalled();
  });

  it("não exige EXPO_PUBLIC_API_BASE_URL", async () => {
    expect(process.env.EXPO_PUBLIC_API_BASE_URL).toBeUndefined();

    await expect(
      login({ email: "admin@sura.test", password: MOCK_PASSWORD }),
    ).resolves.toBeTruthy();
  });
});

describe("modo real continua usando a API", () => {
  const originalUseMocks = process.env.EXPO_PUBLIC_USE_MOCKS;
  const originalBaseUrl = process.env.EXPO_PUBLIC_API_BASE_URL;

  afterEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = originalUseMocks;

    if (originalBaseUrl === undefined) {
      delete process.env.EXPO_PUBLIC_API_BASE_URL;
    } else {
      process.env.EXPO_PUBLIC_API_BASE_URL = originalBaseUrl;
    }

    jest.restoreAllMocks();
    delete globalThis.fetch;
  });

  it("chama o endpoint POST /auth/login quando os mocks estão desligados", async () => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test/";

    const fetchSpy = jest.fn(async () => ({
      ok: true,
      status: 200,
      text: async () =>
        JSON.stringify({
          AccessToken: "token-da-api",
          TokenType: "Bearer",
          User: { Id: "api-1", Email: "api@sura.test" },
        }),
    }));
    globalThis.fetch = fetchSpy;

    const session = await login({
      email: "api@sura.test",
      password: "qualquer",
    });

    expect(fetchSpy).toHaveBeenCalledTimes(1);
    expect(fetchSpy.mock.calls[0][0]).toBe("https://api.sura.test/auth/login");
    expect(fetchSpy.mock.calls[0][1]).toMatchObject({ method: "POST" });
    expect(JSON.parse(fetchSpy.mock.calls[0][1].body)).toEqual({
      Email: "api@sura.test",
      Password: "qualquer",
    });
    expect(session).toMatchObject({
      accessToken: "token-da-api",
      user: { id: "api-1", email: "api@sura.test" },
    });
  });
});
