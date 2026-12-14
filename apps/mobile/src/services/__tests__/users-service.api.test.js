// Chamadas da API real de usuários (TASK-USER-005, TASK-USER-006 e
// TASK-USER-007): caminho sem o prefixo, que o cliente acrescenta, query e corpo
// de cada operação do contrato `usuarios.openapi.yaml`, e as opções montadas a
// partir de Estrutura Organizacional.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../users/users-service.api");

beforeEach(() => {
  apiRequest.mockReset();
});

function page(items, { totalItems = items.length, totalPages = 1 } = {}) {
  return { items, pagination: { page: 1, pageSize: 100, totalItems, totalPages } };
}

describe("users-service.api", () => {
  it("lista com busca e filtros na query, sem os vazios e sem o contexto", async () => {
    apiRequest.mockResolvedValue(page([]));

    await api.listUsers(
      {
        page: 2,
        search: " ana ",
        filters: { status: "active", propertyId: "property-1", role: "", createdFrom: "2026-10-01" },
      },
      { roles: ["admin"], userId: "user-1" },
    );

    expect(apiRequest).toHaveBeenCalledWith(
      "/users?page=2&pageSize=6&search=ana&status=active&propertyId=property-1&createdFrom=2026-10-01",
      { authenticated: true },
    );
  });

  it("pede o convite pendente numa só consulta, com a ordem escolhida", async () => {
    const response = page([{ id: "u2", email: "zeca@exemplo.com" }], { totalItems: 7 });
    apiRequest.mockResolvedValue(response);

    const result = await api.listUsers({
      pageSize: 10,
      filters: { status: "pendingInvitation" },
      sortBy: "createdAt",
      sortOrder: "desc",
    });

    expect(apiRequest.mock.calls).toEqual([
      [
        "/users?page=1&pageSize=10&status=pendingInvitation&sortBy=createdAt&sortOrder=desc",
        { authenticated: true },
      ],
    ]);
    expect(result).toBe(response);
  });

  it("consulta, inativa com o motivo e convida", async () => {
    apiRequest.mockResolvedValue({});
    const input = {
      email: "nova@exemplo.com",
      officialLink: { propertyId: "p1", sectorId: "s1", jobTitleId: "j1" },
      admissionDate: "2026-10-01",
    };

    await api.getUser("user 1");
    await api.inactivateUser("user-1", { reason: "Desligamento" });
    await api.inviteUser(input);

    expect(apiRequest.mock.calls).toEqual([
      ["/users/user%201", { authenticated: true }],
      [
        "/users/user-1/inactivate",
        { method: "POST", authenticated: true, body: { reason: "Desligamento" } },
      ],
      ["/users/invitations", { method: "POST", authenticated: true, body: input }],
    ]);
  });

  it("transfere com `roles` só quando ele vem (TASK-USER-018)", async () => {
    apiRequest.mockResolvedValue({});

    await api.transferUser("user-1", { propertyId: "p2", sectorId: "s2", jobTitleId: "j1" });
    await api.transferUser("user-1", {
      propertyId: "p2",
      sectorId: "s2",
      jobTitleId: "j2",
      roles: ["recepcao"],
    });

    expect(apiRequest.mock.calls).toEqual([
      [
        "/users/user-1/transfer",
        {
          method: "POST",
          authenticated: true,
          body: { propertyId: "p2", sectorId: "s2", jobTitleId: "j1" },
          withWarnings: true,
        },
      ],
      [
        "/users/user-1/transfer",
        {
          method: "POST",
          authenticated: true,
          body: { propertyId: "p2", sectorId: "s2", jobTitleId: "j2", roles: ["recepcao"] },
          withWarnings: true,
        },
      ],
    ]);
  });

  // SPEC-013: `primaryManagers` opcional, repassado como veio, e os avisos de
  // `TransferEnvelope.warnings`, no nível de topo da resposta.
  it("transfere com `primaryManagers` quando ele vem e devolve o usuário e os avisos", async () => {
    const warnings = [
      { code: "PROPERTY_MANAGERS_LIMIT_REACHED", propertyId: "p2", propertyName: "Hotel Centro" },
    ];
    apiRequest.mockResolvedValue({ data: { id: "user-1" }, warnings });
    const primaryManagers = [{ propertyId: "p1", userId: "user-14" }];

    const result = await api.transferUser("user-1", {
      propertyId: "p2",
      sectorId: "s2",
      jobTitleId: "j1",
      primaryManagers,
    });

    expect(result).toEqual({ user: { id: "user-1" }, warnings });
    expect(apiRequest).toHaveBeenCalledWith("/users/user-1/transfer", {
      method: "POST",
      authenticated: true,
      body: { propertyId: "p2", sectorId: "s2", jobTitleId: "j1", primaryManagers },
      withWarnings: true,
    });
  });

  it("sem avisos na resposta, devolve a lista vazia", async () => {
    apiRequest.mockResolvedValue({ data: { id: "user-1" }, warnings: [] });

    await expect(
      api.transferUser("user-1", { propertyId: "p2", sectorId: "s2", jobTitleId: "j1" }),
    ).resolves.toEqual({ user: { id: "user-1" }, warnings: [] });
  });

  it("inativa com `primaryManagers` quando ele vem (SPEC-013)", async () => {
    apiRequest.mockResolvedValue({});
    const primaryManagers = [{ propertyId: "p1", userId: "user-14" }];

    await api.inactivateUser("user-1", { reason: "Desligamento", primaryManagers });

    expect(apiRequest).toHaveBeenCalledWith("/users/user-1/inactivate", {
      method: "POST",
      authenticated: true,
      body: { reason: "Desligamento", primaryManagers },
    });
  });

  it("reativa com o vínculo no corpo e a chave em `Idempotency-Key` (SPEC-016, cenário 1.1)", async () => {
    const reactivated = { id: "user/1", status: "active" };
    apiRequest.mockResolvedValue(reactivated);
    const officialLink = { propertyId: "p1", sectorId: "s1", jobTitleId: "j1" };

    await expect(api.reactivateUser("user/1", { officialLink }, "chave-1")).resolves.toBe(
      reactivated,
    );

    expect(apiRequest).toHaveBeenCalledWith("/users/user%2F1/reactivate", {
      method: "POST",
      authenticated: true,
      headers: { "Idempotency-Key": "chave-1" },
      body: { officialLink },
    });
  });

  it("lista, reenvia e cancela convites", async () => {
    apiRequest.mockResolvedValue({});

    await api.listInvitations({ pageSize: 1, status: "invited" });
    await api.resendInvitation("user-2");
    await api.cancelInvitation("user-2");

    expect(apiRequest.mock.calls).toEqual([
      ["/users/invitations?page=1&pageSize=1&status=invited", { authenticated: true }],
      ["/users/user-2/invitation/resend", { method: "POST", authenticated: true }],
      ["/users/user-2/invitation/cancel", { method: "POST", authenticated: true }],
    ]);
  });

  it("monta os filtros com todas as páginas de Estrutura Organizacional", async () => {
    apiRequest.mockImplementation(async (path) => {
      if (path.startsWith("/properties?page=1")) {
        return page([{ id: "p2", name: "Sede Recife" }], { totalPages: 2 });
      }
      if (path.startsWith("/properties?page=2")) {
        return page([{ id: "p1", name: "Hotel Curitiba" }], { totalPages: 2 });
      }
      if (path.startsWith("/sectors")) return page([{ id: "s1", name: "Recepção", type: "x" }]);
      return page([{ id: "j1", name: "Recepcionista", status: "active" }]);
    });

    await expect(api.getUserFilterOptions()).resolves.toEqual({
      properties: [
        { id: "p1", name: "Hotel Curitiba" },
        { id: "p2", name: "Sede Recife" },
      ],
      sectors: [{ id: "s1", name: "Recepção" }],
      jobTitles: [{ id: "j1", name: "Recepcionista" }],
    });
    expect(apiRequest.mock.calls.map(([path]) => path)).toEqual([
      "/properties?page=1&pageSize=100",
      "/sectors?page=1&pageSize=100",
      "/job-titles?page=1&pageSize=100",
      "/properties?page=2&pageSize=100",
    ]);
  });

  it("omite o filtro cuja listagem foi recusada por permissão", async () => {
    const forbidden = Object.assign(new Error("Sem permissão."), { status: 403, code: "FORBIDDEN" });
    apiRequest.mockImplementation(async (path) => {
      if (path.startsWith("/job-titles")) throw forbidden;
      return page([{ id: "x1", name: "Item" }]);
    });

    const options = await api.getUserFilterOptions();
    expect(options).toEqual({
      properties: [{ id: "x1", name: "Item" }],
      sectors: [{ id: "x1", name: "Item" }],
    });
    expect(options).not.toHaveProperty("jobTitles");

    apiRequest.mockRejectedValue(forbidden);
    await expect(api.getUserFilterOptions()).resolves.toEqual({});
  });

  it("com outra falha, deixa o filtro sem opções; sem nenhuma resposta, propaga o erro", async () => {
    const unavailable = Object.assign(new Error("Fora do ar."), {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
    apiRequest.mockImplementation(async (path) => {
      if (path.startsWith("/job-titles")) throw unavailable;
      return page([{ id: "x1", name: "Item" }]);
    });
    await expect(api.getUserFilterOptions()).resolves.toMatchObject({
      jobTitles: [],
      isIncomplete: true,
    });

    apiRequest.mockRejectedValue(unavailable);
    await expect(api.getUserFilterOptions()).rejects.toBe(unavailable);

    // Duas recusadas por permissão e uma fora do ar: também não há o que mostrar.
    const forbidden = Object.assign(new Error("Sem permissão."), { status: 403, code: "FORBIDDEN" });
    apiRequest.mockImplementation(async (path) => {
      throw path.startsWith("/sectors") ? unavailable : forbidden;
    });
    await expect(api.getUserFilterOptions()).rejects.toBe(unavailable);
  });

  it("monta o convite com os setores do tipo e os cargos ativos do setor, sem escopo", async () => {
    apiRequest.mockImplementation(async (path) => {
      if (path.startsWith("/properties")) {
        return page([
          { id: "p2", name: "Sede Recife", type: "headquarters" },
          { id: "p1", name: "Hotel Curitiba", type: "hotel" },
        ]);
      }
      if (path === "/property-types/hotel/sectors") {
        return { data: { type: "hotel", sectors: [{ id: "s1", name: "Recepção" }] }, etag: '"1"' };
      }
      if (path === "/property-types/headquarters/sectors") {
        return { data: { type: "headquarters", sectors: [] }, etag: '"1"' };
      }
      return {
        data: {
          sectorId: "s1",
          jobTitles: [
            { id: "j2", name: "Recepcionista", status: "active" },
            { id: "j3", name: "Auditor Noturno", status: "inactive" },
            { id: "j1", name: "Concierge", status: "active" },
          ],
        },
        etag: '"2"',
      };
    });

    await expect(api.getInvitationOptions({ roles: ["manager"] })).resolves.toEqual({
      scope: {},
      properties: [
        {
          id: "p1",
          name: "Hotel Curitiba",
          sectors: [
            {
              id: "s1",
              name: "Recepção",
              jobTitles: [
                { id: "j1", name: "Concierge" },
                { id: "j2", name: "Recepcionista" },
              ],
            },
          ],
        },
        { id: "p2", name: "Sede Recife", sectors: [] },
      ],
    });
    expect(apiRequest).toHaveBeenCalledWith("/sectors/s1/job-titles", {
      authenticated: true,
      withEtag: true,
    });
  });
});

// TASK-ORG-025: a consulta do CEP sai do mock no modo real, para o autocadastro
// e para o endereço da propriedade.
describe("lookupAddressByPostalCode", () => {
  it("chama `GET /users/address-lookup` com o CEP na query", async () => {
    apiRequest.mockResolvedValue({ postalCode: "80010000", street: "Rua XV de Novembro" });

    await expect(api.lookupAddressByPostalCode("80010-000")).resolves.toEqual(
      expect.objectContaining({ street: "Rua XV de Novembro" }),
    );
    expect(apiRequest).toHaveBeenCalledWith("/users/address-lookup?postalCode=80010-000", {
      authenticated: true,
    });
  });

  it("a fachada usa a API real quando os mocks estão desligados", async () => {
    const previous = process.env.EXPO_PUBLIC_USE_MOCKS;
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    apiRequest.mockResolvedValue({ postalCode: "01310100" });

    try {
      const { lookupAddressByPostalCode } = require("../users/users-service");
      await lookupAddressByPostalCode("01310100");
    } finally {
      process.env.EXPO_PUBLIC_USE_MOCKS = previous;
    }

    expect(apiRequest).toHaveBeenCalledWith("/users/address-lookup?postalCode=01310100", {
      authenticated: true,
    });
  });
});
