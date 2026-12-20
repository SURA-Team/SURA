// Consultas prévias e `effects` no modo API (SPEC-010, FR-017, D16, D19 e D25),
// pelas fachadas e pelo cliente HTTP real, com `fetch` simulado: caminho, query
// e o que cada função devolve, conforme o contrato
// `estrutura-organizacional.openapi.yaml`.
jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

const jobTitles = require("../job-titles/job-titles-service");
const properties = require("../properties/properties-service");
const sectors = require("../sectors/sectors-service");

const API = "https://api.sura.test/api/v1";
const EFFECTS = Object.freeze({ cancelledInvitationsCount: 2 });

function respondWith(body, { status = 200, etag = null } = {}) {
  global.fetch = jest.fn(async () => ({
    ok: status < 400,
    status,
    headers: { get: (name) => (name === "ETag" ? etag : null) },
    text: async () => JSON.stringify(body),
  }));
}

afterEach(() => {
  delete global.fetch;
});

const IMPACT_QUERIES = [
  [
    "getPropertyInactivationImpact",
    () => properties.getPropertyInactivationImpact("p/1", { roles: ["admin"] }),
    "/properties/p%2F1/inactivation-impact",
    "PROPERTY_HAS_LINKED_USERS",
    { linkedUsersCount: 120, effects: { pendingInvitationsCount: 3 } },
  ],
  [
    "getSectorInactivationImpact",
    () => sectors.getSectorInactivationImpact("s/1", { roles: ["admin"] }),
    "/sectors/s%2F1/inactivation-impact",
    "SECTOR_HAS_LINKED_USERS",
    { propertyTypes: ["hotel"], effects: { pendingInvitationsCount: 1, removedJobTitlesCount: 3 } },
  ],
  [
    "getJobTitleInactivationImpact",
    () => jobTitles.getJobTitleInactivationImpact("j/1", { roles: ["admin"] }),
    "/job-titles/j%2F1/inactivation-impact",
    "JOB_TITLE_HAS_LINKED_USERS",
    { linkedUsersCount: 15, effects: { pendingInvitationsCount: 1, subordinatesCount: 2 } },
  ],
  [
    "getPropertyTypeSectorsRemovalImpact",
    () =>
      sectors.getPropertyTypeSectorsRemovalImpact(
        "hotel",
        { sectorIds: ["sector-a", "sector&b"] },
        { roles: ["admin"] },
      ),
    "/property-types/hotel/sectors/removal-impact?sectorId=sector-a&sectorId=sector%26b",
    "SECTOR_HAS_LINKED_USERS",
    {
      sectors: [
        {
          id: "sector-a",
          name: "Recepção",
          properties: [
            {
              id: "property-1",
              name: "Sede Curitiba",
              linkedUsersCount: 12,
              effects: { pendingInvitationsCount: 1 },
            },
          ],
        },
      ],
      effects: { pendingInvitationsCount: 3 },
    },
  ],
  [
    "getSectorJobTitlesRemovalImpact",
    () =>
      sectors.getSectorJobTitlesRemovalImpact(
        "s/1",
        { jobTitleIds: ["job-title-a", "job-title-b"] },
        { roles: ["admin"] },
      ),
    "/sectors/s%2F1/job-titles/removal-impact?jobTitleId=job-title-a&jobTitleId=job-title-b",
    "JOB_TITLE_HAS_LINKED_USERS",
    {
      jobTitles: [
        {
          id: "job-title-a",
          name: "Concierge",
          linkedUsersCount: 4,
          effects: { pendingInvitationsCount: 2 },
        },
      ],
      effects: { pendingInvitationsCount: 5 },
    },
  ],
];

describe("consultas prévias (modo API)", () => {
  it.each(IMPACT_QUERIES)(
    "%s faz o GET do contrato e devolve `{ blocked, code, details }`",
    async (_name, query, path, code, details) => {
      respondWith({ success: true, data: { blocked: true, code, details } });

      await expect(query()).resolves.toEqual({ blocked: true, code, details });

      expect(global.fetch).toHaveBeenCalledTimes(1);
      const [url, options] = global.fetch.mock.calls[0];
      expect(url).toBe(`${API}${path}`);
      expect(options).toMatchObject({
        method: "GET",
        headers: { Authorization: "Bearer access-1" },
      });
      expect(options.body).toBeUndefined();
    },
  );

  it("sem bloqueio, devolve `code` nulo e os efeitos", async () => {
    const impact = {
      blocked: false,
      code: null,
      details: { linkedUsersCount: 0, effects: { pendingInvitationsCount: 2 } },
    };
    respondWith({ success: true, data: impact });

    await expect(properties.getPropertyInactivationImpact("p1")).resolves.toEqual(impact);
  });

  it.each(IMPACT_QUERIES)("%s repassa o 503 do servidor", async (_name, query) => {
    respondWith(
      {
        success: false,
        error: { code: "SERVICE_UNAVAILABLE", message: "Serviço temporariamente indisponível." },
      },
      { status: 503 },
    );

    await expect(query()).rejects.toMatchObject({ status: 503, code: "SERVICE_UNAVAILABLE" });
  });
});

const ACTIONS = [
  [
    "inactivateProperty",
    () => properties.inactivateProperty("p1", { etag: '"v1"' }),
    { id: "p1", status: "inactive" },
    (data) => ({ property: data, etag: '"v2"' }),
  ],
  [
    "inactivateSector",
    () => sectors.inactivateSector("s1", { etag: '"v1"' }),
    { id: "s1", status: "inactive" },
    (data) => ({ sector: data, etag: '"v2"' }),
  ],
  [
    "inactivateJobTitle",
    () => jobTitles.inactivateJobTitle("j1"),
    { id: "j1", status: "inactive" },
    (data) => data,
  ],
  [
    "replacePropertyTypeSectors",
    () => sectors.replacePropertyTypeSectors("hotel", { sectorIds: [] }, { etag: '"v1"' }),
    { type: "hotel", sectors: [] },
    (data) => ({ ...data, etag: '"v2"' }),
  ],
  [
    "replaceSectorJobTitles",
    () => sectors.replaceSectorJobTitles("s1", { jobTitleIds: [] }, { etag: '"v1"' }),
    { sectorId: "s1", jobTitles: [] },
    (data) => ({ ...data, etag: '"v2"' }),
  ],
];

describe("`effects` na resposta das cinco ações (modo API)", () => {
  it.each(ACTIONS)(
    "%s acrescenta `effects` sem mudar o resto do resultado",
    async (_name, act, data, expected) => {
      respondWith({ success: true, data, effects: EFFECTS }, { etag: '"v2"' });

      await expect(act()).resolves.toEqual({ ...expected(data), effects: EFFECTS });
    },
  );

  it.each(ACTIONS)("%s trata a resposta sem `effects` como zero", async (_name, act, data, expected) => {
    respondWith({ success: true, data }, { etag: '"v2"' });

    await expect(act()).resolves.toEqual({
      ...expected(data),
      effects: { cancelledInvitationsCount: 0 },
    });
  });
});
