// Filtro "Minhas / Equipe" da busca (SPEC-039, T019; história 2; frames TAR 39.02 e
// 39.10), sobre o mock: só para o gestor (2.5), com "Minhas" no começo (D11), as tarefas
// da equipe sem os lembretes dela (2.2, 2.3 e 2.4), o responsável da equipe no filtro, a
// falha e quem deixa de ser gestor com a tela aberta.
const {
  act,
  ANA,
  apiError,
  changeNetwork,
  contextOf,
  createTask,
  path,
  press,
  pressable,
  render,
  screen,
  setUp,
  tasksService,
  tearDown,
  texts,
  type,
} = require("../test-support/task-screens");
const {
  BEATRIZ,
  CARLOS,
  day,
  FERNANDA,
  MANAGER,
  SECTOR_MANAGER,
} = require("@/features/tasks/test-support/team-fixtures");
const TaskNote = require("@/features/tasks/components/TaskNote").default;
const TaskSearchItem = require("@/features/tasks/components/TaskSearchItem").default;
const { TASK_SEARCH_DEBOUNCE_MS } = require("@/features/tasks/search/task-search-model");

jest.setTimeout(30000);

const FIELD = "Buscar no título ou na descrição";
const SEARCH = "/tasks/search";
// Da propriedade da Beatriz, fora da equipe do gestor.
const GUSTAVO = Object.freeze({ id: "user-8", roles: ["employee"] });
const TEAM_NOTE = "Tarefas da equipe abrem só para ver, menos as que você criou.";

beforeEach(setUp);
afterEach(tearDown);

/** Espera a pausa da digitação e deixa a resposta do mock chegar. */
async function waitSearch() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, TASK_SEARCH_DEBOUNCE_MS + 50));
  });
}

async function search(text) {
  await type(FIELD, text);
  await waitSearch();
}

async function choose(label) {
  await press(pressable(label));
  await waitSearch();
}

/** As opções do filtro na tela, com a escolhida. */
const tabs = () =>
  screen()
    .findAll((node) => typeof node.type === "string" && node.props.accessibilityRole === "tab")
    .map(({ props }) => [props.accessibilityLabel, props.accessibilityState.selected]);
const titles = () =>
  screen()
    .findAllByType(TaskSearchItem)
    .map((node) => node.props.item.title);
const notes = () => screen().findAllByType(TaskNote).map((node) => node.props.message);

describe("para quem o filtro aparece", () => {
  it("cenário 2.5: quem não é gestor não vê o filtro, e a tela é a do TAR 39.01", async () => {
    await render(ANA, [SEARCH]);

    expect(tabs()).toEqual([]);
    expect(texts()).toContain("Em tudo o que você pode ver, até nas tarefas concluídas antigas.");
  });

  it("o gestor começa em Minhas, com os textos dele (TAR 39.02)", async () => {
    await render(MANAGER, [SEARCH]);

    expect(tabs()).toEqual([
      ["Minhas", true],
      ["Equipe", false],
    ]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nas suas tarefas e nas da sua equipe.",
        "Busque pelo título ou pela descrição",
        "Em Equipe aparecem as tarefas das pessoas da sua equipe. Os lembretes pessoais delas não aparecem.",
      ]),
    );
  });

  it("sem resposta sobre ser gestor, o filtro não aparece e a busca funciona", async () => {
    await createTask({ title: "Lavar cortina" }, MANAGER);
    jest
      .spyOn(tasksService, "getTeamAccess")
      .mockRejectedValue(apiError(503, "SERVICE_UNAVAILABLE"));
    await render(MANAGER, [SEARCH]);

    await search("cortina");

    expect(tabs()).toEqual([]);
    expect(titles()).toEqual(["Lavar cortina"]);
  });
});

describe("quando o servidor volta", () => {
  it("a nova tentativa traz os resultados e o filtro do gestor", async () => {
    await createTask({ title: "Lavar cortina" }, MANAGER);
    const down = () => Promise.reject(apiError(0, "NETWORK_ERROR"));
    const access = jest.spyOn(tasksService, "getTeamAccess").mockImplementation(down);
    const searching = jest.spyOn(tasksService, "searchTasks").mockImplementation(down);
    await render(MANAGER, [SEARCH]);
    await search("cortina");
    expect(texts()).toContain("Não foi possível buscar agora");
    expect(tabs()).toEqual([]);

    access.mockRestore();
    searching.mockRestore();
    await press(pressable("Tentar novamente"));
    await waitSearch();

    expect(titles()).toEqual(["Lavar cortina"]);
    expect(tabs()).toEqual([
      ["Minhas", true],
      ["Equipe", false],
    ]);
  });
});

