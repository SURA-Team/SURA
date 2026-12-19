// Catálogo de cargos em `/job-titles` (ADR-020 e TASK-ORG-006): mock de cliente
// e chamada da API real.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const { ROLES } = require("../permissions/roles");

const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

describe("listJobTitles (mock)", () => {
  const { listJobTitles } = require("../job-titles/job-titles-service.mock");

  it("pagina os ativos no formato `JobTitle`, por nome", async () => {
    const { items, pagination } = await listJobTitles({ pageSize: 100 }, HR);
    const names = items.map((item) => item.name);

    expect(items.every((item) => item.status === "active")).toBe(true);
    expect(names).toEqual(
      [...names].sort((a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" })),
    );
    expect(pagination).toMatchObject({ page: 1, pageSize: 100, totalPages: 1 });
    expect(Object.keys(items[0]).sort()).toEqual(
      ["code", "collaboratorsCount", "description", "id", "name", "parentJobTitleId", "status", "updatedAt"].sort(),
    );
  });

  // SPEC-007, D1: "Todas" é `status=all`; sem `status`, só os ativos.
  it("aceita `status=all`, `active` e `inactive`, e sem `status` traz só os ativos", async () => {
    const every = await listJobTitles({ pageSize: 100, status: "all" }, HR);
    const active = await listJobTitles({ pageSize: 100, status: "active" }, HR);
    const inactive = await listJobTitles({ pageSize: 100, status: "inactive" }, HR);
    const omitted = await listJobTitles({ pageSize: 100 }, HR);

    expect(new Set(every.items.map((item) => item.status))).toEqual(
      new Set(["active", "inactive"]),
    );
    expect(every.pagination.totalItems).toBe(
      active.pagination.totalItems + inactive.pagination.totalItems,
    );
    expect(active.items.every((item) => item.status === "active")).toBe(true);
    expect(inactive.items.map((item) => item.name)).toEqual(["Auditor Noturno"]);
    expect(omitted.items).toEqual(active.items);
  });

  it("nenhum item usa o vocabulário de papel de autorização", async () => {
    const { items } = await listJobTitles({ pageSize: 100, status: "inactive" }, HR);

    expect(items.length).toBeGreaterThan(0);
    items.forEach((item) => {
      expect(Object.keys(item).some((key) => /role/i.test(key))).toBe(false);
    });
  });

  it("busca por trecho do nome, ignorando caixa e acento", async () => {
    const { items } = await listJobTitles({ search: "RECEP" }, HR);

    expect(items.map((item) => item.name)).toEqual(["Gerente de Recepção", "Recepcionista"]);
  });

  it("filtra por `sectorType` pelos setores que listam o cargo", async () => {
    const { items } = await listJobTitles({ sectorType: "support", pageSize: 100 }, HR);

    expect(items.map((item) => item.name).sort()).toEqual(
      ["Analista de Suporte", "Camareira", "Técnico de Manutenção"].sort(),
    );
  });

  it("devolve os inferiores com `descendantOf`, e vazio para cargo inexistente", async () => {
    const below = await listJobTitles(
      { descendantOf: "job-title-reception-manager" },
      HR,
    );
    const none = await listJobTitles({ descendantOf: "job-title-x" }, HR);

    expect(below.items.map((item) => item.name)).toEqual(["Concierge", "Recepcionista"]);
    expect(none.items).toEqual([]);
  });

  it("recusa `pageSize` acima de 100 e situação desconhecida com 400", async () => {
    await expect(listJobTitles({ pageSize: 101 }, HR)).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "pageSize" },
    });
    await expect(listJobTitles({ status: "todos" }, HR)).rejects.toMatchObject({
      status: 400,
      details: { field: "status" },
    });
  });

  it("exige `structures.jobTitles.read`", async () => {
    await expect(listJobTitles({}, MANAGER)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "structures.jobTitles.read" },
    });
  });

  it("falha como o servidor com a busca reservada `erro`", async () => {
    await expect(listJobTitles({ search: "erro" }, HR)).rejects.toMatchObject({
      status: 500,
      code: "INTERNAL_SERVER_ERROR",
    });
  });
});

