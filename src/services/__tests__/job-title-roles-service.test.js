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
});
