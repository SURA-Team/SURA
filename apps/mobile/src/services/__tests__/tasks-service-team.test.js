// Cliente e mock do Painel da equipe (SPEC-038, T002), pelo contrato
// `gerenciamento-de-tarefas.openapi.yaml`: rotas e query de `getTeamAccess`,
// `getTeamPanel` e `listTeamMemberTasks`; no mock, a equipe do gestor de teste,
// os indicadores sem lembretes, o filtro, `canAssign` e a leitura do gestor só
// para leitura (409 nas alterações).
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
const { MOCK_CHAT_ACCOUNT_IDS } = require("../mocks/fixtures/chat-fixtures");
const { ApiRequestError } = require("../http/errors");
const { ROLES } = require("../permissions/roles");

const { TASK_ERROR_CODES, TASK_SECTIONS, TASK_STATUS } = tasks;

// `gestor@sura.test` responde pelos setores do Hotel de Manaus (property-4) e
// pela Recepção da property-8. user-2 (Recepção), user-3 (Governança) e user-6
// (Copa) são da property-4; user-7 é da Recepção da property-8.
const MANAGER = { roles: [ROLES.MANAGER], userId: MOCK_CHAT_ACCOUNT_IDS.manager };
const SECTOR_MANAGER = { roles: [ROLES.MANAGER], userId: MOCK_CHAT_ACCOUNT_IDS.sectorManager };
const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const FERNANDA = { roles: [ROLES.EMPLOYEE], userId: "user-3" };
const BEATRIZ = { roles: [ROLES.EMPLOYEE], userId: "user-7" };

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

const NOT_MANAGER = { status: 403, code: TASK_ERROR_CODES.TASK_TEAM_NOT_MANAGER, details: {} };
const NOT_FOUND = { status: 404, code: TASK_ERROR_CODES.TASK_NOT_FOUND };
const NOT_ALLOWED = { status: 409, code: TASK_ERROR_CODES.TASK_ACTION_NOT_ALLOWED };