describe("listJobTitles (API)", () => {
  beforeEach(() => {
    jest.resetModules();
    jest.doMock("../http/client", () => ({ apiRequest: jest.fn() }));
  });

  it("consulta `/job-titles`, e não `/roles`, com os filtros na query", async () => {
    const { apiRequest } = require("../http/client");
    const api = require("../job-titles/job-titles-service.api");
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await api.listJobTitles({ page: 1, pageSize: 20, search: " rec ", sectorType: "operational" });

    expect(apiRequest).toHaveBeenCalledWith(
      "/job-titles?page=1&pageSize=20&search=rec&sectorType=operational",
      { authenticated: true },
    );
  });

  // TASK-ORG-013: a edição e a inativação de cargo não levam `If-Match`.
  it("consulta, cadastra, edita e inativa sem `If-Match`", async () => {
    const { apiRequest } = require("../http/client");
    const api = require("../job-titles/job-titles-service.api");
    apiRequest.mockResolvedValue({ id: "j1" });

    await api.getJobTitle("j1");
    await api.createJobTitle({ name: "Sommelier" });
    await api.updateJobTitle("j1", { name: "Sommelier" });
    await api.inactivateJobTitle("j1");

    expect(apiRequest.mock.calls).toEqual([
      ["/job-titles/j1", { authenticated: true }],
      ["/job-titles", { method: "POST", authenticated: true, body: { name: "Sommelier" } }],
      [
        "/job-titles/j1",
        { method: "PUT", authenticated: true, body: { name: "Sommelier" } },
      ],
      [
        "/job-titles/j1/inactivate",
        { method: "POST", authenticated: true, withEffects: true },
      ],
    ]);
  });

  // TASK-ORG-018: o cargo superior tem rota própria e só leva `parentJobTitleId`.
  it("define o cargo superior em `/job-titles/{id}/parent`, com `null` no topo", async () => {
    const { apiRequest } = require("../http/client");
    const api = require("../job-titles/job-titles-service.api");
    apiRequest.mockResolvedValue({ id: "j1" });

    await api.updateJobTitleParent("j1", { parentJobTitleId: "j2" });
    await api.updateJobTitleParent("j1", { parentJobTitleId: null });

    expect(apiRequest.mock.calls).toEqual([
      ["/job-titles/j1/parent", { method: "PUT", authenticated: true, body: { parentJobTitleId: "j2" } }],
      ["/job-titles/j1/parent", { method: "PUT", authenticated: true, body: { parentJobTitleId: null } }],
    ]);
  });
});

// SPEC-007, D2: `updatedAt` em cada cargo, renovado a cada alteração.
describe("updatedAt (mock)", () => {
  const mock = require("../job-titles/job-titles-service.mock");
  const { resetJobTitles } = require("../mocks/job-titles-store");

  afterEach(() => resetJobTitles());

  it("cada cargo traz `updatedAt` em ISO 8601 UTC", async () => {
    const { items } = await mock.listJobTitles({ pageSize: 100, status: "all" }, HR);

    items.forEach((item) => {
      expect(item.updatedAt).toMatch(/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\.\d{3}Z$/);
    });
  });

  it("grava `updatedAt` no cadastro e o renova na edição, na inativação e na reativação", async () => {
    const created = await mock.createJobTitle({ name: "Sommelier" }, HR);
    expect(typeof created.updatedAt).toBe("string");

    const before = (await mock.getJobTitle("job-title-kitchen-assistant", HR)).updatedAt;
    const edited = await mock.updateJobTitle(
      "job-title-kitchen-assistant",
      { name: "Auxiliar de Copa e Cozinha" },
      HR,
    );
    expect(edited.updatedAt > before).toBe(true);

    const inactive = await mock.inactivateJobTitle("job-title-kitchen-assistant", HR);
    expect(inactive.updatedAt >= edited.updatedAt).toBe(true);
    const active = await mock.activateJobTitle("job-title-kitchen-assistant", HR);
    expect(active.updatedAt >= inactive.updatedAt).toBe(true);
  });
});

describe("updateJobTitleParent (mock, ADR-030)", () => {
  const { getJobTitle, updateJobTitleParent } = require("../job-titles/job-titles-service.mock");
  const { resetJobTitles } = require("../mocks/job-titles-store");

  afterEach(() => resetJobTitles());

  it("muda só o cargo superior, e `null` põe o cargo no topo", async () => {
    const before = await getJobTitle("job-title-concierge", HR);
    const moved = await updateJobTitleParent(
      "job-title-concierge",
      { parentJobTitleId: "job-title-hotel-manager" },
      HR,
    );

    // O detalhe traz também os números da SPEC-011, que a gravação não devolve.
    expect(before).toMatchObject({
      ...moved,
      parentJobTitleId: before.parentJobTitleId,
      updatedAt: before.updatedAt,
    });
    expect(moved.parentJobTitleId).toBe("job-title-hotel-manager");
    expect(moved.updatedAt > before.updatedAt).toBe(true);
    await expect(
      updateJobTitleParent("job-title-concierge", { parentJobTitleId: null }, HR),
    ).resolves.toMatchObject({ parentJobTitleId: null });
  });

  it("recusa o próprio cargo, cargo inativo e ciclo, sem mudar nada", async () => {
    await expect(
      updateJobTitleParent("job-title-hotel-manager", { parentJobTitleId: "job-title-hotel-manager" }, HR),
    ).rejects.toMatchObject({ status: 400, details: { field: "parentJobTitleId" } });
    await expect(
      updateJobTitleParent("job-title-concierge", { parentJobTitleId: "job-title-night-auditor" }, HR),
    ).rejects.toMatchObject({ status: 400, details: { field: "parentJobTitleId" } });
    // Recepcionista está abaixo do Gerente Geral: subir o Gerente Geral para
    // baixo dele formaria ciclo.
    await expect(
      updateJobTitleParent("job-title-hotel-manager", { parentJobTitleId: "job-title-receptionist" }, HR),
    ).rejects.toMatchObject({ status: 409, code: "JOB_TITLE_HIERARCHY_CYCLE" });
    await expect(getJobTitle("job-title-hotel-manager", HR)).resolves.toMatchObject({
      parentJobTitleId: null,
    });
  });

  it("exige `structures.jobTitles.update`", async () => {
    await expect(
      updateJobTitleParent("job-title-concierge", { parentJobTitleId: null }, MANAGER),
    ).rejects.toMatchObject({ status: 403 });
  });
});
