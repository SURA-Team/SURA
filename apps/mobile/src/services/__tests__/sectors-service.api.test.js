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

  it("a lista de setores envia `status`, `sortBy=name`, `sortOrder`, `page` e `pageSize` (SPEC-006, D2)", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listSectors({
      page: 1,
      pageSize: 10,
      search: "  ",
      filters: { status: "all", presence: "", type: "" },
      sortOrder: "desc",
    });

    expect(apiRequest).toHaveBeenCalledWith(
      "/sectors?page=1&pageSize=10&sortBy=name&sortOrder=desc&status=all",
      { authenticated: true },
    );
  });

  it("ordena pela data de cadastro com `sortBy=createdAt`; sem ordem, não envia nenhuma (AJUSTE-034)", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listSectors({ page: 1, pageSize: 10, sortBy: "createdAt", sortOrder: "desc" });
    expect(apiRequest).toHaveBeenLastCalledWith(
      "/sectors?page=1&pageSize=10&sortBy=createdAt&sortOrder=desc",
      { authenticated: true },
    );

    await api.listSectors({ page: 1, pageSize: 10 });
    expect(apiRequest).toHaveBeenLastCalledWith("/sectors?page=1&pageSize=10", {
      authenticated: true,
    });
  });

  it("sem `status` de quem chama, como em Vínculos, não envia `status`", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listSectors({ page: 1, pageSize: 10 });

    expect(apiRequest).toHaveBeenCalledWith("/sectors?page=1&pageSize=10", {
      authenticated: true,
    });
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

  it("o relatório envia só `status`, `search`, `presence` e `type`, sem página nem ordem (SPEC-006, D2)", async () => {
    apiRequest.mockResolvedValue({ bytes: new Uint8Array(), fileName: "r.csv" });

    await api.exportSectorsReport({
      search: " rece ",
      filters: { status: "all", presence: "hotels", type: "support" },
      page: 2,
      pageSize: 10,
      sortOrder: "desc",
    });

    const [path, options] = apiRequest.mock.calls[0];
    expect(path).toBe("/sectors/report?status=all&search=rece&presence=hotels&type=support");
    expect(options.authenticated).toBe(true);
    expect(path).not.toMatch(/page|sort|token|authorization/i);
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
      withEffects: true,
    });
  });

  // TASK-ORG-013.
  it("cadastra com POST e só nome e tipo", async () => {
    apiRequest.mockResolvedValue({ id: "s1" });

    await api.createSector({ name: "Spa", type: "operational" }, { roles: ["admin"] });

    expect(apiRequest).toHaveBeenCalledWith("/sectors", {
      method: "POST",
      authenticated: true,
      body: { name: "Spa", type: "operational" },
    });
  });

  it("lê o setor com o ETag e edita e inativa com `If-Match` (ADR-017)", async () => {
    apiRequest.mockResolvedValue({ data: { id: "s/1" }, etag: '"3"' });

    await expect(api.getSector("s/1")).resolves.toEqual({ sector: { id: "s/1" }, etag: '"3"' });
    await api.updateSector("s/1", { name: "Spa", type: "support" }, { etag: '"3"' });
    await api.inactivateSector("s/1", { etag: '"4"' });

    expect(apiRequest.mock.calls).toEqual([
      ["/sectors/s%2F1", { authenticated: true, withEtag: true }],
      [
        "/sectors/s%2F1",
        {
          method: "PUT",
          authenticated: true,
          body: { name: "Spa", type: "support" },
          headers: { "If-Match": '"3"' },
          withEtag: true,
        },
      ],
      [
        "/sectors/s%2F1/inactivate",
        {
          method: "POST",
          authenticated: true,
          headers: { "If-Match": '"4"' },
          withEtag: true,
          withEffects: true,
        },
      ],
    ]);
  });

  it("lê e substitui a lista de cargos do setor com `If-Match`", async () => {
    apiRequest.mockResolvedValue({
      data: { sectorId: "s1", jobTitles: [{ id: "j1" }] },
      etag: '"5"',
    });

    await expect(api.getSectorJobTitles("s1")).resolves.toEqual({
      sectorId: "s1",
      jobTitles: [{ id: "j1" }],
      etag: '"5"',
    });
    await api.replaceSectorJobTitles("s1", { jobTitleIds: ["j1", "j2"] }, { etag: '"5"' });

    expect(apiRequest).toHaveBeenLastCalledWith("/sectors/s1/job-titles", {
      method: "PUT",
      authenticated: true,
      body: { jobTitleIds: ["j1", "j2"] },
      headers: { "If-Match": '"5"' },
      withEtag: true,
      withEffects: true,
    });
  });

  it("pede as opções do formulário", async () => {
    apiRequest.mockResolvedValue({ types: [] });

    await api.getSectorFormOptions();

    expect(apiRequest).toHaveBeenCalledWith("/sectors/form-options", { authenticated: true });
  });
});
