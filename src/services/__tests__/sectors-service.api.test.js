// Chamadas da API real de setores (TASK-ORG-006): caminho sem o prefixo, que o
// cliente acrescenta, query, corpo e `If-Match` de cada operação do contrato
// `estrutura-organizacional.openapi.yaml`.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../sectors/sectors-service.api");

beforeEach(() => {
  apiRequest.mockReset();
});

describe("sectors-service.api", () => {
  it("lista com os filtros na query, sem os vazios", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listSectors({
      page: 2,
      pageSize: 6,
      search: " rec ",
      filters: { presence: "hotels", type: "", status: "inactive" },
    });

    expect(apiRequest).toHaveBeenCalledWith(
      "/sectors?page=2&pageSize=6&status=inactive&search=rec&presence=hotels",
      { authenticated: true },
    );
  });

  it("pede o ranking com a métrica e sem limite infinito", async () => {
    apiRequest.mockResolvedValue({ metric: "properties", items: [], max: 0 });

    await api.getSectorPresenceRanking({ metric: "collaborators", limit: Infinity });

    expect(apiRequest).toHaveBeenCalledWith(
      "/sectors/presence-ranking?metric=collaborators",
      { authenticated: true },
    );
  });

  it("baixa o relatório autenticado, como arquivo, com os filtros da lista (ADR-018)", async () => {
    const file = { bytes: new Uint8Array([0xef, 0xbb, 0xbf]), fileName: "r.csv" };
    apiRequest.mockResolvedValue(file);

    await expect(
      api.exportSectorsReport({ search: "copa", filters: { type: "operational" } }),
    ).resolves.toBe(file);

    const [path, options] = apiRequest.mock.calls[0];
    expect(path).toBe("/sectors/report?search=copa&type=operational");
    expect(options).toEqual({
      authenticated: true,
      responseType: "file",
      accept: "text/csv, application/json",
    });
    // Nenhum token na URL.
    expect(path).not.toMatch(/token|authorization/i);
  });

  it("lê os setores do tipo com o ETag", async () => {
    apiRequest.mockResolvedValue({
      data: { type: "hotel", sectors: [{ id: "s1", name: "Recepção" }] },
      etag: '"7"',
    });

    await expect(api.getPropertyTypeSectors("hotel")).resolves.toEqual({
      type: "hotel",
      sectors: [{ id: "s1", name: "Recepção" }],
      etag: '"7"',
    });
    expect(apiRequest).toHaveBeenCalledWith("/property-types/hotel/sectors", {
      authenticated: true,
      withEtag: true,
    });
  });

  it("substitui com PUT, a lista completa de `sectorIds` e `If-Match` (ADR-017)", async () => {
    apiRequest.mockResolvedValue({ data: { type: "hotel", sectors: [] }, etag: '"8"' });

    const result = await api.replacePropertyTypeSectors(
      "hotel",
      { sectorIds: ["s1", "s2"] },
      { etag: '"7"', roles: ["admin"] },
    );

    expect(result).toEqual({ type: "hotel", sectors: [], etag: '"8"' });
    expect(apiRequest).toHaveBeenCalledWith("/property-types/hotel/sectors", {
      method: "PUT",
      authenticated: true,
      body: { sectorIds: ["s1", "s2"] },
      headers: { "If-Match": '"7"' },
      withEtag: true,
    });
  });
});
