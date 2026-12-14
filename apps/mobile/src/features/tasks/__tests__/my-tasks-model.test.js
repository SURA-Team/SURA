// Modelo de Minhas tarefas (SPEC-036, T029): o estado de cada aba, a junção das
// páginas, os grupos na ordem do servidor e os textos dos frames TAR 36.01 a
// 36.04.
const {
  completedLabelOf,
  createMyTasksState,
  dueLabelOf,
  groupsOf,
  hasMorePages,
  isBoxEmpty,
  listBadgeOf,
  mergeTaskPages,
  MY_TASKS_ACTIONS: ACTIONS,
  myTasksReducer,
  needsLoad,
  personLineOf,
  TASK_BADGES,
} = require("@/features/tasks/my-tasks-model");
const { TASK_BOXES, TASK_SECTIONS } = require("@/services/tasks/tasks-service");

// Terça-feira, 2 de dezembro de 2025, às 12h: a semana dos frames.
const NOW = new Date(2025, 11, 2, 12, 0);

const RECEIVED_OPEN = { box: TASK_BOXES.RECEIVED, section: TASK_SECTIONS.OPEN };
const COUNTS = { overdue: 1, today: 2, upcoming: 0, noDueDate: 4, completed: 3 };

const result = (ids, pagination = {}, counts = COUNTS) => ({
  items: ids.map((id) => ({ id })),
  counts,
  pagination: { page: 1, totalPages: 1, ...pagination },
});
const run = (actions, state = createMyTasksState()) => actions.reduce(myTasksReducer, state);
const openOf = (state) => state.received.open;

