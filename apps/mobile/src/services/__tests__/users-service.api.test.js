// Chamadas da API real de usuários (TASK-USER-005, TASK-USER-006 e
// TASK-USER-007): caminho sem o prefixo, que o cliente acrescenta, query e corpo
// de cada operação do contrato `usuarios.openapi.yaml`, e as opções de
// propriedade, setor e cargo numa só chamada (SPEC-019).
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

  it("transfere com `expectedLink` só quando ele vem (SPEC-018)", async () => {
    apiRequest.mockResolvedValue({ data: { id: "user-1" }, warnings: [] });
    const target = { propertyId: "p2", sectorId: "s1", jobTitleId: "j1" };
    const expectedLink = { propertyId: "p1", sectorId: "s1", jobTitleId: "j1" };

    await api.transferUser("user-1", { ...target, expectedLink });
    await api.transferUser("user-1", target);

    expect(apiRequest.mock.calls.map(([, options]) => options.body)).toEqual([
      { ...target, expectedLink },
      target,
    ]);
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

  // SPEC-019, história 5 (T046): cada tela pede as opções numa só chamada, sem
  // percorrer as listagens de Estrutura Organizacional.
  const TREE = [
    {
      id: "p2",
      name: "Sede Recife",
      sectors: [
        { id: "s1", name: "Recepção", jobTitles: [{ id: "j2", name: "Recepcionista" }] },
      ],
    },
    {
      id: "p1",
      name: "Hotel Curitiba",
      sectors: [
        {
          id: "s1",
          name: "Recepção",
          jobTitles: [
            { id: "j2", name: "Recepcionista" },
            { id: "j1", name: "Concierge" },
          ],
        },
      ],
    },
  ];

  it("pede as opções do filtro numa só chamada e devolve as listas planas e a árvore", async () => {
    // O `apiRequest` já devolve o `data` do envelope (`http/client.js`).
    apiRequest.mockResolvedValue({ properties: TREE, fixed: null });

    const options = await api.getUserFilterOptions({ roles: ["manager"] });

    expect(apiRequest.mock.calls).toEqual([["/users/filter-options", { authenticated: true }]]);
    expect(options).toMatchObject({
      properties: [
        { id: "p1", name: "Hotel Curitiba" },
        { id: "p2", name: "Sede Recife" },
      ],
      sectors: [{ id: "s1", name: "Recepção" }],
      jobTitles: [
        { id: "j1", name: "Concierge" },
        { id: "j2", name: "Recepcionista" },
      ],
    });
    expect(options.tree.map((property) => property.id)).toEqual(["p2", "p1"]);
  });

  it("pede as opções do convite numa só chamada, com o escopo travado em `scope`", async () => {
    apiRequest.mockResolvedValue({
      properties: [TREE[1]],
      fixed: { propertyId: "p1", sectorId: null },
    });

    await expect(api.getInvitationOptions({ roles: ["manager"] })).resolves.toEqual({
      scope: { propertyId: "p1" },
      properties: [TREE[1]],
    });
    expect(apiRequest.mock.calls).toEqual([["/users/invitation-options", { authenticated: true }]]);
  });

  // A rota da transferência recusa o usuário inativo (SPEC-016, research D10).
  it("pede as opções da reativação à rota do filtro, com a árvore inteira", async () => {
    apiRequest.mockResolvedValue({ properties: TREE, fixed: null });

    await expect(api.getReactivationOptions({ roles: ["admin"] })).resolves.toEqual({
      properties: TREE,
    });
    expect(apiRequest.mock.calls).toEqual([["/users/filter-options", { authenticated: true }]]);
  });

  it("pede as opções da transferência numa só chamada", async () => {
    apiRequest.mockResolvedValue({
      properties: [TREE[1]],
      fixed: { propertyId: "p1", sectorId: null },
      currentLink: {
        property: { id: "p1", name: "Hotel Curitiba" },
        sector: { id: "s1", name: "Recepção" },
        jobTitle: { id: "j2", name: "Recepcionista" },
      },
    });

    const options = await api.getTransferOptions("user-1");

    expect(options.scope).toEqual({ propertyId: "p1" });
    expect(options.properties).toEqual([TREE[1]]);
    expect(options.current.property).toEqual({ id: "p1", name: "Hotel Curitiba" });

    expect(apiRequest.mock.calls).toEqual([
      ["/users/user-1/transfer-options", { authenticated: true }],
    ]);
  });

  it("propaga a recusa e a indisponibilidade das opções, sem montar nada no cliente", async () => {
    const forbidden = Object.assign(new Error("Sem permissão."), { status: 403, code: "FORBIDDEN" });
    const unavailable = Object.assign(new Error("Fora do ar."), {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });

    apiRequest.mockRejectedValueOnce(forbidden);
    await expect(api.getUserFilterOptions()).rejects.toBe(forbidden);
    apiRequest.mockRejectedValueOnce(unavailable);
    await expect(api.getInvitationOptions()).rejects.toBe(unavailable);
    expect(apiRequest).toHaveBeenCalledTimes(2);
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
