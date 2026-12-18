import { MOCK_PASSWORD, MOCK_VALID_RESET_CODE } from "../mocks/fixtures/auth-fixtures";

jest.mock("../storage/device-identifier", () => ({
  getOrCreateDeviceIdentifier: jest.fn(async () => "identificador-do-aparelho"),
}));

// Modo mock, sem URL de API configurada: nenhuma chamada de rede pode acontecer
// e nenhum fluxo pode depender de EXPO_PUBLIC_API_BASE_URL.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
delete process.env.EXPO_PUBLIC_API_BASE_URL;

const {
  forgotPassword,
  login,
  refreshSession,
  resetPassword,
  verifyPasswordCode,
} = require("../auth/auth-service");
const { listProperties } = require("../properties/properties-service");
const { getUserPermissions } = require("../permissions/permissions-service");
const {
  exportSectorsReport,
  getPropertyTypeSectors,
  getSectorPresenceRanking,
  listSectors,
} = require("../sectors/sectors-service");
const {
  getPropertySector,
  getPropertySectorManagers,
  listPropertySectorCollaborators,
  replacePropertySectorManagers,
} = require("../property-sectors/property-sectors-service");
const {
  exportPropertySectorHistory,
  listJobTitleHistory,
  listPropertyHistory,
  listPropertySectorHistory,
  listSectorHistory,
} = require("../history/history-service");
const { MOCK_JOB_TITLES } = require("../mocks/fixtures/job-titles-fixtures");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const { sectorRefsOfType } = require("../mocks/property-type-sectors-store");
const { listJobTitles } = require("../job-titles/job-titles-service");
const { getUserFilterOptions, listUsers } = require("../users/users-service");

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
    const session = await login({
      email: "admin@sura.test",
      password: MOCK_PASSWORD,
    });
    expect(session).toMatchObject({ user: { email: "admin@sura.test" } });

    await expect(
      refreshSession({ refreshToken: session.refreshToken }),
    ).resolves.toBeTruthy();

    await expect(
      login({ email: "admin@sura.test", password: "errada" }),
    ).rejects.toMatchObject({ status: 401 });

    await expect(
      forgotPassword({ email: "qualquer@exemplo.com" }),
    ).resolves.toBeTruthy();

    const { resetToken } = await verifyPasswordCode({
      email: "qualquer@exemplo.com",
      code: MOCK_VALID_RESET_CODE,
    });

    await expect(
      resetPassword({ resetToken, newPassword: "NovaSenha@1" }),
    ).resolves.toBeTruthy();

    await expect(listProperties({ page: 2, search: "rede" })).resolves.toBeTruthy();
    await expect(getUserPermissions()).resolves.toBeTruthy();
    await expect(listSectors({ search: "rec" })).resolves.toBeTruthy();
    await expect(getSectorPresenceRanking()).resolves.toBeTruthy();
    await expect(exportSectorsReport()).resolves.toBeTruthy();
    await expect(getPropertyTypeSectors("hotel")).resolves.toBeTruthy();

    // Setor na propriedade (SPEC-009, T019).
    const property = MOCK_PROPERTIES.find((item) => item.status !== "inactive");
    const sectorId = sectorRefsOfType(property.type)[0].id;
    await expect(getPropertySector(property.id, sectorId)).resolves.toBeTruthy();
    const { etag } = await getPropertySectorManagers(property.id, sectorId);
    await expect(
      listPropertySectorCollaborators(property.id, sectorId, { search: "a" }),
    ).resolves.toBeTruthy();
    await expect(
      replacePropertySectorManagers(property.id, sectorId, { managers: [] }, { etag, roles: ["admin"] }),
    ).resolves.toBeTruthy();
    // Histórico da estrutura (SPEC-012, T046).
    const admin = { roles: ["admin"] };
    await expect(listPropertyHistory(property.id, {}, admin)).resolves.toBeTruthy();
    await expect(listSectorHistory(sectorId, {}, admin)).resolves.toBeTruthy();
    await expect(listJobTitleHistory(MOCK_JOB_TITLES[0].id, {}, admin)).resolves.toBeTruthy();
    await expect(
      listPropertySectorHistory(property.id, sectorId, {}, admin),
    ).resolves.toBeTruthy();
    await expect(
      exportPropertySectorHistory(property.id, sectorId, {}, admin),
    ).resolves.toBeTruthy();
    await expect(listJobTitles({}, { roles: ["admin"] })).resolves.toBeTruthy();
    await expect(listUsers({}, { roles: ["admin"] })).resolves.toBeTruthy();
    await expect(getUserFilterOptions()).resolves.toBeTruthy();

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

  it("chama o endpoint POST /api/v1/auth/login quando os mocks estão desligados", async () => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test/";

    const fetchSpy = jest.fn(async () => ({
      ok: true,
      status: 200,
      text: async () =>
        JSON.stringify({
          success: true,
          data: {
            accessToken: "token-da-api",
            refreshToken: "refresh-da-api",
            tokenType: "Bearer",
            expiresIn: 900,
            refreshExpiresIn: 604800,
            sessionInactivityTimeout: 1800,
            sessionAbsoluteTimeout: 43200,
            user: { id: "api-1", email: "api@sura.test" },
          },
        }),
    }));
    globalThis.fetch = fetchSpy;

    const session = await login({
      email: "api@sura.test",
      password: "qualquer",
    });

    expect(fetchSpy).toHaveBeenCalledTimes(1);
    // O prefixo /api/v1 vem da configuração, e não da URL base nem do serviço.
    expect(fetchSpy.mock.calls[0][0]).toBe("https://api.sura.test/api/v1/auth/login");
    expect(fetchSpy.mock.calls[0][1]).toMatchObject({ method: "POST" });
    // Corpo em camelCase, com o identificador de dispositivo.
    expect(JSON.parse(fetchSpy.mock.calls[0][1].body)).toEqual({
      email: "api@sura.test",
      password: "qualquer",
      deviceIdentifier: "identificador-do-aparelho",
    });
    expect(session).toMatchObject({
      accessToken: "token-da-api",
      refreshToken: "refresh-da-api",
      refreshExpiresIn: 604800,
      sessionInactivityTimeout: 1800,
      sessionAbsoluteTimeout: 43200,
      user: { id: "api-1", email: "api@sura.test", roles: [] },
    });
  });

  it("chama POST /api/v1/auth/refresh com o refresh token em camelCase", async () => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

    const fetchSpy = jest.fn(async () => ({
      ok: true,
      status: 200,
      text: async () =>
        JSON.stringify({
          success: true,
          data: {
            accessToken: "access-novo",
            refreshToken: "refresh-novo",
            tokenType: "Bearer",
            expiresIn: 900,
            refreshExpiresIn: 604800,
          },
        }),
    }));
    globalThis.fetch = fetchSpy;

    const session = await refreshSession({ refreshToken: "refresh-antigo" });

    expect(fetchSpy.mock.calls[0][0]).toBe("https://api.sura.test/api/v1/auth/refresh");
    expect(fetchSpy.mock.calls[0][1].headers.Authorization).toBeUndefined();
    expect(JSON.parse(fetchSpy.mock.calls[0][1].body)).toEqual({
      refreshToken: "refresh-antigo",
    });
    expect(session).toMatchObject({
      accessToken: "access-novo",
      refreshToken: "refresh-novo",
      user: null,
    });
  });

  it("chama POST /api/v1/auth/password/verify-code com e-mail e código", async () => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

    const fetchSpy = jest.fn(async () => ({
      ok: true,
      status: 200,
      text: async () =>
        JSON.stringify({
          success: true,
          data: { resetToken: "token-opaco", expiresIn: 600 },
        }),
    }));
    globalThis.fetch = fetchSpy;

    const result = await verifyPasswordCode({ email: " api@sura.test ", code: "123456" });

    expect(fetchSpy.mock.calls[0][0]).toBe(
      "https://api.sura.test/api/v1/auth/password/verify-code",
    );
    expect(JSON.parse(fetchSpy.mock.calls[0][1].body)).toEqual({
      email: "api@sura.test",
      code: "123456",
    });
    expect(result).toEqual({ resetToken: "token-opaco", expiresIn: 600 });
  });

  it("recusa URL base com caminho, sem chamar a rede nem duplicar /api/v1", async () => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    process.env.EXPO_PUBLIC_API_BASE_URL = "http://localhost:8000/api/v1";

    const fetchSpy = jest.fn();
    globalThis.fetch = fetchSpy;

    await expect(
      login({ email: "api@sura.test", password: "qualquer" }),
    ).rejects.toThrow("sem caminho");
    expect(fetchSpy).not.toHaveBeenCalled();
  });
});
