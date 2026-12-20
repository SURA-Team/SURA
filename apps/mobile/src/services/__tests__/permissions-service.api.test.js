// Permissões efetivas da Auth API com os mocks desligados (TASK-AUTH-040):
// `getCurrentUserPermissions` (`GET /auth/me/permissions`) pelo cliente HTTP
// real, com o `fetch` simulado. Os papéis da sessão não decidem nada, e a falha
// da consulta não concede nenhuma permissão (*fail closed*).
const mockTokens = { access: "access-1" };

jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => mockTokens.access),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;

const {
  setAuthenticationRecoveryHandler,
  setSessionEndedHandler,
} = require("../http/client");
const {
  PERMISSIONS,
  getUserGrants,
  getUserPermissions,
} = require("../permissions/permissions-service");
const { findPermissionsByRoles } = require("../mocks/fixtures/permissions-fixtures");
const { ROLES } = require("../permissions/roles");

function jsonResponse(status, body) {
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: { get: () => "application/json" },
    text: async () => JSON.stringify(body),
    json: async () => body,
  };
}

function permissionsResponse(permissions) {
  return jsonResponse(200, { success: true, data: { permissions } });
}

function errorResponse(status, code, message = "Falha.") {
  return jsonResponse(status, { success: false, error: { code, message } });
}

beforeEach(() => {
  mockTokens.access = "access-1";
});

afterEach(() => {
  delete global.fetch;
  setAuthenticationRecoveryHandler(null);
  setSessionEndedHandler(null);
});

describe("getUserPermissions com a API real", () => {
  it("chama `GET /api/v1/auth/me/permissions` autenticado e devolve os códigos", async () => {
    global.fetch = jest.fn(async () =>
      permissionsResponse([
        { code: PERMISSIONS.JOB_TITLES_READ },
        { code: PERMISSIONS.PROPERTIES_UPDATE, scope: "property" },
      ]),
    );

    await expect(getUserPermissions({ roles: [ROLES.ADMIN] })).resolves.toEqual([
      PERMISSIONS.JOB_TITLES_READ,
      PERMISSIONS.PROPERTIES_UPDATE,
    ]);

    expect(global.fetch).toHaveBeenCalledTimes(1);
    const [url, init] = global.fetch.mock.calls[0];
    expect(url).toBe(`${API_BASE_URL}/api/v1/auth/me/permissions`);
    expect(init.method).toBe("GET");
    expect(init.headers.Authorization).toBe("Bearer access-1");
    // Os papéis da sessão não vão para o servidor.
    expect(url).not.toContain("admin");
    expect(init.body).toBeUndefined();
  });

  it("não usa a tabela do mock: o `admin` sem `structures.jobTitles.create` não a recebe", async () => {
    expect(findPermissionsByRoles([ROLES.ADMIN])).toContain(PERMISSIONS.JOB_TITLES_CREATE);
    global.fetch = jest.fn(async () =>
      permissionsResponse([{ code: PERMISSIONS.JOB_TITLES_READ }]),
    );

    const permissions = await getUserPermissions({ roles: [ROLES.ADMIN] });

    expect(permissions).toEqual([PERMISSIONS.JOB_TITLES_READ]);
    expect(permissions).not.toContain(PERMISSIONS.JOB_TITLES_CREATE);
  });

  it("uma permissão com escopo entra pelo código, sem repetir", async () => {
    global.fetch = jest.fn(async () =>
      permissionsResponse([
        { code: PERMISSIONS.SECTORS_UPDATE, scope: "sector" },
        { code: PERMISSIONS.SECTORS_UPDATE, scope: "property" },
      ]),
    );

    await expect(getUserPermissions()).resolves.toEqual([PERMISSIONS.SECTORS_UPDATE]);
  });

  it("lista vazia devolve nenhuma permissão", async () => {
    global.fetch = jest.fn(async () => permissionsResponse([]));

    await expect(getUserPermissions({ roles: [ROLES.ADMIN] })).resolves.toEqual([]);
  });

  it("HTTP 401 segue o tratamento de sessão do cliente e não concede nada", async () => {
    const sessionEnded = jest.fn();
    setSessionEndedHandler(sessionEnded);
    setAuthenticationRecoveryHandler(async () => {
      mockTokens.access = "access-2";
      return true;
    });
    global.fetch = jest.fn(async () => errorResponse(401, "AUTH_ACCESS_TOKEN_FAILED"));

    await expect(getUserPermissions({ roles: [ROLES.ADMIN] })).rejects.toMatchObject({
      status: 401,
      code: "SESSION_ENDED",
    });

    // Uma recuperação e uma repetição, depois o encerramento da sessão.
    expect(global.fetch).toHaveBeenCalledTimes(2);
    expect(global.fetch.mock.calls[1][1].headers.Authorization).toBe("Bearer access-2");
    expect(sessionEnded).toHaveBeenCalledTimes(1);
  });

  it("HTTP 401 com o token renovado devolve as permissões da repetição", async () => {
    setAuthenticationRecoveryHandler(async () => {
      mockTokens.access = "access-2";
      return true;
    });
    global.fetch = jest
      .fn()
      .mockResolvedValueOnce(errorResponse(401, "AUTH_ACCESS_TOKEN_FAILED"))
      .mockResolvedValueOnce(permissionsResponse([{ code: PERMISSIONS.FILES_READ }]));

    await expect(getUserPermissions()).resolves.toEqual([PERMISSIONS.FILES_READ]);
  });

  it.each([
    [503, "SERVICE_UNAVAILABLE"],
    [403, "AUTH_PASSWORD_CHANGE_REQUIRED"],
    [404, "NOT_FOUND"],
  ])("HTTP %s (%s) é rejeitado, sem cair na tabela do mock", async (status, code) => {
    global.fetch = jest.fn(async () => errorResponse(status, code));

    await expect(getUserPermissions({ roles: [ROLES.ADMIN] })).rejects.toMatchObject({
      status,
      code,
    });
  });

  it("falha de rede é rejeitada", async () => {
    global.fetch = jest.fn(async () => {
      throw new TypeError("Network request failed");
    });

    await expect(getUserPermissions()).rejects.toMatchObject({ code: "NETWORK_ERROR" });
  });

  it("resposta sem a lista é rejeitada, e não vira lista vazia nem a do mock", async () => {
    global.fetch = jest.fn(async () => jsonResponse(200, { success: true, data: {} }));

    await expect(getUserPermissions({ roles: [ROLES.ADMIN] })).rejects.toMatchObject({
      code: "INVALID_RESPONSE",
    });
  });
});