describe("a busca na equipe", () => {
  it("cenários 2.2 a 2.4: Minhas e Equipe trazem tarefas diferentes, sem os lembretes (TAR 39.10)", async () => {
    await createTask(
      { title: "Trocar as cortinas do 305", assigneeId: CARLOS.id, dueDate: day(-1), dueTime: "16:00" },
      FERNANDA,
    );
    const washed = await createTask({ title: "Lavar as cortinas", assigneeId: FERNANDA.id }, MANAGER);
    await tasksService.changeTaskStatus(washed.id, "done", washed.version, contextOf(FERNANDA));
    await createTask({ title: "Cortina: lembrete do Carlos" }, CARLOS);
    await createTask({ title: "Cortina: lembrete do gestor" }, MANAGER);
    await render(MANAGER, [SEARCH]);

    await search("cortina");
    expect(titles()).toEqual(["Cortina: lembrete do gestor", "Lavar as cortinas"]);
    expect(texts()).toContain("Enviada");
    expect(notes()).toEqual([]);

    await choose("Equipe");

    expect(titles()).toEqual(["Trocar as cortinas do 305", "Lavar as cortinas"]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "2 tarefas",
        "Abertas primeiro",
        `Equipe · ${CARLOS.name}`,
        "Ontem, 16:00",
        `De ${FERNANDA.name} para ${CARLOS.name}`,
        `Equipe · ${FERNANDA.name}`,
        `De você para ${FERNANDA.name}`,
      ]),
    );
    // Uma lista só, mesmo com abertas e concluídas, e o aviso no fim.
    expect(texts().some((text) => /^(ABERTAS|CONCLUÍDAS) ·/.test(text))).toBe(false);
    expect(notes()).toEqual([TEAM_NOTE]);

    await choose("Minhas");
    expect(titles()).toEqual(["Cortina: lembrete do gestor", "Lavar as cortinas"]);
  });

  it("cenário 2.3: o resultado da equipe abre o detalhe", async () => {
    const task = await createTask({ title: "Trocar cortina", assigneeId: CARLOS.id }, FERNANDA);
    await render(MANAGER, [SEARCH]);
    await search("cortina");
    await choose("Equipe");

    await press(screen().findByType(TaskSearchItem).findAll((node) => node.props.onPress)[1]);

    expect(path()).toBe(`/tasks/${task.id}`);
    expect(texts().some((text) => text.startsWith("Só para ver."))).toBe(true);
  });

  it("os resultados de Minhas não ficam na tela enquanto os da equipe carregam", async () => {
    await createTask({ title: "Cortina do gestor" }, MANAGER);
    await render(MANAGER, [SEARCH]);
    await search("cortina");
    expect(titles()).toEqual(["Cortina do gestor"]);

    await press(pressable("Equipe"));

    expect(titles()).toEqual([]);
    expect(texts()).toContain("Buscando…");
    await waitSearch();
    expect(texts()).toContain("Nenhuma tarefa encontrada");
  });

  it("em Equipe, o filtro de responsável lista só quem tem tarefa da equipe", async () => {
    await createTask({ title: "Trocar cortina", assigneeId: CARLOS.id }, FERNANDA);
    await createTask({ title: "Lembrete do gestor" }, MANAGER);
    const spy = jest.spyOn(tasksService, "listSearchAssignees");
    await render(MANAGER, [SEARCH]);
    await choose("Equipe");

    await press(pressable("Filtro Responsável"));
    await press(pressable("Responsável: Todas as pessoas"));
    await waitSearch();

    expect(spy.mock.calls.at(-1)[0]).toMatchObject({ scope: "team" });
    expect(texts()).toContain(CARLOS.name);
    expect(texts()).not.toContain("Você");
  });

  it("o gestor de um setor só também tem o filtro, e não alcança a equipe de outro", async () => {
    await createTask({ title: "Trocar cortina", assigneeId: CARLOS.id }, FERNANDA);
    await render(SECTOR_MANAGER, [SEARCH]);
    await search("cortina");

    await choose("Equipe");

    expect(titles()).toEqual([]);
    expect(texts()).toContain("Nenhuma tarefa encontrada");
  });

  it("o gestor de mais de uma propriedade acha a tarefa da pessoa de outra", async () => {
    // O gestor não atribui a ela, mas vê o que outra pessoa atribuiu (SPEC-038, 3.3).
    await createTask({ title: "Trocar cortina da copa", assigneeId: BEATRIZ.id }, GUSTAVO);
    await createTask({ title: "Cortina: lembrete da Beatriz" }, BEATRIZ);
    await render(MANAGER, [SEARCH]);
    await search("cortina");
    expect(titles()).toEqual([]);

    await choose("Equipe");

    expect(titles()).toEqual(["Trocar cortina da copa"]);
  });
});

