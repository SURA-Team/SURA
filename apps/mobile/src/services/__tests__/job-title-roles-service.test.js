// Perfis e perfis do cargo, do contrato de Usuários (ADR-030 e TASK-ORG-013):
// mock de cliente e chamadas da API real.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const { ROLES } = require("../permissions/roles");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

describe("perfis do cargo (mock)", () => {
  const {
    getJobTitleRoles,
    listRoles,
    replaceJobTitleRoles,
    resetJobTitleRoles,
  } = require("../job-title-roles/job-title-roles-service.mock");
  const { createJobTitle } = require("../job-titles/job-titles-service.mock");
  const { resetJobTitles } = require("../mocks/job-titles-store");

  afterEach(() => {
    resetJobTitleRoles();
    resetJobTitles();
  });

  it("lista os perfis por nome, inclusive o `admin` protegido", async () => {
    const { items, pagination } = await listRoles({ pageSize: 100 }, HR);
    const names = items.map((role) => role.name);

    expect(names).toEqual(
      [...names].sort((a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" })),
    );
    expect(items.find((role) => role.code === "admin")).toMatchObject({ protected: true });
    expect(pagination.totalItems).toBe(items.length);
  });

  it("grava a lista completa, sem repetidos, e a devolve na consulta", async () => {
    const result = await replaceJobTitleRoles(
      "job-title-concierge",
      { roles: ["recepcao", "recepcao", "colaborador"] },
      HR,
    );

    expect(result).toEqual({
      jobTitleId: "job-title-concierge",
      roles: [
        { code: "recepcao", name: "Recepção" },
        { code: "colaborador", name: "Colaborador" },
      ],
    });
    await expect(getJobTitleRoles("job-title-concierge", HR)).resolves.toEqual(result);
  });

  it("sugere perfis para os cargos usados no mock de Usuários (TASK-USER-018)", async () => {
    await expect(getJobTitleRoles("job-title-recepcionista", HR)).resolves.toEqual({
      jobTitleId: "job-title-recepcionista",
      roles: [{ code: "recepcao", name: "Recepção" }],
    });
  });

  // SPEC-007, T072 (D15): um interruptor só para o Serviço de Usuários fora do
  // ar nas telas de cargo, o mesmo da inativação.
  describe("Serviço de Usuários fora do ar (SPEC-007, D15)", () => {
    const {
      setMockJobTitleUsersServiceAvailable,
    } = require("../mocks/fixtures/job-titles-fixtures");

    afterEach(() => setMockJobTitleUsersServiceAvailable(true));

    it("com o interruptor desligado, responde 503; ligado de novo, responde os perfis", async () => {
      setMockJobTitleUsersServiceAvailable(false);
      await expect(getJobTitleRoles("job-title-receptionist", HR)).rejects.toMatchObject({
        status: 503,
        code: "SERVICE_UNAVAILABLE",
      });

      setMockJobTitleUsersServiceAvailable(true);
      await expect(getJobTitleRoles("job-title-receptionist", HR)).resolves.toEqual({
        jobTitleId: "job-title-receptionist",
        roles: [{ code: "recepcao", name: "Recepção" }],
      });
    });

    it("o cargo ativo sem perfil das fixtures devolve lista vazia", async () => {
      await expect(getJobTitleRoles("job-title-reservations-agent", HR)).resolves.toEqual({
        jobTitleId: "job-title-reservations-agent",
        roles: [],
      });
    });
  });

  it("devolve lista vazia para cargo sem perfil", async () => {
    await expect(getJobTitleRoles("job-title-x", HR)).resolves.toEqual({
      jobTitleId: "job-title-x",
      roles: [],
    });
  });

  it("recusa o `admin`, lista vazia, perfil inexistente e cargo inativo", async () => {
    await expect(
      replaceJobTitleRoles("job-title-concierge", { roles: ["admin"] }, HR),
    ).rejects.toMatchObject({ status: 409, code: "ROLE_IS_PROTECTED" });
    await expect(
      replaceJobTitleRoles("job-title-concierge", { roles: [] }, HR),
    ).rejects.toMatchObject({ status: 400, details: { field: "roles" } });
    await expect(
      replaceJobTitleRoles("job-title-concierge", { roles: ["x"] }, HR),
    ).rejects.toMatchObject({ details: { field: "roles" } });
    await expect(
      replaceJobTitleRoles("job-title-night-auditor", { roles: ["recepcao"] }, HR),
    ).rejects.toMatchObject({ details: { field: "jobTitleId" } });
  });

  it("falha com 503 no cargo de nome `Falha nos perfis`, sem gravar nada", async () => {
    const jobTitle = await createJobTitle({ name: "Falha nos perfis" }, HR);

    await expect(
      replaceJobTitleRoles(jobTitle.id, { roles: ["recepcao"] }, HR),
    ).rejects.toMatchObject({ status: 503, code: "SERVICE_UNAVAILABLE" });
    await expect(getJobTitleRoles(jobTitle.id, HR)).resolves.toMatchObject({ roles: [] });
  });

  it("exige `users.roles.read` e `users.jobTitleRoles.update`", async () => {
    await expect(listRoles({}, MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "users.roles.read" },
    });
    await expect(
      replaceJobTitleRoles("job-title-concierge", { roles: ["recepcao"] }, MANAGER),
    ).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "users.jobTitleRoles.update" },
    });
  });
});