describe("Painel da equipe pela API", () => {
  let calls;

  function respond(status, body) {
    global.fetch = jest.fn(async (url, init) => {
      calls.push({ url, ...init });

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

  it("chama as três rotas com a query do contrato", async () => {
    respond(200, { success: true, data: { isManager: true } });

    await expect(tasks.getTeamAccess()).resolves.toEqual({ isManager: true });
    await tasks.getTeamPanel();
    await tasks.getTeamPanel({ propertyId: "property-1", sectorId: "sector-1" });
    await tasks.listTeamMemberTasks("user/7", { section: TASK_SECTIONS.COMPLETED, page: 2 });

    expect(calls.map((call) => [call.method, call.url])).toEqual([
      ["GET", `${API_BASE_URL}/api/v1/tasks/team/access`],
      ["GET", `${API_BASE_URL}/api/v1/tasks/team`],
      ["GET", `${API_BASE_URL}/api/v1/tasks/team?propertyId=property-1&sectorId=sector-1`],
      [
        "GET",
        `${API_BASE_URL}/api/v1/tasks/team/members/user%2F7/tasks?section=completed&page=2&pageSize=50`,
      ],
    ]);
  });

  it("transforma o 403 de quem não é gestor em ApiRequestError", async () => {
    respond(403, {
      success: false,
      error: { code: "TASK_TEAM_NOT_MANAGER", message: "Você não é gestor de uma equipe.", details: {} },
    });

    await expectApiError(tasks.getTeamPanel(), NOT_MANAGER);
  });
});

describe("Painel da equipe pelo mock", () => {
  let key;

  function create(input, author) {
    key += 1;

    return tasks.createTask(input, `chave-${key}`, author);
  }

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetTasksMock();
    key = 0;
    jest.useFakeTimers({ now: new Date(2026, 11, 8, 12, 0), doNotFake: REAL_TIMERS });
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  it("diz quem é gestor", async () => {
    await expect(tasks.getTeamAccess(MANAGER)).resolves.toEqual({ isManager: true });
    await expect(tasks.getTeamAccess(CARLOS)).resolves.toEqual({ isManager: false });
  });

  it("recusa o painel de quem não é gestor (1.6)", async () => {
    await expectApiError(tasks.getTeamPanel({}, CARLOS), NOT_MANAGER);
    await expectApiError(tasks.listTeamMemberTasks("user-3", {}, CARLOS), NOT_MANAGER);
  });

  it("conta só as tarefas atribuídas à equipe, sem lembretes (1.1, 1.2 e 1.5)", async () => {
    await create({ title: "Atrasada", assigneeId: "user-2", dueDate: "2026-12-07" }, MANAGER);
    await create({ title: "Hoje", assigneeId: "user-2", dueDate: "2026-12-08" }, MANAGER);
    await create({ title: "Lembrete" }, CARLOS);
    const done = await create({ title: "No prazo", assigneeId: "user-3", dueDate: "2026-12-08" }, MANAGER);
    await tasks.changeTaskStatus(done.id, TASK_STATUS.DONE, done.version, FERNANDA);
    const noDue = await create({ title: "Sem prazo", assigneeId: "user-3" }, MANAGER);
    await tasks.changeTaskStatus(noDue.id, TASK_STATUS.DONE, noDue.version, FERNANDA);

    const panel = await tasks.getTeamPanel({}, MANAGER);

    expect(panel.indicators).toEqual({
      open: 2,
      overdue: 1,
      completedLast30Days: 2,
      onTimePercent: 100,
    });
    const carlos = panel.members.find((member) => member.id === "user-2");
    expect(carlos).toMatchObject({ name: "Carlos Menezes", openCount: 2, overdueCount: 1 });
    expect(panel.generatedAt).toBe(new Date(2026, 11, 8, 12, 0).toISOString());
  });

  it("mostra o percentual nulo sem concluída com prazo e as pessoas com zero (1.3 e 1.7)", async () => {
    const panel = await tasks.getTeamPanel({}, MANAGER);

    expect(panel.indicators.onTimePercent).toBeNull();
    expect(panel.members.every((member) => member.openCount === 0 && member.overdueCount === 0)).toBe(
      true,
    );
  });

  it("traz as pessoas pelo nome, sem o gestor, e quem pode receber atribuição (1.4 e 3.3)", async () => {
    const panel = await tasks.getTeamPanel({}, MANAGER);
    const names = panel.members.map((member) => member.name);

    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b, "pt-BR")));
    expect(panel.members.find((member) => member.id === "user-2").canAssign).toBe(true);
    expect(panel.members.find((member) => member.id === "user-7").canAssign).toBe(false);
    expect(panel.units.length).toBeGreaterThan(1);
  });

  it("diz a propriedade de cada pessoa, a do setor em que ela trabalha", async () => {
    const panel = await tasks.getTeamPanel({}, MANAGER);
    const nameOf = new Map(panel.units.map((unit) => [unit.propertyId, unit.propertyName]));
    const propertyOf = (id) => panel.members.find((member) => member.id === id).propertyName;

    expect(propertyOf("user-2")).toBe(nameOf.get("property-4"));
    expect(propertyOf("user-7")).toBe(nameOf.get("property-8"));
  });

  it("filtra por unidade do gestor e recusa a que não é dele (4.2)", async () => {
    const { units } = await tasks.getTeamPanel({}, MANAGER);
    const reception = units.find((unit) => unit.propertyId === "property-4" && unit.sectorName === "Recepção");

    const filtered = await tasks.getTeamPanel(
      { propertyId: reception.propertyId, sectorId: reception.sectorId },
      MANAGER,
    );

    expect(filtered.members.map((member) => member.id)).toEqual(
      expect.arrayContaining(["user-2"]),
    );
    expect(filtered.members.some((member) => member.id === "user-3")).toBe(false);
    expect(filtered.units).toEqual(units);
    await expectApiError(tasks.getTeamPanel({ propertyId: "property-2" }, MANAGER), {
      status: 400,
      details: { field: "propertyId", reason: "invalid_format" },
    });
    await expectApiError(tasks.getTeamPanel({ sectorId: reception.sectorId }, MANAGER), {
      status: 400,
      details: { field: "propertyId", reason: "required" },
    });
  });

  it("tem uma unidade só para o gestor do setor (4.3)", async () => {
    const panel = await tasks.getTeamPanel({}, SECTOR_MANAGER);

    expect(panel.units).toHaveLength(1);
  });

  it("lista as tarefas da pessoa e abre o detalhe só para leitura (2.1 a 2.3)", async () => {
    const task = await create({ title: "Repor toalhas", assigneeId: "user-7" }, BEATRIZ_COLLEAGUE());
    await create({ title: "Lembrete da Beatriz" }, BEATRIZ);

    const page = await tasks.listTeamMemberTasks("user-7", {}, MANAGER);
    const detail = await tasks.getTask(task.id, MANAGER);

    expect(page.items.map((item) => item.title)).toEqual(["Repor toalhas"]);
    expect(detail.id).toBe(task.id);
    await expectApiError(tasks.updateTask(task.id, { title: "Outro" }, 1, MANAGER), NOT_ALLOWED);
    await expectApiError(tasks.changeTaskStatus(task.id, TASK_STATUS.DONE, 1, MANAGER), NOT_ALLOWED);
    await expectApiError(tasks.returnTask(task.id, "Não", 1, MANAGER), NOT_ALLOWED);
  });

  it("dá 404 para quem não é da equipe e para o lembrete (FR-006)", async () => {
    const reminder = await create({ title: "Lembrete" }, CARLOS);

    await expectApiError(tasks.listTeamMemberTasks("user-1", {}, MANAGER), NOT_FOUND);
    await expectApiError(tasks.getTask(reminder.id, MANAGER), NOT_FOUND);
  });

  it("segue as variações de erro e de equipe vazia", async () => {
    setTasksMockScenario(TASKS_MOCK_SCENARIOS.EMPTY);
    await expect(tasks.getTeamPanel({}, MANAGER)).resolves.toMatchObject({ members: [] });

    setTasksMockScenario(TASKS_MOCK_SCENARIOS.ERROR);
    await expectApiError(tasks.getTeamPanel({}, MANAGER), { status: 503 });
  });
});

/** Gustavo Martins (user-8), da mesma propriedade da Beatriz, atribui a ela. */
function BEATRIZ_COLLEAGUE() {
  return { roles: [ROLES.EMPLOYEE], userId: "user-8" };
}
