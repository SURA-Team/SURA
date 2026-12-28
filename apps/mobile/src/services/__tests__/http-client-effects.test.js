// Efeitos da operação concluída (SPEC-010, D19 e D25): as cinco operações que
// cancelam convites devolvem `effects` ao lado de `data`. Com `withEffects`, o
// cliente HTTP o devolve, sozinho ou com `withEtag`; sem a opção, nada muda.
jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

const { apiRequest } = require("../http/client");

const DATA = Object.freeze({ id: "property-1", status: "inactive" });
const PATH = "/properties/property-1/inactivate";

function respondWith(body, { etag = null } = {}) {
  global.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    headers: { get: (name) => (name === "ETag" ? etag : null) },
    text: async () => JSON.stringify(body),
  }));
}

function request(options) {
  return apiRequest(PATH, { method: "POST", authenticated: true, ...options });
}

afterEach(() => {
  delete global.fetch;
});

describe("apiRequest com `withEffects`", () => {
  it("devolve `data` e o `effects` do envelope", async () => {
    respondWith({ success: true, data: DATA, effects: { cancelledInvitationsCount: 3 } });

    await expect(request({ withEffects: true })).resolves.toEqual({
      data: DATA,
      effects: { cancelledInvitationsCount: 3 },
    });
  });

  it("combina com `withEtag`", async () => {
    respondWith(
      { success: true, data: DATA, effects: { cancelledInvitationsCount: 2 } },
      { etag: '"v3"' },
    );

    await expect(request({ withEtag: true, withEffects: true })).resolves.toEqual({
      data: DATA,
      etag: '"v3"',
      effects: { cancelledInvitationsCount: 2 },
    });
  });

  it.each([
    ["sem o campo", {}],
    ["com o campo nulo", { effects: null }],
    ["com o campo vazio", { effects: {} }],
  ])("%s na resposta, a quantidade é zero", async (_case, extra) => {
    respondWith({ success: true, data: DATA, ...extra });

    await expect(request({ withEffects: true })).resolves.toEqual({
      data: DATA,
      effects: { cancelledInvitationsCount: 0 },
    });
  });

  it("sem a opção, o resultado não muda", async () => {
    respondWith(
      { success: true, data: DATA, effects: { cancelledInvitationsCount: 3 } },
      { etag: '"v3"' },
    );

    await expect(request()).resolves.toEqual(DATA);
    await expect(request({ withEtag: true })).resolves.toEqual({ data: DATA, etag: '"v3"' });
  });
});