describe("estado das abas", () => {
  it("começa sem nada pedido, e a seção pedida não é pedida de novo", () => {
    const state = createMyTasksState();

    expect(Object.keys(state)).toEqual(["reminders", "received", "sent"]);
    expect(needsLoad(openOf(state))).toBe(true);

    const loading = run([{ type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 }], state);
    expect(needsLoad(openOf(loading))).toBe(false);
    expect(needsLoad(loading.sent.open)).toBe(true);
  });

  it("guarda os itens, a página e as contagens só da aba pedida", () => {
    const state = run([
      { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 },
      {
        type: ACTIONS.LOAD_SUCCEEDED,
        ...RECEIVED_OPEN,
        request: 1,
        results: [result(["a", "b"], { totalPages: 2 })],
      },
    ]);

    expect(openOf(state)).toMatchObject({ isLoading: false, page: 1, totalPages: 2 });
    expect(hasMorePages(openOf(state))).toBe(true);
    expect(state.received.counts).toBe(COUNTS);
    expect(state.reminders).toEqual(createMyTasksState().reminders);
  });

  it("junta a página seguinte sem repetir item, até o fim da lista", () => {
    const state = run([
      { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 },
      {
        type: ACTIONS.LOAD_SUCCEEDED,
        ...RECEIVED_OPEN,
        request: 1,
        results: [result(["a", "b"], { totalPages: 2 })],
      },
      { type: ACTIONS.MORE_STARTED, ...RECEIVED_OPEN, request: 2 },
      {
        type: ACTIONS.MORE_SUCCEEDED,
        ...RECEIVED_OPEN,
        request: 2,
        result: result(["b", "c"], { page: 2, totalPages: 2 }),
      },
    ]);

    expect(openOf(state).items.map((item) => item.id)).toEqual(["a", "b", "c"]);
    expect(hasMorePages(openOf(state))).toBe(false);
    expect(mergeTaskPages([], [{ id: "a" }])).toEqual([{ id: "a" }]);
  });

  it("descarta a resposta de um pedido antigo", () => {
    const state = run([
      { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 },
      { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 2 },
      { type: ACTIONS.LOAD_SUCCEEDED, ...RECEIVED_OPEN, request: 1, results: [result(["velha"])] },
    ]);

    expect(openOf(state)).toMatchObject({ items: null, isLoading: true });
  });

  it("a nova carga mantém os itens, e a falha não se repete sozinha", () => {
    const loaded = run([
      { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 },
      { type: ACTIONS.LOAD_SUCCEEDED, ...RECEIVED_OPEN, request: 1, results: [result(["a"])] },
    ]);

    const stale = run([{ type: ACTIONS.MARKED_STALE }], loaded);
    expect(needsLoad(openOf(stale))).toBe(true);
    // A aba nunca aberta continua sem ser pedida por causa do foco.
    expect(stale.sent.open.stale).toBe(false);

    const error = new Error("falhou");
    const failed = run(
      [
        { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 2 },
        { type: ACTIONS.LOAD_FAILED, ...RECEIVED_OPEN, request: 2, error },
      ],
      stale,
    );
    expect(openOf(failed)).toMatchObject({ items: [{ id: "a" }], error, isLoading: false });
    expect(needsLoad(openOf(failed))).toBe(false);

    const retried = run([{ type: ACTIONS.MARKED_STALE, box: TASK_BOXES.RECEIVED }], failed);
    expect(needsLoad(openOf(retried))).toBe(true);
  });

  it("a mudança de status altera o item no lugar, sem mexer no grupo nem nas contagens", () => {
    const loaded = run([
      { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 },
      {
        type: ACTIONS.LOAD_SUCCEEDED,
        ...RECEIVED_OPEN,
        request: 1,
        results: [
          {
            ...result(["b"]),
            items: [{ id: "a", status: "todo", version: 1, dueGroup: "today" }, { id: "b" }],
          },
        ],
      },
    ]);
    const task = { id: "a", status: "done", version: 2, overdue: false, completedAt: "agora" };

    const changed = run([{ type: ACTIONS.ITEM_CHANGED, box: TASK_BOXES.RECEIVED, task }], loaded);
    expect(openOf(changed).items).toEqual([{ ...task, dueGroup: "today" }, { id: "b" }]);
    expect(changed.received.counts).toBe(COUNTS);

    // A tarefa que já saiu da aba, ou a aba nunca aberta, não muda nada.
    const other = { ...task, id: "z" };
    expect(
      run([{ type: ACTIONS.ITEM_CHANGED, box: TASK_BOXES.RECEIVED, task: other }], loaded),
    ).toBe(loaded);
    expect(run([{ type: ACTIONS.ITEM_CHANGED, box: TASK_BOXES.SENT, task }], loaded)).toBe(loaded);
  });

  describe("contagens que vêm com as concluídas", () => {
    const COMPLETED = { box: TASK_BOXES.RECEIVED, section: TASK_SECTIONS.COMPLETED };
    const counts = { overdue: 0, today: 1, upcoming: 0, noDueDate: 0, completed: 1 };
    const item = { id: "a", status: "todo", dueGroup: "today" };

    /** As abertas carregadas com `items` e, depois, as concluídas com `counts`. */
    function load(items, pagination) {
      return run([
        { type: ACTIONS.LOAD_STARTED, ...RECEIVED_OPEN, request: 1 },
        {
          type: ACTIONS.LOAD_SUCCEEDED,
          ...RECEIVED_OPEN,
          request: 1,
          results: [{ ...result([], pagination, counts), items }],
        },
        { type: ACTIONS.LOAD_STARTED, ...COMPLETED, request: 2 },
        {
          type: ACTIONS.LOAD_SUCCEEDED,
          ...COMPLETED,
          request: 2,
          results: [result(["f"], {}, counts)],
        },
      ]);
    }

    it.each([
      ["iguais às abertas", [item], {}, false],
      ["com uma aberta que falta na lista", [], {}, true],
      ["com uma aberta a menos", [item, { ...item, id: "b" }], {}, true],
      ["com a tarefa noutro grupo", [{ ...item, dueGroup: "upcoming" }], {}, true],
      [
        "com a recém-concluída ainda no lugar",
        [item, { ...item, id: "b", status: "done" }],
        {},
        false,
      ],
      ["com o que falta nas páginas por buscar", [], { totalPages: 2 }, false],
    ])("%s", (_, items, pagination, expected) => {
      expect(needsLoad(openOf(load(items, pagination)))).toBe(expected);
    });
  });

  it("abre e recolhe as concluídas por aba", () => {
    const state = run([
      { type: ACTIONS.EXPANDED_CHANGED, box: TASK_BOXES.SENT, isExpanded: true },
    ]);

    expect(state.sent.isExpanded).toBe(true);
    expect(state.received.isExpanded).toBe(false);
  });
});

