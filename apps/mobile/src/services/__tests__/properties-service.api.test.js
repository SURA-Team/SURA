// Chamadas da API real de propriedades (TASK-ORG-012): caminho, método, corpo
// e `If-Match` de cada operação do contrato `estrutura-organizacional.openapi.yaml`.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../properties/properties-service.api");

beforeEach(() => {
  apiRequest.mockReset();
});

describe("properties-service.api", () => {
  it("lista com os filtros na query, sem os vazios", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listProperties({
      page: 2,
      pageSize: 6,
      search: " sede ",
      filters: { type: "hotel", region: "", status: "inactive" },
    });

    expect(apiRequest).toHaveBeenCalledWith(
      "/properties?page=2&pageSize=6&search=sede&type=hotel&status=inactive",
      { authenticated: true },
    );
  });

  it("ordena pelo nome com sortBy e sortOrder (TASK-ORG-029)", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listProperties({ page: 1, pageSize: 10, sortOrder: "desc" });

    expect(apiRequest).toHaveBeenCalledWith(
      "/properties?page=1&pageSize=10&sortBy=name&sortOrder=desc",
      { authenticated: true },
    );
  });

  it("ordena pela data de cadastro com `sortBy=createdAt`; sem ordem, não envia nenhuma (AJUSTE-034)", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listProperties({ page: 1, pageSize: 10, sortBy: "createdAt", sortOrder: "desc" });
    expect(apiRequest).toHaveBeenLastCalledWith(
      "/properties?page=1&pageSize=10&sortBy=createdAt&sortOrder=desc",
      { authenticated: true },
    );

    await api.listProperties({ page: 1, pageSize: 10 });
    expect(apiRequest).toHaveBeenLastCalledWith("/properties?page=1&pageSize=10", {
      authenticated: true,
    });
  });

  it("consulta com o ETag", async () => {
    apiRequest.mockResolvedValue({ data: { id: "p 1" }, etag: '"v1"' });

    await expect(api.getProperty("p 1")).resolves.toEqual({
      property: { id: "p 1" },
      etag: '"v1"',
    });
    expect(apiRequest).toHaveBeenCalledWith("/properties/p%201", {
      authenticated: true,
      withEtag: true,
    });
  });

  it("lista os colaboradores vinculados com página e busca (SPEC-018)", async () => {
    const page = { items: [{ id: "user-1" }], pagination: { totalItems: 1 } };
    apiRequest.mockResolvedValue(page);

    await expect(
      api.listPropertyLinkedUsers("p 1", { page: 2, pageSize: 10, search: " ana " }),
    ).resolves.toEqual(page);
    await api.listPropertyLinkedUsers("p1", { pageSize: 10 });

    expect(apiRequest.mock.calls).toEqual([
      ["/properties/p%201/linked-users?page=2&pageSize=10&search=ana", { authenticated: true }],
      ["/properties/p1/linked-users?page=1&pageSize=10", { authenticated: true }],
    ]);
  });

  it("busca responsáveis em `/properties/managers`", async () => {
    apiRequest.mockResolvedValue({ items: [] });

    await api.listPropertyManagers({ query: "ana", limit: 8 });

    expect(apiRequest).toHaveBeenCalledWith(
      "/properties/managers?query=ana&limit=8",
      { authenticated: true },
    );
  });

  it("cadastra com POST e o corpo do contrato", async () => {
    const input = { name: "Sede", type: "headquarters" };
    apiRequest.mockResolvedValue({ id: "p1" });

    await api.createProperty(input, { roles: ["admin"] });

    expect(apiRequest).toHaveBeenCalledWith("/properties", {
      method: "POST",
      authenticated: true,
      body: input,
    });
  });

  it("edita com PUT e `If-Match`", async () => {
    apiRequest.mockResolvedValue({ data: { id: "p1" }, etag: '"v2"' });

    const result = await api.updateProperty("p1", { name: "Novo" }, { etag: '"v1"' });

    expect(result).toEqual({ property: { id: "p1" }, etag: '"v2"' });
    expect(apiRequest).toHaveBeenCalledWith("/properties/p1", {
      method: "PUT",
      authenticated: true,
      body: { name: "Novo" },
      headers: { "If-Match": '"v1"' },
      withEtag: true,
    });
  });

  it("consulta o endereço do CEP no Serviço de Estrutura Organizacional (SPEC-005, D6)", async () => {
    const address = {
      postalCode: "80010000",
      street: "Rua XV de Novembro",
      district: "Centro",
      city: "Curitiba",
      stateCode: "PR",
    };
    apiRequest.mockResolvedValue(address);

    await expect(api.lookupPropertyAddress("80010-000")).resolves.toEqual(address);
    expect(apiRequest).toHaveBeenCalledWith(
      "/properties/address-lookup?postalCode=80010-000",
      { authenticated: true },
    );
  });

  it("inativa com POST sem corpo e `If-Match`", async () => {
    apiRequest.mockResolvedValue({ data: { id: "p1" }, etag: '"v3"' });

    await api.inactivateProperty("p1", { etag: '"v2"' });

    expect(apiRequest).toHaveBeenCalledWith("/properties/p1/inactivate", {
      method: "POST",
      authenticated: true,
      headers: { "If-Match": '"v2"' },
      withEtag: true,
      withEffects: true,
    });
  });
});
