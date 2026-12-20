// Cliente e mock de Minhas tarefas (SPEC-036, T023), pelo contrato
// `gerenciamento-de-tarefas.openapi.yaml`: rotas, query e `If-Match`; os
// blocos, os grupos, a ordem, as contagens e as páginas de `listMyTasks`; e os
// 404, 409, 412 e 428 das alterações.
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
const { resetTasksMock } = require("../tasks/tasks-service.mock");
const { ApiRequestError } = require("../http/errors");
const { ROLES } = require("../permissions/roles");

const { TASK_BOXES, TASK_ERROR_CODES, TASK_SECTIONS, TASK_STATUS } = tasks;

// Das fixtures do Chat: user-2, user-3 e user-6 são ativos da property-4.
const ANA = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const BRUNO = { roles: [ROLES.EMPLOYEE], userId: "user-3" };
const CARLA = { roles: [ROLES.EMPLOYEE], userId: "user-6" };

// Só o relógio é simulado: a latência do mock segue com os temporizadores reais.
const REAL_TIMERS = [
  "hrtime",
  "nextTick",
  "performance",
  "queueMicrotask",
  "requestAnimationFrame",
  "cancelAnimationFrame",
  "requestIdleCallback",
  "cancelIdleCallback",
  "setImmediate",
  "clearImmediate",
  "setInterval",
  "clearInterval",
  "setTimeout",
  "clearTimeout",
];

async function expectApiError(promise, expected) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject(expected);
}

const NOT_FOUND = { status: 404, code: TASK_ERROR_CODES.TASK_NOT_FOUND };
const NOT_ALLOWED = { status: 409, code: TASK_ERROR_CODES.TASK_ACTION_NOT_ALLOWED };
const OUTDATED = { status: 412, code: TASK_ERROR_CODES.PRECONDITION_FAILED };
const NO_VERSION = { status: 428, code: TASK_ERROR_CODES.PRECONDITION_REQUIRED };