describe("quando a equipe não pode ser consultada", () => {
  it("a equipe fora do ar mostra a falha, e Minhas continua funcionando (TAR 39.11)", async () => {
    await createTask({ title: "Cortina do gestor" }, MANAGER);
    const real = tasksService.searchTasks;
    jest.spyOn(tasksService, "searchTasks").mockImplementation((params, context) =>
      params.scope === "team"
        ? Promise.reject(apiError(503, "SERVICE_UNAVAILABLE"))
        : real(params, context),
    );
    await render(MANAGER, [SEARCH]);
    await search("cortina");

    await choose("Equipe");
    expect(texts()).toContain("Não foi possível buscar agora");

    await choose("Minhas");
    expect(titles()).toEqual(["Cortina do gestor"]);
  });

  it("a falha de Minhas não aparece em Equipe, que ainda vai buscar", async () => {
    await createTask({ title: "Cortina do gestor" }, MANAGER);
    const spy = jest
      .spyOn(tasksService, "searchTasks")
      .mockRejectedValue(apiError(503, "SERVICE_UNAVAILABLE"));
    await render(MANAGER, [SEARCH]);
    await search("cortina");
    expect(texts()).toContain("Não foi possível buscar agora");

    spy.mockRestore();
    await press(pressable("Equipe"));

    expect(texts()).not.toContain("Não foi possível buscar agora");
    expect(texts()).toContain("Buscando…");
    await waitSearch();
    expect(texts()).toContain("Nenhuma tarefa encontrada");
  });

  it("quem deixa de ser gestor volta a Minhas, sem o filtro e sem aviso de acesso negado", async () => {
    await createTask({ title: "Cortina do gestor" }, MANAGER);
    const real = tasksService.searchTasks;
    jest.spyOn(tasksService, "searchTasks").mockImplementation((params, context) =>
      params.scope === "team"
        ? Promise.reject(apiError(403, "TASK_TEAM_NOT_MANAGER", {}))
        : real(params, context),
    );
    await render(MANAGER, [SEARCH]);
    await search("cortina");

    await choose("Equipe");
    await waitSearch();

    expect(tabs()).toEqual([]);
    expect(texts()).not.toContain("Você não pode ver tarefas");
    expect(titles()).toEqual(["Cortina do gestor"]);
  });

  it("quem deixa de ser gestor na escolha do responsável vê as pessoas de Minhas", async () => {
    await createTask({ title: "Cortina do gestor" }, MANAGER);
    const real = tasksService.listSearchAssignees;
    const spy = jest
      .spyOn(tasksService, "listSearchAssignees")
      .mockImplementation((params, context) =>
        params.scope === "team"
          ? Promise.reject(apiError(403, "TASK_TEAM_NOT_MANAGER", {}))
          : real(params, context),
      );
    await render(MANAGER, [SEARCH]);
    await choose("Equipe");

    await press(pressable("Filtro Responsável"));
    await press(pressable("Responsável: Todas as pessoas"));
    await waitSearch();

    expect(spy.mock.calls.map(([params]) => params.scope)).toEqual(["team", "mine"]);
    expect(texts()).not.toContain("Não foi possível carregar as pessoas");
    expect(texts()).toContain("Você");

    await press(pressable("Voltar"));
    await press(pressable("Fechar"));
    expect(tabs()).toEqual([]);
  });

  it("sem conexão, o filtro fica na tela, sem trocar", async () => {
    await render(MANAGER, [SEARCH]);

    await changeNetwork(false);

    expect(tabs()).toHaveLength(2);
    expect(pressable("Equipe").props.disabled).toBe(true);
  });
});
