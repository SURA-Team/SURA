// Busca de tarefas no aplicativo, sem tela (SPEC-039, T002 e T010): o pedido que a
// busca manda, a orientação sem chamar (cenário 1.3), a espera de 400 ms, o
// descarte da resposta antiga e as páginas sem repetir (cenário 1.8), sobre o mock
// de cliente do serviço.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

// A volta do foco e a da conexão são testadas nas telas (`task-search.test.js`).
jest.mock("expo-router", () => ({
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const {
  countTaskSearchFilters,
  emptyTaskSearchFilters,
  hasTaskSearchFilters,
  mergeTaskSearchPage,
  TASK_SEARCH_DEBOUNCE_MS,
  TASK_SEARCH_PHASES,
  taskSearchPhaseOf,
  taskSearchRequestOf,
} = require("@/features/tasks/search/task-search-model");
const tasksService = require("@/services/tasks/tasks-service");
const useTaskSearch = require("@/features/tasks/search/useTaskSearch").default;
const { assigneeSearchOf } = require("@/features/tasks/search/useSearchAssignees");
const { toQueryString } = require("@/services/http/query-string");

const { TASK_SEARCH_DUE, TASK_SEARCH_SCOPES, TASK_SEARCH_STATUS } = tasksService;
const filters = (changes = {}) => ({ ...emptyTaskSearchFilters(), ...changes });

describe("quando a busca vai ao servidor", () => {
  it("sem nada, é a tela inicial; com uma letra e sem filtro, a orientação (cenário 1.3)", () => {
    expect(taskSearchPhaseOf("", filters())).toBe(TASK_SEARCH_PHASES.IDLE);
    expect(taskSearchPhaseOf("   ", filters())).toBe(TASK_SEARCH_PHASES.IDLE);
    expect(taskSearchPhaseOf(" a ", filters())).toBe(TASK_SEARCH_PHASES.TOO_SHORT);
    // O servidor conta caracteres: um emoji é um, embora `length` dê 2.
    expect(taskSearchPhaseOf("😀", filters())).toBe(TASK_SEARCH_PHASES.TOO_SHORT);
    expect(taskSearchPhaseOf("😀😀", filters())).toBe(TASK_SEARCH_PHASES.READY);
    expect(taskSearchRequestOf("😀", filters({ due: TASK_SEARCH_DUE.TODAY }))).not.toHaveProperty("q");
    expect(assigneeSearchOf("😀")).toBe("");
    expect(taskSearchRequestOf("a", filters())).toBeNull();
  });

  it("com 2 letras ou com um filtro, a busca vai (cenários 1.1 e 3.6)", () => {
    expect(taskSearchRequestOf(" lâmpada ", filters())).toEqual({
      scope: TASK_SEARCH_SCOPES.MINE,
      q: "lâmpada",
    });
    expect(taskSearchRequestOf("", filters({ due: TASK_SEARCH_DUE.OVERDUE }))).toEqual({
      scope: TASK_SEARCH_SCOPES.MINE,
      due: TASK_SEARCH_DUE.OVERDUE,
    });
  });

  it("com uma letra e um filtro, só os filtros vão", () => {
    expect(
      taskSearchRequestOf("a", filters({ status: [TASK_SEARCH_STATUS.DONE] })),
    ).toEqual({ scope: TASK_SEARCH_SCOPES.MINE, status: [TASK_SEARCH_STATUS.DONE] });
  });

  it("manda os filtros escolhidos, e o período tira a opção rápida do prazo", () => {
    const chosen = filters({
      status: [TASK_SEARCH_STATUS.TODO, TASK_SEARCH_STATUS.RETURNED],
      assignee: { id: "u-2", name: "Bruno" },
      due: TASK_SEARCH_DUE.TODAY,
      dueFrom: "2026-12-10",
      dueTo: "2026-12-12",
    });

    expect(taskSearchRequestOf("vistoria", chosen, TASK_SEARCH_SCOPES.MINE)).toEqual({
      scope: TASK_SEARCH_SCOPES.MINE,
      q: "vistoria",
      status: ["todo", "returned"],
      assigneeId: "u-2",
      dueFrom: "2026-12-10",
      dueTo: "2026-12-12",
    });
    expect(hasTaskSearchFilters(chosen)).toBe(true);
    expect(countTaskSearchFilters(chosen)).toBe(4);
    expect(countTaskSearchFilters(filters())).toBe(0);
  });

  it("o status vai repetido na consulta, como o contrato pede", () => {
    expect(toQueryString({ q: "ab", status: ["todo", "done"], due: undefined })).toBe(
      "?q=ab&status=todo&status=done",
    );
    expect(toQueryString({ status: [] })).toBe("");
  });

  it("junta as páginas sem repetir item", () => {
    expect(
      mergeTaskSearchPage([{ id: "a" }, { id: "b" }], { items: [{ id: "b" }, { id: "c" }] }),
    ).toEqual([{ id: "a" }, { id: "b" }, { id: "c" }]);
  });
});

// --- Mock de cliente (o mesmo comportamento do servidor) ---------------------

const ANA = { userId: "user-2", roles: ["employee"] };
const BRUNO = { userId: "user-3", roles: ["employee"] };
let sequence = 0;

async function createTask(input, author = ANA) {
  sequence += 1;

  return tasksService.createTask(input, `chave-${sequence}`, author);
}

describe("mock de searchTasks e de listSearchAssignees", () => {
  beforeEach(() => {
    require("@/services/tasks/tasks-service.mock").resetTasksMock();
  });

  it("acha sem acento e sem caixa, pelo começo das palavras, só no que a pessoa vê", async () => {
    const lamp = await createTask({ title: "Trocar Lâmpada do 204" });
    await createTask({ title: "Lâmpada de outra pessoa" }, BRUNO);

    const found = await tasksService.searchTasks({ q: "lampada" }, ANA);

    expect(found.items.map((item) => item.id)).toEqual([lamp.id]);
    expect(found.items[0]).toMatchObject({ box: "reminders", status: "todo" });
    expect((await tasksService.searchTasks({ q: "ampada" }, ANA)).items).toEqual([]);
  });

  it("recusa a busca sem texto e sem filtro, a letra só e o escopo da equipe", async () => {
    await expect(tasksService.searchTasks({}, ANA)).rejects.toMatchObject({
      status: 400,
      details: { field: "q", reason: "required" },
    });
    await expect(tasksService.searchTasks({ q: "a" }, ANA)).rejects.toMatchObject({
      status: 400,
      details: { field: "q" },
    });
    await expect(
      tasksService.searchTasks({ q: "ab", scope: TASK_SEARCH_SCOPES.TEAM }, ANA),
    ).rejects.toMatchObject({ status: 403, code: "TASK_TEAM_NOT_MANAGER" });
    await expect(
      tasksService.searchTasks({ due: "today", dueFrom: "2026-12-10" }, ANA),
    ).rejects.toMatchObject({ status: 400, details: { field: "due" } });
  });

  it("ordena as abertas pelo prazo, sem prazo no fim, e depois as concluídas", async () => {
    const noDue = await createTask({ title: "Vistoria sem prazo" });
    const later = await createTask({ title: "Vistoria depois", dueDate: "2099-01-02" });
    const sooner = await createTask({ title: "Vistoria antes", dueDate: "2099-01-01" });
    const done = await createTask({ title: "Vistoria feita" });
    await tasksService.changeTaskStatus(done.id, "done", done.version, ANA);

    const found = await tasksService.searchTasks({ q: "vistoria" }, ANA);

    expect(found.items.map((item) => item.id)).toEqual([sooner.id, later.id, noDue.id, done.id]);
  });

  it("lista só os responsáveis do que a pessoa vê", async () => {
    await createTask({ title: "Só minha" });
    await createTask({ title: "De outra pessoa" }, BRUNO);

    const people = await tasksService.listSearchAssignees({}, ANA);

    expect(people.items.map((item) => item.id)).toEqual([ANA.userId]);
  });
});

// --- Hook ---------------------------------------------------------------------

function renderSearch(initialProps) {
  const result = { current: null };

  function Probe(props) {
    result.current = useTaskSearch(props);
    return null;
  }

  let renderer;
  act(() => {
    renderer = create(React.createElement(Probe, initialProps));
  });

  return {
    result,
    rerender: (props) => act(() => renderer.update(React.createElement(Probe, props))),
    unmount: () => act(() => renderer.unmount()),
  };
}

const page = (ids, pageNumber = 1, totalPages = 1) => ({
  items: ids.map((id) => ({ id })),
  pagination: { page: pageNumber, pageSize: 50, totalItems: ids.length, totalPages },
});

async function waitDebounce() {
  await act(async () => {
    jest.advanceTimersByTime(TASK_SEARCH_DEBOUNCE_MS);
  });
}

describe("useTaskSearch", () => {
  let search;

  beforeEach(() => {
    jest.useFakeTimers();
    search = jest.spyOn(tasksService, "searchTasks");
  });

  afterEach(() => {
    jest.useRealTimers();
    jest.restoreAllMocks();
  });

  it("não chama sem pedido (cenário 1.3) e espera 400 ms sem digitar", async () => {
    search.mockResolvedValue(page(["a"]));
    const view = renderSearch({ request: null, context: ANA });
    await waitDebounce();
    expect(search).not.toHaveBeenCalled();

    view.rerender({ request: { scope: "mine", q: "la" }, context: ANA });
    view.rerender({ request: { scope: "mine", q: "lam" }, context: ANA });
    await act(async () => {
      jest.advanceTimersByTime(TASK_SEARCH_DEBOUNCE_MS - 1);
    });
    expect(search).not.toHaveBeenCalled();
    expect(view.result.current.isWaiting).toBe(true);

    await act(async () => {
      jest.advanceTimersByTime(1);
    });
    expect(search).toHaveBeenCalledTimes(1);
    expect(search.mock.calls[0][0]).toEqual({ scope: "mine", q: "lam", page: 1, pageSize: 50 });
    expect(view.result.current.items).toEqual([{ id: "a" }]);
    view.unmount();
  });

  it("descarta a resposta do texto antigo que chega depois da nova", async () => {
    let resolveOld;
    search
      .mockImplementationOnce(() => new Promise((resolve) => (resolveOld = resolve)))
      .mockResolvedValueOnce(page(["novo"]));
    const view = renderSearch({ request: { scope: "mine", q: "ve" }, context: ANA });
    await waitDebounce();

    view.rerender({ request: { scope: "mine", q: "vel" }, context: ANA });
    await waitDebounce();
    await act(async () => resolveOld(page(["antigo"])));

    expect(view.result.current.items).toEqual([{ id: "novo" }]);
    view.unmount();
  });

  it("carrega a página seguinte sem repetir (cenário 1.8) e limpa na hora sem pedido", async () => {
    search
      .mockResolvedValueOnce(page(["a", "b"], 1, 2))
      .mockResolvedValueOnce(page(["b", "c"], 2, 2));
    const view = renderSearch({ request: { scope: "mine", q: "ab" }, context: ANA });
    await waitDebounce();
    expect(view.result.current.hasMore).toBe(true);

    await act(async () => view.result.current.loadMore());

    expect(view.result.current.items.map((item) => item.id)).toEqual(["a", "b", "c"]);
    expect(view.result.current.hasMore).toBe(false);
    expect(search.mock.calls[1][0]).toMatchObject({ q: "ab", page: 2 });

    view.rerender({ request: null, context: ANA });
    expect(view.result.current.items).toEqual([]);
    view.unmount();
  });

  it("avisa a falha e não repete sozinha", async () => {
    const failure = Object.assign(new Error("sem rede"), { code: "NETWORK_ERROR" });
    search.mockRejectedValueOnce(failure).mockResolvedValueOnce(page(["a"]));
    const onFailure = jest.fn();
    const view = renderSearch({ request: { scope: "mine", q: "ab" }, context: ANA, onFailure });
    await waitDebounce();

    expect(view.result.current.error).toBe(failure);
    expect(onFailure).toHaveBeenCalledWith(failure);
    expect(search).toHaveBeenCalledTimes(1);

    await act(async () => view.result.current.reload());
    expect(view.result.current).toMatchObject({ error: null, items: [{ id: "a" }] });
    view.unmount();
  });
});