describe("permissões do perfil (mock, TASK-ORG-018)", () => {
  const {
    getRole,
    listPermissions,
    listRoles,
    replaceRolePermissions,
    resetJobTitleRoles,
  } = require("../job-title-roles/job-title-roles-service.mock");
  const ADMIN = { roles: [ROLES.ADMIN] };

  afterEach(() => resetJobTitleRoles());

  it("devolve o `admin` protegido e sem permissões listadas", async () => {
    await expect(getRole("admin", HR)).resolves.toMatchObject({
      code: "admin",
      protected: true,
      permissions: [],
    });
  });

  it("lista o catálogo com os escopos aceitos, por código", async () => {
    const { items } = await listPermissions({}, HR);
    const codes = items.map((item) => item.code);

    expect(codes).toEqual([...codes].sort());
    expect(items.find((item) => item.code === "users.invitations.create")).toMatchObject({
      service: "users",
      allowedScopes: ["property", "sector", "team"],
    });
    expect(codes).not.toContain("users.adminRole.assign");
  });

  it("substitui a lista completa, e `listRoles` passa a contá-la", async () => {
    const result = await replaceRolePermissions(
      "recepcao",
      {
        permissions: [
          { code: "users.users.read", scope: "property" },
          { code: "structures.sectors.read" },
        ],
      },
      ADMIN,
    );

    expect(result.permissions).toEqual([
      { code: "users.users.read", scope: "property" },
      { code: "structures.sectors.read" },
    ]);
    const { items } = await listRoles({ pageSize: 100 }, HR);
    expect(items.find((role) => role.code === "recepcao").permissions).toHaveLength(2);
  });

  it("recusa escopo não aceito, código fora do catálogo, repetido e o `admin`", async () => {
    await expect(
      replaceRolePermissions(
        "recepcao",
        { permissions: [{ code: "structures.sectors.read", scope: "property" }] },
        ADMIN,
      ),
    ).rejects.toMatchObject({ status: 400, details: { field: "structures.sectors.read" } });
    await expect(
      replaceRolePermissions("recepcao", { permissions: [{ code: "x.y.z" }] }, ADMIN),
    ).rejects.toMatchObject({ status: 400 });
    await expect(
      replaceRolePermissions(
        "recepcao",
        { permissions: [{ code: "users.users.read" }, { code: "users.users.read" }] },
        ADMIN,
      ),
    ).rejects.toMatchObject({ status: 400 });
    await expect(
      replaceRolePermissions("admin", { permissions: [] }, ADMIN),
    ).rejects.toMatchObject({ status: 409, code: "ROLE_IS_PROTECTED" });
  });

  it("falha com 503 em `governanca`, sem gravar nada", async () => {
    const before = await getRole("governanca", HR);

    await expect(
      replaceRolePermissions("governanca", { permissions: [] }, ADMIN),
    ).rejects.toMatchObject({ status: 503, code: "SERVICE_UNAVAILABLE" });
    await expect(getRole("governanca", HR)).resolves.toEqual(before);
  });

  it("exige `users.roles.update` para gravar", async () => {
    await expect(
      replaceRolePermissions("recepcao", { permissions: [] }, HR),
    ).rejects.toMatchObject({ status: 403, details: { requiredPermission: "users.roles.update" } });
  });
});

describe("perfis do cargo (API)", () => {
  beforeEach(() => {
    jest.resetModules();
    jest.doMock("../http/client", () => ({ apiRequest: jest.fn() }));
  });

  it("consulta `/roles` e lê e substitui `/job-title-roles/{jobTitleId}`", async () => {
    const { apiRequest } = require("../http/client");
    const api = require("../job-title-roles/job-title-roles-service.api");
    apiRequest.mockResolvedValue({});

    await api.listRoles({ page: 1, pageSize: 100 });
    await api.getJobTitleRoles("j/1");
    await api.replaceJobTitleRoles("j/1", { roles: ["recepcao"] });

    expect(apiRequest.mock.calls).toEqual([
      ["/roles?page=1&pageSize=100", { authenticated: true }],
      ["/job-title-roles/j%2F1", { authenticated: true }],
      [
        "/job-title-roles/j%2F1",
        { method: "PUT", authenticated: true, body: { roles: ["recepcao"] } },
      ],
    ]);
  });

  it("lê `/roles/{code}` e `/permissions` e substitui `/roles/{code}/permissions`", async () => {
    const { apiRequest } = require("../http/client");
    const api = require("../job-title-roles/job-title-roles-service.api");
    apiRequest.mockResolvedValue({});
    const permissions = [{ code: "users.users.read", scope: "property" }];

    await api.getRole("gerente-de-hotel");
    await api.listPermissions();
    await api.replaceRolePermissions("gerente-de-hotel", { permissions });

    expect(apiRequest.mock.calls).toEqual([
      ["/roles/gerente-de-hotel", { authenticated: true }],
      ["/permissions", { authenticated: true }],
      [
        "/roles/gerente-de-hotel/permissions",
        { method: "PUT", authenticated: true, body: { permissions } },
      ],
    ]);
  });
});
