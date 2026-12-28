// Cliente e mock do Serviço de Gerenciamento de Tarefas (SPEC-035, T041 e
// T061), pelo contrato `gerenciamento-de-tarefas.openapi.yaml`: rota, cabeçalho
// `Idempotency-Key` e corpo de `createTask` e `getTask`; repetição pela mesma
// chave; validação do `TaskInput`; quem vê a tarefa; e os colegas de
// `listAssigneeOptions`.
jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const tasks = require("../tasks/tasks-service");
const {
  resetTasksMock,
  setTasksMockScenario,
  TASKS_MOCK_SCENARIOS,
} = require("../tasks/tasks-service.mock");
const { ApiRequestError } = require("../http/errors");
const { ROLES } = require("../permissions/roles");

const { TASK_ERROR_CODES, TASK_STATUS } = tasks;

// Das fixtures do Chat: user-2 e user-3 são ativos da property-4; user-5, da
// property-2; user-1 está na property-1.
const ANA = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const BRUNO = { roles: [ROLES.EMPLOYEE], userId: "user-3" };
const OUTRA_PROPRIEDADE = { roles: [ROLES.EMPLOYEE], userId: "user-5" };

async function expectApiError(promise, expected) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject(expected);

  return error;
}

describe("tasks-service pela API", () => {
  let calls;

  function respond(status, body) {
    global.fetch = jest.fn(async (url, init) => {
      calls.push({ url, ...init, body: init.body === undefined ? undefined : JSON.parse(init.body) });

      return {
        ok: status >= 200 && status < 300,
        status,
        text: async () => JSON.stringify(body),
      };
    });
  }

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    calls = [];
  });

  afterEach(() => {
    delete global.fetch;
  });

  it("envia o corpo e o cabeçalho Idempotency-Key na criação", async () => {
    const data = { id: "t-1", title: "Repor toalhas" };
    respond(201, { success: true, data });

    await expect(tasks.createTask({ title: "Repor toalhas" }, "chave-1", ANA)).resolves.toEqual(
      data,
    );

    expect(calls[0].url).toBe(`${API_BASE_URL}/api/v1/tasks`);
    expect(calls[0].method).toBe("POST");
    expect(calls[0].headers["Idempotency-Key"]).toBe("chave-1");
    expect(calls[0].headers.Authorization).toBe("Bearer access-1");
    expect(calls[0].body).toEqual({ title: "Repor toalhas" });
  });

  it("consulta a tarefa pelo identificador", async () => {
    respond(200, { success: true, data: { id: "t 1" } });

    await tasks.getTask("t 1");

    expect(calls[0].url).toBe(`${API_BASE_URL}/api/v1/tasks/t%201`);
    expect(calls[0].method).toBe("GET");
  });

  it("lista os colegas com a busca e a página na query", async () => {
    respond(200, { success: true, data: { items: [], pagination: {} } });

    await tasks.listAssigneeOptions({ search: "  ana ", page: 2 });
    await tasks.listAssigneeOptions({ search: "   " });

    expect(calls[0].url).toBe(
      `${API_BASE_URL}/api/v1/tasks/assignee-options?search=ana&page=2&pageSize=50`,
    );
    expect(calls[1].url).toBe(`${API_BASE_URL}/api/v1/tasks/assignee-options?page=1&pageSize=50`);
  });

  it("transforma o erro do contrato em ApiRequestError", async () => {
    respond(400, {
      success: false,
      error: {
        code: "VALIDATION_ERROR",
        message: "Um ou mais campos são inválidos.",
        details: { field: "title", reason: "required" },
      },
    });

    await expectApiError(tasks.createTask({ title: " " }, "chave-1"), {
      status: 400,
      code: TASK_ERROR_CODES.VALIDATION_ERROR,
      details: { field: "title", reason: "required" },
    });
  });
});