// SPEC-020, pesquisa D11: as concessões chegam com o escopo, para a interface
// não oferecer a ação fora do alcance; o servidor continua decidindo.
describe("getUserGrants com a API real", () => {
  it("devolve `{ code, scope }`, sem repetir o par, e sem `scope` na concessão irrestrita", async () => {
    global.fetch = jest.fn(async () =>
      permissionsResponse([
        { code: PERMISSIONS.USERS_READ, scope: "property" },
        { code: PERMISSIONS.USERS_READ, scope: "property" },
        { code: PERMISSIONS.USERS_READ },
        { code: PERMISSIONS.FILES_CREATE, scope: "" },
        { code: "" },
        { scope: "sector" },
      ]),
    );

    await expect(getUserGrants()).resolves.toEqual([
      { code: PERMISSIONS.USERS_READ, scope: "property" },
      { code: PERMISSIONS.USERS_READ },
      { code: PERMISSIONS.FILES_CREATE },
    ]);
    expect(global.fetch.mock.calls[0][0]).toBe(`${API_BASE_URL}/api/v1/auth/me/permissions`);
  });

  it("rejeita a resposta sem lista, sem conceder nada (fail closed)", async () => {
    global.fetch = jest.fn(async () => jsonResponse(200, { success: true, data: {} }));

    await expect(getUserGrants()).rejects.toMatchObject({ code: "INVALID_RESPONSE" });
  });

  it("rejeita a falha da consulta", async () => {
    global.fetch = jest.fn(async () =>
      errorResponse(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível."),
    );

    await expect(getUserGrants()).rejects.toMatchObject({ code: "SERVICE_UNAVAILABLE" });
  });
});
