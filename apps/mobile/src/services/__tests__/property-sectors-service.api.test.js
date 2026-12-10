// Chamadas da API real do setor na propriedade (SPEC-009, T019): caminho sem o
// prefixo, que o cliente acrescenta, query, corpo e `If-Match` de cada operação
// do contrato `estrutura-organizacional.openapi.yaml`.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../property-sectors/property-sectors-service.api");

beforeEach(() => {
  apiRequest.mockReset();
});

describe("property-sectors-service.api", () => {
  it("lê o detalhe do setor na propriedade com o ETag da lista", async () => {
    apiRequest.mockResolvedValue({
      data: {
        property: { id: "p 1", name: "Hotel Lapa" },
        sector: { id: "s/1", name: "Recepção" },
        managers: [],
        collaboratorsCount: 3,
        linkStatus: "withCollaborators",
        reference: { source: "property" },
      },
      etag: '"v2"',
    });

    await expect(api.getPropertySector("p 1", "s/1")).resolves.toMatchObject({
      sector: { id: "s/1", name: "Recepção" },
      collaboratorsCount: 3,
      etag: '"v2"',
    });
    // Os identificadores vão codificados no caminho.
    expect(apiRequest).toHaveBeenCalledWith("/properties/p%201/sectors/s%2F1", {
      authenticated: true,
      withEtag: true,
    });
  });

  it("lê a lista de responsáveis com o ETag", async () => {
    apiRequest.mockResolvedValue({
      data: { propertyId: "p1", sectorId: "s1", managers: [{ id: "u1", primary: true }] },
      etag: '"v3"',
    });

    await expect(api.getPropertySectorManagers("p1", "s1")).resolves.toEqual({
      propertyId: "p1",
      sectorId: "s1",
      managers: [{ id: "u1", primary: true }],
      etag: '"v3"',
    });
    expect(apiRequest).toHaveBeenCalledWith("/properties/p1/sectors/s1/managers", {
      authenticated: true,
      withEtag: true,
    });
  });

  it("troca com PUT, a lista completa `{userId, primary}` e `If-Match` (ADR-017)", async () => {
    apiRequest.mockResolvedValue({ data: { managers: [] }, etag: '"v4"' });

    const result = await api.replacePropertySectorManagers(
      "p1",
      "s1",
      {
        managers: [
          { userId: "u1", name: "Ana", jobTitleName: "Recepcionista", primary: true },
          { userId: "u2", name: "Bia" },
        ],
      },
      { etag: '"v3"' },
    );

    expect(apiRequest).toHaveBeenCalledWith("/properties/p1/sectors/s1/managers", {
      method: "PUT",
      authenticated: true,
      // Só o identificador e o principal vão ao servidor, sem o nome nem o cargo.
      body: {
        managers: [
          { userId: "u1", primary: true },
          { userId: "u2", primary: false },
        ],
      },
      headers: { "If-Match": '"v3"' },
      withEtag: true,
    });
    expect(result.etag).toBe('"v4"');
  });

  it("envia a lista vazia e, sem ETag, não manda `If-Match`", async () => {
    apiRequest.mockResolvedValue({ data: { managers: [] }, etag: '"v2"' });

    await api.replacePropertySectorManagers("p1", "s1", { managers: [] });

    const [, options] = apiRequest.mock.calls[0];
    expect(options.body).toEqual({ managers: [] });
    expect(options.headers).toBeUndefined();
  });

  it("lista os colaboradores do setor com página, tamanho, setor e busca", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listPropertySectorCollaborators("p1", "s1", {
      page: 2,
      pageSize: 10,
      search: " érica ",
    });

    expect(apiRequest).toHaveBeenCalledWith(
      "/properties/p1/linked-users?page=2&pageSize=10&sectorId=s1&search=%C3%A9rica",
      { authenticated: true },
    );
  });

  it("sem busca, não manda `search`", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listPropertySectorCollaborators("p1", "s1", { search: "  " });

    expect(apiRequest).toHaveBeenCalledWith(
      "/properties/p1/linked-users?page=1&sectorId=s1",
      { authenticated: true },
    );
  });
});