describe("tasks-service pelo mock", () => {
  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetTasksMock();
  });

  it("cria o lembrete só com título, no formato do contrato", async () => {
    const task = await tasks.createTask({ title: "  Repor toalhas  " }, "chave-1", ANA);

    expect(task).toEqual({
      id: expect.any(String),
      title: "Repor toalhas",
      status: TASK_STATUS.TODO,
      reminder: true,
      createdById: "user-2",
      assigneeId: "user-2",
      returned: false,
      overdue: false,
      createdAt: expect.any(String),
      version: 1,
    });
  });

  it("a mesma chave devolve a mesma tarefa, ignorando o corpo repetido", async () => {
    const first = await tasks.createTask({ title: "Repor toalhas" }, "chave-1", ANA);

    const again = await tasks.createTask({ title: "Outro" }, "chave-1", ANA);
    const otherKey = await tasks.createTask({ title: "Repor toalhas" }, "chave-2", ANA);

    expect(again).toEqual(first);
    expect(otherKey.id).not.toBe(first.id);
  });

  it("guarda prazo, hora e descrição, e calcula o atraso", async () => {
    const future = await tasks.createTask(
      { title: "Revisar a escala", description: "Folgas", dueDate: "2099-12-05", dueTime: "13:00" },
      "chave-1",
      ANA,
    );
    const past = await tasks.createTask({ title: "Pagar", dueDate: "2020-01-01" }, "chave-2", ANA);

    expect(future).toMatchObject({
      description: "Folgas",
      dueDate: "2099-12-05",
      dueTime: "13:00",
      overdue: false,
    });
    expect(past.overdue).toBe(true);
  });

  it.each([
    [{}, "title", "required"],
    [{ title: "   " }, "title", "required"],
    [{ title: "a\nb" }, "title", "invalid_format"],
    [{ title: "Abrir", dueTime: "08:00" }, "dueTime", "due_time_without_date"],
    [{ title: "Abrir", dueDate: "2026-02-31" }, "dueDate", "invalid_format"],
    [{ title: "Abrir", dueDate: "2026-12-05", dueTime: "24:00" }, "dueTime", "invalid_format"],
    [{ title: "Abrir", assigneeId: "user-5" }, "assigneeId", "assignee_not_eligible"],
    [{ title: "Abrir", assigneeId: "nao-existe" }, "assigneeId", "assignee_not_eligible"],
  ])("recusa %j em %s com %s", async (input, field, reason) => {
    await expectApiError(tasks.createTask(input, "chave-1", ANA), {
      status: 400,
      code: TASK_ERROR_CODES.VALIDATION_ERROR,
      details: { field, reason },
    });
  });

  it("recusa campo desconhecido e pedido sem chave", async () => {
    await expectApiError(tasks.createTask({ title: "Abrir", priority: "high" }, "k", ANA), {
      details: { field: "priority" },
    });
    await expectApiError(tasks.createTask({ title: "Abrir" }, undefined, ANA), {
      details: { field: "Idempotency-Key", reason: "required" },
    });
  });

  it("só quem criou vê o lembrete; os demais recebem TASK_NOT_FOUND", async () => {
    const task = await tasks.createTask({ title: "Conferir o cofre" }, "chave-1", ANA);

    await expect(tasks.getTask(task.id, ANA)).resolves.toMatchObject(task);
    await expectApiError(tasks.getTask(task.id, BRUNO), {
      status: 404,
      code: TASK_ERROR_CODES.TASK_NOT_FOUND,
    });
    await expectApiError(tasks.getTask("nao-existe", ANA), { status: 404 });
  });

  it("atribui ao colega ativo da mesma propriedade, que também vê a tarefa", async () => {
    const task = await tasks.createTask({ title: "Repor toalhas", assigneeId: "user-3" }, "k", ANA);

    expect(task).toMatchObject({ reminder: false, createdById: "user-2", assigneeId: "user-3" });
    await expect(tasks.getTask(task.id, BRUNO)).resolves.toMatchObject(task);
    await expectApiError(tasks.getTask(task.id, OUTRA_PROPRIEDADE), { status: 404 });
  });

  it("lista os colegas ativos da propriedade, sem quem pede, pelo nome", async () => {
    const page = await tasks.listAssigneeOptions({}, ANA);

    expect(page.items.map((item) => item.id)).not.toContain("user-2");
    expect(page.items).toContainEqual({ id: "user-3", name: "Fernanda Lima", jobTitleName: "Governanta" });
    const names = page.items.map((item) => item.name);
    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b, "pt-BR")));
    expect(page.pagination).toEqual({
      page: 1,
      pageSize: 50,
      totalItems: page.items.length,
      totalPages: 1,
    });
    for (const item of page.items) expect(item).not.toHaveProperty("photoUrl");
  });

  it("busca pelo nome sem diferença de acentos e pagina", async () => {
    const found = await tasks.listAssigneeOptions({ search: "OTAVIO" }, ANA);
    const second = await tasks.listAssigneeOptions({ page: 2, pageSize: 1 }, ANA);

    expect(found.items.map((item) => item.name)).toEqual(["Otávio Prates"]);
    expect(second.items).toHaveLength(1);
    expect(second.pagination.page).toBe(2);
  });

  it("recusa a busca curta e quem não pode criar", async () => {
    await expectApiError(tasks.listAssigneeOptions({ search: "a" }, ANA), {
      status: 400,
      details: { field: "search" },
    });
    await expectApiError(tasks.listAssigneeOptions({}, { roles: ["sem-papel"], userId: "user-2" }), {
      status: 403,
    });
  });

  it("tem as variações vazia e de erro", async () => {
    setTasksMockScenario(TASKS_MOCK_SCENARIOS.EMPTY);
    await expect(tasks.listAssigneeOptions({}, ANA)).resolves.toEqual({
      items: [],
      pagination: { page: 1, pageSize: 50, totalItems: 0, totalPages: 0 },
    });

    setTasksMockScenario(TASKS_MOCK_SCENARIOS.ERROR);
    await expectApiError(tasks.listAssigneeOptions({}, ANA), { status: 503 });
  });
});
