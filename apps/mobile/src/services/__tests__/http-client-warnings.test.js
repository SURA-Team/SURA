// Avisos no nível de topo da resposta (SPEC-013): `transferUser` devolve
// `TransferEnvelope`, com `warnings` ao lado de `data`. Com `withWarnings`, o
// cliente HTTP devolve os dois; sem a opção, continua devolvendo só `data`.
jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

const { apiRequest } = require("../http/client");

function respondWith(body) {
  global.fetch = jest.fn(async () => ({
    ok: true,
    status: 200,
    headers: { get: () => null },
    text: async () => JSON.stringify(body),
  }));
}

afterEach(() => {
  delete global.fetch;
});

describe("apiRequest com `withWarnings`", () => {
  const WARNING = Object.freeze({
    code: "PROPERTY_MANAGERS_LIMIT_REACHED",
    propertyId: "property-21",
    propertyName: "Rede Andrade Belo Horizonte",
  });

  it("devolve `data` e os `warnings` do envelope", async () => {
    respondWith({ success: true, data: { id: "user-1" }, warnings: [WARNING] });

    await expect(
      apiRequest("/users/user-1/transfer", { method: "POST", authenticated: true, withWarnings: true }),
    ).resolves.toEqual({ data: { id: "user-1" }, warnings: [WARNING] });
  });

  it("sem `warnings` na resposta, devolve a lista vazia", async () => {
    respondWith({ success: true, data: { id: "user-1" } });

    await expect(
      apiRequest("/users/user-1/transfer", { method: "POST", authenticated: true, withWarnings: true }),
    ).resolves.toEqual({ data: { id: "user-1" }, warnings: [] });
  });

  it("sem a opção, continua devolvendo só `data`", async () => {
    respondWith({ success: true, data: { id: "user-1" }, warnings: [WARNING] });

    await expect(
      apiRequest("/users/user-1/transfer", { method: "POST", authenticated: true }),
    ).resolves.toEqual({ id: "user-1" });
  });
});