describe("Minhas tarefas pela API", () => {
  let calls;

  function respond(status, body) {
    global.fetch = jest.fn(async (url, init) => {
      calls.push({ url, ...init, body: init.body === undefined ? undefined : JSON.parse(init.body) });

      return {
        ok: status >= 200 && status < 300,
        status,
        text: async () => (body === undefined ? "" : JSON.stringify(body)),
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

  it("lista o bloco com a seção e a página na query", async () => {
    const data = { items: [], counts: {}, pagination: {} };
    respond(200, { success: true, data });

    await expect(tasks.listMyTasks({ box: TASK_BOXES.RECEIVED }, ANA)).resolves.toEqual(data);
    await tasks.listMyTasks({ box: TASK_BOXES.SENT, section: TASK_SECTIONS.COMPLETED, page: 2 });

    expect(calls[0].url).toBe(
      `${API_BASE_URL}/api/v1/tasks?box=received&section=open&page=1&pageSize=50`,
    );
    expect(calls[0].method).toBe("GET");
    expect(calls[1].url).toBe(
      `${API_BASE_URL}/api/v1/tasks?box=sent&section=completed&page=2&pageSize=50`,
    );
  });

  it("envia a versão no If-Match das alterações", async () => {
    respond(200, { success: true, data: { id: "t-1", version: 4 } });

    await tasks.updateTask("t-1", { dueDate: null }, 3, ANA);
    await tasks.changeTaskStatus("t-1", TASK_STATUS.DONE, 3, ANA);

    expect(calls[0]).toMatchObject({
      url: `${API_BASE_URL}/api/v1/tasks/t-1`,
      method: "PATCH",
      body: { dueDate: null },
    });
    expect(calls[0].headers["If-Match"]).toBe('"v3"');
    expect(calls[1]).toMatchObject({
      url: `${API_BASE_URL}/api/v1/tasks/t-1/status`,
      method: "PUT",
      body: { status: "done" },
    });
    expect(calls[1].headers["If-Match"]).toBe('"v3"');
  });

  it("devolve e exclui com resposta 204, sem corpo", async () => {
    respond(204);

    await expect(tasks.returnTask("t-1", "Sem material", 2, ANA)).resolves.toBeUndefined();
    await expect(tasks.deleteTask("t-1", 2, ANA)).resolves.toBeUndefined();

    expect(calls[0]).toMatchObject({
      url: `${API_BASE_URL}/api/v1/tasks/t-1/return`,
      method: "POST",
      body: { reason: "Sem material" },
    });
    expect(calls[0].headers["If-Match"]).toBe('"v2"');
    expect(calls[1]).toMatchObject({
      url: `${API_BASE_URL}/api/v1/tasks/t-1`,
      method: "DELETE",
      body: undefined,
    });
    expect(calls[1].headers["If-Match"]).toBe('"v2"');
  });

  it("transforma o 412 do contrato em ApiRequestError", async () => {
    respond(412, {
      success: false,
      error: { code: "PRECONDITION_FAILED", message: "A tarefa foi alterada por outra pessoa." },
    });

    await expectApiError(tasks.changeTaskStatus("t-1", TASK_STATUS.DONE, 1), OUTDATED);
  });
});

describe("Minhas tarefas pelo mock", () => {
  let key;

  /** Cria a tarefa de `author`; sem `assigneeId`, um lembrete. */
  function create(input, author = ANA) {
    key += 1;

    return tasks.createTask(input, `chave-${key}`, author);
  }

  const titles = (page) => page.items.map((item) => item.title);

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetTasksMock();
    key = 0;
    jest.useFakeTimers({ now: new Date(2026, 11, 2, 12, 0), doNotFake: REAL_TIMERS });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it("separa lembretes, recebidas e enviadas, com a pessoa que cada bloco mostra", async () => {
    await create({ title: "Lembrete" });
    await create({ title: "Pedido", assigneeId: "user-3" });

    const reminders = await tasks.listMyTasks({ box: TASK_BOXES.REMINDERS }, ANA);
    const sent = await tasks.listMyTasks({ box: TASK_BOXES.SENT }, ANA);
    const received = await tasks.listMyTasks({ box: TASK_BOXES.RECEIVED }, BRUNO);

    expect(reminders.items).toEqual([
      {
        id: expect.any(String),
        title: "Lembrete",
        status: TASK_STATUS.TODO,
        reminder: true,
        returned: false,
        overdue: false,
        version: 1,
        dueGroup: "noDueDate",
      },
    ]);
    expect(sent.items[0]).toMatchObject({ title: "Pedido", assignee: { id: "user-3" } });
    expect(sent.items[0]).not.toHaveProperty("createdBy");
    expect(received.items[0]).toMatchObject({ title: "Pedido", createdBy: { id: "user-2" } });
    expect(received.items[0]).not.toHaveProperty("assignee");
    expect((await tasks.listMyTasks({ box: TASK_BOXES.SENT }, BRUNO)).items).toEqual([]);
  });

  it("agrupa e ordena por prazo, com a tarefa sem hora no fim do dia", async () => {
    await create({ title: "Sem prazo" });
    await create({ title: "Amanhã", dueDate: "2026-12-03" });
    await create({ title: "Hoje sem hora", dueDate: "2026-12-02" });
    await create({ title: "Hoje 15h", dueDate: "2026-12-02", dueTime: "15:00" });
    await create({ title: "Hoje 8h", dueDate: "2026-12-02", dueTime: "08:00" });
    await create({ title: "Ontem", dueDate: "2026-12-01" });

    const page = await tasks.listMyTasks({ box: TASK_BOXES.REMINDERS }, ANA);

    expect(titles(page)).toEqual([
      "Ontem",
      "Hoje 8h",
      "Hoje 15h",
      "Hoje sem hora",
      "Amanhã",
      "Sem prazo",
    ]);
    expect(page.items.map((item) => item.dueGroup)).toEqual([
      "overdue",
      "overdue",
      "today",
      "today",
      "upcoming",
      "noDueDate",
    ]);
    expect(page.counts).toEqual({ overdue: 2, today: 2, upcoming: 1, noDueDate: 1, completed: 0 });
  });

  it("pagina com as contagens do bloco inteiro, e a página além da última é a última", async () => {
    for (const title of ["A", "B", "C"]) await create({ title });
    const query = { box: TASK_BOXES.REMINDERS, pageSize: 2 };

    const first = await tasks.listMyTasks(query, ANA);
    const beyond = await tasks.listMyTasks({ ...query, page: 9 }, ANA);

    expect(titles(first)).toEqual(["A", "B"]);
    expect(first.counts.noDueDate).toBe(3);
    expect(titles(beyond)).toEqual(["C"]);
    expect(beyond.pagination).toEqual({ page: 2, pageSize: 2, totalItems: 3, totalPages: 2 });
  });

  it("lista as concluídas dos últimos 30 dias, da mais recente para a mais antiga", async () => {
    const completeOn = async (title, date) => {
      const task = await create({ title });
      jest.setSystemTime(date);
      await tasks.changeTaskStatus(task.id, TASK_STATUS.DONE, task.version, ANA);
    };
    await completeOn("Antiga", new Date(2026, 9, 20, 9, 0));
    await completeOn("Segunda", new Date(2026, 11, 1, 9, 0));
    await completeOn("Primeira", new Date(2026, 11, 2, 9, 0));

    const page = await tasks.listMyTasks(
      { box: TASK_BOXES.REMINDERS, section: TASK_SECTIONS.COMPLETED },
      ANA,
    );

    expect(titles(page)).toEqual(["Primeira", "Segunda"]);
    expect(page.counts.completed).toBe(2);
    expect(page.items[0]).toMatchObject({ completedAt: expect.any(String), overdue: false });
    expect(page.items[0]).not.toHaveProperty("dueGroup");
  });

  it("recusa bloco, seção e página fora do contrato", async () => {
    const invalid = { status: 400, code: TASK_ERROR_CODES.VALIDATION_ERROR };

    await expectApiError(tasks.listMyTasks({}, ANA), {
      ...invalid,
      details: { field: "box", reason: "required" },
    });
    await expectApiError(tasks.listMyTasks({ box: "todas" }, ANA), invalid);
    await expectApiError(tasks.listMyTasks({ box: TASK_BOXES.SENT, section: "x" }, ANA), invalid);
    await expectApiError(tasks.listMyTasks({ box: TASK_BOXES.SENT, pageSize: 101 }, ANA), invalid);
  });

  it("muda o status com a versão, e o toque duplo não muda nada", async () => {
    const task = await create({ title: "Pedido", assigneeId: "user-3" });

    const started = await tasks.changeTaskStatus(task.id, TASK_STATUS.IN_PROGRESS, 1, BRUNO);
    expect(started).toMatchObject({ status: TASK_STATUS.IN_PROGRESS, version: 2 });
    expect(started).not.toHaveProperty("createdBy");

    await expect(
      tasks.changeTaskStatus(task.id, TASK_STATUS.IN_PROGRESS, 1, BRUNO),
    ).resolves.toEqual(started);
    await expectApiError(tasks.changeTaskStatus(task.id, TASK_STATUS.DONE, 1, BRUNO), OUTDATED);
    await expectApiError(
      tasks.changeTaskStatus(task.id, TASK_STATUS.DONE, undefined, BRUNO),
      NO_VERSION,
    );

    const done = await tasks.changeTaskStatus(task.id, TASK_STATUS.DONE, 2, ANA);
    expect(done).toMatchObject({ version: 3, completedAt: expect.any(String) });
    await expectApiError(
      tasks.changeTaskStatus(task.id, TASK_STATUS.IN_PROGRESS, 3, BRUNO),
      NOT_ALLOWED,
    );
    const reopened = await tasks.changeTaskStatus(task.id, TASK_STATUS.TODO, 3, BRUNO);
    expect(reopened).not.toHaveProperty("completedAt");
  });

  it("só o responsável muda o andamento", async () => {
    const task = await create({ title: "Pedido", assigneeId: "user-3" });

    await expectApiError(
      tasks.changeTaskStatus(task.id, TASK_STATUS.IN_PROGRESS, 1, ANA),
      NOT_ALLOWED,
    );
    await expectApiError(
      tasks.changeTaskStatus(task.id, TASK_STATUS.IN_PROGRESS, 1, CARLA),
      NOT_FOUND,
    );
  });

  it("edita só quem criou, com null para limpar o prazo e a hora", async () => {
    const task = await create({
      title: "Pedido",
      assigneeId: "user-3",
      dueDate: "2026-12-05",
      dueTime: "09:00",
    });

    await expectApiError(tasks.updateTask(task.id, { title: "Outro" }, 1, BRUNO), NOT_ALLOWED);
    await expectApiError(tasks.updateTask(task.id, { title: "Outro" }, undefined, ANA), NO_VERSION);
    await expectApiError(tasks.updateTask(task.id, {}, 1, ANA), {
      status: 400,
      details: { field: "body", reason: "empty_update" },
    });
    await expectApiError(tasks.updateTask(task.id, { status: "done" }, 1, ANA), {
      status: 400,
      details: { field: "status" },
    });
    await expectApiError(
      tasks.updateTask(task.id, { dueDate: null, dueTime: "10:00" }, 1, ANA),
      { status: 400, details: { field: "dueTime", reason: "due_time_without_date" } },
    );

    const updated = await tasks.updateTask(task.id, { title: " Novo ", dueDate: null }, 1, ANA);
    expect(updated).toMatchObject({ title: "Novo", version: 2 });
    expect(updated).not.toHaveProperty("dueDate");
    expect(updated).not.toHaveProperty("dueTime");

    // Nada muda: devolve a tarefa, mesmo com a versão antiga.
    await expect(tasks.updateTask(task.id, { title: "Novo" }, 1, ANA)).resolves.toEqual(updated);
    await expectApiError(tasks.updateTask(task.id, { title: "Outro" }, 1, ANA), OUTDATED);
  });

  it("troca o responsável, e o anterior deixa de ver a tarefa", async () => {
    const task = await create({ title: "Pedido", assigneeId: "user-3" });

    await expectApiError(tasks.updateTask(task.id, { assigneeId: "user-5" }, 1, ANA), {
      status: 400,
      details: { field: "assigneeId", reason: "assignee_not_eligible" },
    });
    await tasks.updateTask(task.id, { assigneeId: "user-6" }, 1, ANA);

    await expectApiError(tasks.getTask(task.id, BRUNO), NOT_FOUND);
    await expect(tasks.getTask(task.id, CARLA)).resolves.toMatchObject({
      createdBy: { id: "user-2", name: expect.any(String), jobTitleName: expect.any(String) },
      assignee: { id: "user-6", jobTitleName: expect.any(String) },
    });
  });

  it("devolve com o motivo, e a tarefa volta a quem criou sem responsável", async () => {
    const task = await create({ title: "Pedido", assigneeId: "user-3" });

    await expectApiError(tasks.returnTask(task.id, "   ", 1, BRUNO), {
      status: 400,
      details: { field: "reason", reason: "required" },
    });
    await expectApiError(tasks.returnTask(task.id, "a".repeat(501), 1, BRUNO), {
      status: 400,
      details: { field: "reason", reason: "invalid_format" },
    });
    await expectApiError(tasks.returnTask(task.id, "Motivo", 1, ANA), NOT_ALLOWED);
    await expectApiError(tasks.returnTask(task.id, "Motivo", undefined, BRUNO), NO_VERSION);
    await expect(
      tasks.returnTask(task.id, " Sem material ", 1, BRUNO),
    ).resolves.toBeUndefined();

    await expectApiError(tasks.getTask(task.id, BRUNO), NOT_FOUND);
    const detail = await tasks.getTask(task.id, ANA);
    expect(detail).toMatchObject({
      returned: true,
      reminder: false,
      status: TASK_STATUS.TODO,
      returnInfo: {
        returnedById: "user-3",
        returnedBy: { id: "user-3", jobTitleName: expect.any(String) },
        reason: "Sem material",
      },
    });
    expect(detail).not.toHaveProperty("assigneeId");
    const { items } = await tasks.listMyTasks({ box: TASK_BOXES.SENT }, ANA);
    expect(items[0]).toMatchObject({ returned: true, returnedBy: { id: "user-3" } });
    expect(items[0]).not.toHaveProperty("assignee");
    expect(items[0].returnedBy).not.toHaveProperty("jobTitleName");

    // Reatribuir limpa a devolução.
    const reassigned = await tasks.updateTask(task.id, { assigneeId: "user-6" }, 2, ANA);
    expect(reassigned).toMatchObject({ returned: false, assigneeId: "user-6" });
    expect(reassigned).not.toHaveProperty("returnInfo");
  });

  it("exclui só o lembrete", async () => {
    const reminder = await create({ title: "Lembrete" });
    const task = await create({ title: "Pedido", assigneeId: "user-3" });

    await expectApiError(tasks.deleteTask(task.id, 1, ANA), NOT_ALLOWED);
    await expectApiError(tasks.deleteTask(reminder.id, 1, BRUNO), NOT_FOUND);
    await expectApiError(tasks.deleteTask(reminder.id, 2, ANA), OUTDATED);
    await expect(tasks.deleteTask(reminder.id, 1, ANA)).resolves.toBeUndefined();

    await expectApiError(tasks.getTask(reminder.id, ANA), NOT_FOUND);
    expect((await tasks.listMyTasks({ box: TASK_BOXES.REMINDERS }, ANA)).items).toEqual([]);
  });
});