describe("grupos", () => {
  it("divide pelo dueGroup do servidor, na ordem dos grupos, com a contagem do bloco", () => {
    const items = [
      // O atraso e o grupo são os que vieram, mesmo que a data diga outra coisa.
      { id: "a", dueGroup: "overdue", dueDate: "2099-01-01" },
      { id: "b", dueGroup: "today" },
      { id: "c", dueGroup: "noDueDate" },
      { id: "d", dueGroup: "today" },
    ];

    const groups = groupsOf(items, COUNTS);

    expect(groups.map((group) => group.title)).toEqual([
      "ATRASADAS · 1",
      "HOJE · 2",
      "SEM PRAZO · 4",
    ]);
    expect(groups.map((group) => group.data.map((item) => item.id))).toEqual([
      ["a"],
      ["b", "d"],
      ["c"],
    ]);
    expect(groups.map((group) => group.isOverdue)).toEqual([true, false, false]);
  });

  it("a aba só é vazia sem nenhuma tarefa, nem concluída", () => {
    const zero = { overdue: 0, today: 0, upcoming: 0, noDueDate: 0, completed: 0 };

    expect(isBoxEmpty(zero)).toBe(true);
    expect(isBoxEmpty({ ...zero, completed: 1 })).toBe(false);
  });
});

describe("textos do item", () => {
  it.each([
    [{}, "Sem prazo"],
    [{ dueDate: "2025-12-02", dueGroup: "today" }, "Hoje"],
    [{ dueDate: "2025-12-02", dueTime: "11:00", dueGroup: "today" }, "Hoje, 11:00"],
    [{ dueDate: "2025-12-03", dueTime: "09:00", dueGroup: "upcoming" }, "Amanhã, 09:00"],
    [{ dueDate: "2025-12-08", dueGroup: "upcoming" }, "Seg, 08/12"],
    [{ dueDate: "2025-12-05", dueGroup: "upcoming" }, "Sex, 05/12"],
    [{ dueDate: "2026-01-05", dueGroup: "upcoming" }, "Seg, 05/01/2026"],
    [
      { dueDate: "2025-12-01", dueTime: "18:00", dueGroup: "overdue", overdue: true },
      "Atrasada · ontem, 18:00",
    ],
    [
      { dueDate: "2025-12-02", dueTime: "08:00", dueGroup: "overdue", overdue: true },
      "Atrasada · hoje, 08:00",
    ],
    [{ dueDate: "2025-11-28", dueGroup: "overdue", overdue: true }, "Atrasada · sex, 28/11"],
  ])("escreve o prazo de %j", (item, label) => {
    expect(dueLabelOf(item, NOW)).toBe(label);
  });

  it("não calcula o atraso: só o que o servidor marcou aparece como atrasada", () => {
    expect(dueLabelOf({ dueDate: "2025-12-01", overdue: false }, NOW)).toBe("Ontem");
  });

  it("escreve a conclusão no horário do aparelho", () => {
    const at = (...parts) => ({ completedAt: new Date(...parts).toISOString() });

    expect(completedLabelOf(at(2025, 11, 1, 17, 20), NOW)).toBe("Concluída ontem, 17:20");
    expect(completedLabelOf(at(2025, 11, 2, 9, 5), NOW)).toBe("Concluída hoje, 09:05");
    expect(completedLabelOf(at(2025, 10, 20, 9, 5), NOW)).toBe("Concluída 20/11, 09:05");
    expect(completedLabelOf({}, NOW)).toBe("Concluída");
  });

  it("mostra a pessoa da aba, e nada quando o nome não veio", () => {
    const person = { id: "user-3", name: "Roberto Lima" };

    expect(personLineOf({ createdBy: person }, TASK_BOXES.RECEIVED)).toBe("De Roberto Lima");
    expect(personLineOf({ assignee: person }, TASK_BOXES.SENT)).toBe("Para Roberto Lima");
    expect(personLineOf({ returned: true, returnedBy: person }, TASK_BOXES.SENT)).toBe(
      "Devolvida por Roberto Lima",
    );
    expect(personLineOf({ createdBy: person }, TASK_BOXES.REMINDERS)).toBeNull();
    expect(personLineOf({}, TASK_BOXES.RECEIVED)).toBeNull();
    expect(personLineOf({}, TASK_BOXES.SENT)).toBeNull();
    expect(personLineOf({ returned: true }, TASK_BOXES.SENT)).toBeNull();
  });

  it("o selo do item é Devolvida, inclusive na concluída, ou Em andamento", () => {
    expect(listBadgeOf({ status: "inProgress" })).toBe(TASK_BADGES.IN_PROGRESS);
    expect(listBadgeOf({ status: "done", returned: true })).toBe(TASK_BADGES.RETURNED);
    expect(listBadgeOf({ status: "todo" })).toBeNull();
    expect(listBadgeOf({ status: "done" })).toBeNull();
  });
});
