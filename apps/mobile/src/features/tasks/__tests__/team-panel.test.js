// Painel da equipe sobre o mock (SPEC-038, T015): os indicadores e as pessoas, sem
// ranking (cenários 1.1 e 1.4), o percentual "sem dado" (1.3; TAR 38.03), a pessoa sem
// tarefas (1.7), o acesso direto de quem não é gestor (1.6; TAR 38.06) e os estados de
// carga, erro e falta de conexão (TAR 38.02, 38.04 e 38.05). A entrada do painel no menu,
// só para gestor (1.6; TAR 38.07; T037), também fica aqui.
const {
  act,
  apiError,
  button,
  changeNetwork,
  contextOf,
  createTask,
  goOffline,
  items,
  path,
  press,
  pressable,
  render,
  root,
  screen,
  setUp,
  tasksMock,
  tasksService,
  tearDown,
  texts,
} = require("@/features/tasks/test-support/task-screens");
const React = require("react");
const AppHeader = require("@/components/layout/AppHeader").default;
const {
  BEATRIZ,
  CARLOS,
  day,
  FERNANDA,
  linkOf,
  MANAGER,
  SECTOR_MANAGER,
} = require("@/features/tasks/test-support/team-fixtures");
const { router } = require("expo-router");
const TeamFilter = require("@/features/tasks/components/TeamFilter").default;
const TeamMemberRow = require("@/features/tasks/components/TeamMemberRow").default;
const { TeamIndicatorsSkeleton } = require("@/features/tasks/components/TeamPanelSkeleton");

const PANEL = "/tasks/team";
const IDLE_MESSAGE =
  "Sua equipe ainda não tem tarefas. O percentual aparece quando houver tarefas concluídas com prazo.";
const FOOTNOTE =
  "Os números contam só as tarefas passadas para a equipe. Lembretes pessoais não entram.";

const rows = () => screen().findAllByType(TeamMemberRow);
const memberRow = (person) => rows().find((node) => node.props.member.id === person.id);
/** A área de toque da linha, com o nome que o leitor de tela lê. */
const rowPressable = (person) => memberRow(person).findAll((node) => Boolean(node.props.onPress))[1];
/** "Abertas: 3", o que o leitor de tela lê em cada indicador. */
const indicators = () =>
  screen()
    .findAll((node) => typeof node.type === "string" && node.props.accessible === true)
    .map((node) => node.props.accessibilityLabel)
    .filter((label) => /^(Abertas|Atrasadas|Concluídas)/.test(label ?? ""));

const complete = (task, user) =>
  tasksService.changeTaskStatus(task.id, "done", task.version, contextOf(user));

/** Sai do painel e volta, o que o consulta de novo. */
async function leaveAndReturn() {
  await act(async () => router.push("/tasks"));
  await act(async () => router.back());
}

beforeEach(setUp);
afterEach(tearDown);

describe("indicadores e pessoas (cenários 1.1, 1.4, 1.5 e 1.7)", () => {
  it("conta as tarefas da equipe, sem os lembretes", async () => {
    await createTask({ title: "Trocar as cortinas", assigneeId: CARLOS.id }, MANAGER);
    await createTask(
      { title: "Repor os itens", assigneeId: CARLOS.id, dueDate: day(-1) },
      FERNANDA,
    );
    await createTask({ title: "Lembrete do Carlos" }, CARLOS);
    const onTime = await createTask(
      { title: "Conferir o enxoval", assigneeId: FERNANDA.id, dueDate: day(1) },
      MANAGER,
    );
    await complete(onTime, FERNANDA);
    const late = await createTask(
      { title: "Limpar o 308", assigneeId: FERNANDA.id, dueDate: day(-2) },
      MANAGER,
    );
    await complete(late, FERNANDA);

    await render(MANAGER, [PANEL]);

    expect(indicators()).toEqual([
      "Abertas: 2",
      "Atrasadas: 1",
      "Concluídas nos últimos 30 dias: 2",
      "Concluídas no prazo (30 dias): 50%",
    ]);
    const { jobTitle, property } = linkOf(CARLOS);
    expect(rowPressable(CARLOS).props.accessibilityLabel).toBe(
      `${CARLOS.name}, ${jobTitle.name} · ${property.name}, 2 abertas, 1 atrasada`,
    );
    // Cenário 1.7: quem não tem tarefa aberta aparece com zero.
    expect(rowPressable(FERNANDA).props.accessibilityLabel).toContain("0 abertas, 0 atrasadas");
  });

  it("lista pelo nome, sem posição nem ordem por desempenho (FR-005)", async () => {
    await createTask({ title: "Trocar as cortinas", assigneeId: FERNANDA.id }, MANAGER);
    await createTask({ title: "Repor os itens", assigneeId: FERNANDA.id }, MANAGER);

    await render(MANAGER, [PANEL]);

    const names = rows().map((node) => node.props.member.name);
    expect(names).toEqual([...names].sort((a, b) => a.localeCompare(b, "pt-BR")));
    expect(names).toEqual(expect.arrayContaining([CARLOS.name, FERNANDA.name, BEATRIZ.name]));
    expect(texts().some((text) => /^\d+º/.test(text))).toBe(false);
    expect(texts()).toContain(`Pessoas da equipe · ${names.length}`);
  });

  it("o toque na pessoa abre as tarefas dela", async () => {
    const task = await createTask({ title: "Trocar as cortinas", assigneeId: CARLOS.id }, MANAGER);
    await render(MANAGER, [PANEL]);

    await press(rowPressable(CARLOS));

    expect(path()).toBe(`${PANEL}/${CARLOS.id}`);
    expect(items().map((node) => node.props.item.id)).toEqual([task.id]);
  });
});

describe("equipe sem tarefas (cenários 1.3 e 1.7; TAR 38.03)", () => {
  it('mostra "sem dado", e não 0%, com todos em zero', async () => {
    await render(SECTOR_MANAGER, [PANEL]);

    expect(indicators()).toEqual([
      "Abertas: 0",
      "Atrasadas: 0",
      "Concluídas nos últimos 30 dias: 0",
      "Concluídas no prazo · sem dado: sem dado",
    ]);
    expect(texts()).toEqual(expect.arrayContaining(["—", IDLE_MESSAGE]));
    expect(texts()).not.toContain("0%");
    expect(texts()).not.toContain(FOOTNOTE);
    expect(rows().length).toBeGreaterThan(0);
    for (const row of rows()) {
      expect(row.props.member).toMatchObject({ openCount: 0, overdueCount: 0 });
    }
  });

  it('com concluída só sem prazo, também é "sem dado", e o aviso sai', async () => {
    const task = await createTask({ title: "Sem prazo", assigneeId: CARLOS.id }, MANAGER);
    await complete(task, CARLOS);
    await render(MANAGER, [PANEL]);

    expect(indicators()).toContain("Concluídas no prazo · sem dado: sem dado");
    expect(texts()).not.toContain(IDLE_MESSAGE);
  });
});

describe("uma equipe só (TAR 38.01)", () => {
  it("diz o setor e a propriedade, a hora dos dados e a nota", async () => {
    const panel = await tasksMock.getTeamPanel({}, contextOf(SECTOR_MANAGER));
    jest.spyOn(tasksService, "getTeamPanel").mockResolvedValue({
      ...panel,
      indicators: { ...panel.indicators, open: 3 },
    });

    await render(SECTOR_MANAGER, [PANEL]);

    const [{ propertyName, sectorName }] = panel.units;
    const people = panel.members.length === 1 ? "1 pessoa" : `${panel.members.length} pessoas`;
    expect(texts()).toContain(
      `Equipe de ${sectorName.toLowerCase()} · ${propertyName} · ${people}`,
    );
    expect(texts().some((text) => /^Atualizado às \d{2}:\d{2}$/.test(text))).toBe(true);
    expect(texts()).toContain(FOOTNOTE);
    expect(screen().findAllByType(TeamFilter)).toHaveLength(0);
  });
});

describe("quem não é gestor (cenário 1.6; TAR 38.06)", () => {
  it("mostra o aviso, sem nenhum dado, e leva a Minhas tarefas", async () => {
    await render(CARLOS, [PANEL]);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Painel da equipe",
        "Você não tem acesso a este painel",
        "O Painel da equipe é só para quem é gestor de uma equipe. Suas tarefas continuam em Minhas tarefas.",
      ]),
    );
    expect(rows()).toHaveLength(0);

    await press(button("Ir para Minhas tarefas"));
    expect(path()).toBe("/tasks");
  });

  it("o gestor que deixou de ser perde os dados que estavam na tela", async () => {
    await render(MANAGER, [PANEL]);
    expect(rows().length).toBeGreaterThan(0);
    jest
      .spyOn(tasksService, "getTeamPanel")
      .mockRejectedValue(apiError(403, "TASK_TEAM_NOT_MANAGER", {}));

    await leaveAndReturn();

    expect(rows()).toHaveLength(0);
    expect(texts()).toContain("Você não tem acesso a este painel");
  });

  it("sem tasks.tasks.read, não consulta o painel", async () => {
    const getTeamPanel = jest.spyOn(tasksService, "getTeamPanel");
    await render(MANAGER, [PANEL], { granted: [] });

    expect(getTeamPanel).not.toHaveBeenCalled();
    expect(texts()).toContain("Você não pode ver tarefas");
    expect(button("Ir para Minhas tarefas")).toBeUndefined();
  });
});

describe("entrada no menu (cenário 1.6; TAR 38.07; T037)", () => {
  let menuUser = null;

  function WithMenu({ children }) {
    return React.createElement(
      React.Fragment,
      null,
      React.createElement(AppHeader, { user: menuUser }),
      children,
    );
  }

  async function renderWithMenu(user, stack = ["/tasks"], options = {}) {
    menuUser = user;
    await render(user, stack, { ...options, wrapper: WithMenu });
  }

  async function flush() {
    for (let index = 0; index < 8; index += 1) {
      await act(async () => {
        await Promise.resolve();
      });
    }
  }

  async function openMenu() {
    const open = root().find(
      (node) => node.props.label === "Abrir menu" && typeof node.props.onPress === "function",
    );
    await act(async () => open.props.onPress());
    await flush();
  }

  /** As entradas da seção Tarefas, na ordem do menu. */
  const taskEntries = () =>
    root().findAll(
      (node) =>
        typeof node.type !== "string" &&
        typeof node.props.onPress === "function" &&
        node.props.accessibilityRole === "button" &&
        /^(Minhas tarefas|Painel da equipe)/.test(node.props.accessibilityLabel ?? ""),
      { deep: false },
    );
  const entry = (label) => taskEntries().find((node) => node.props.accessibilityLabel === label);

  it("o gestor vê o Painel da equipe abaixo de Minhas tarefas, e o toque abre o painel", async () => {
    await renderWithMenu(MANAGER);
    await openMenu();

    expect(taskEntries().map((node) => node.props.accessibilityLabel)).toEqual([
      "Minhas tarefas",
      "Painel da equipe",
    ]);

    await act(async () => entry("Painel da equipe").props.onPress());
    expect(path()).toBe(PANEL);
  });

  it("no painel, a entrada acesa é a do painel, e não a de Minhas tarefas", async () => {
    await renderWithMenu(MANAGER, [PANEL]);
    await openMenu();

    expect(entry("Painel da equipe").props.accessibilityState.selected).toBe(true);
    expect(entry("Minhas tarefas").props.accessibilityState.selected).toBe(false);
  });

  it("quem não é gestor vê só Minhas tarefas", async () => {
    const getTeamAccess = jest.spyOn(tasksService, "getTeamAccess");
    await renderWithMenu(CARLOS);
    await openMenu();

    expect(getTeamAccess).toHaveBeenCalledTimes(1);
    expect(taskEntries().map((node) => node.props.accessibilityLabel)).toEqual(["Minhas tarefas"]);
  });

  it("sem tasks.tasks.read, não pergunta e não mostra a seção", async () => {
    const getTeamAccess = jest.spyOn(tasksService, "getTeamAccess");
    await renderWithMenu(MANAGER, ["/tasks"], { granted: ["files.files.read"] });
    await openMenu();

    expect(getTeamAccess).not.toHaveBeenCalled();
    expect(taskEntries()).toHaveLength(0);
  });

  it("o menu pergunta a cada abertura: quem deixou de ser gestor perde a entrada", async () => {
    await renderWithMenu(MANAGER);
    await openMenu();
    expect(entry("Painel da equipe")).toBeDefined();

    jest.spyOn(tasksService, "getTeamAccess").mockResolvedValue({ isManager: false });
    await renderWithMenu(MANAGER);
    await openMenu();

    expect(entry("Painel da equipe")).toBeUndefined();
  });

  it("a falha mantém a última resposta; sem nenhuma, a entrada não aparece", async () => {
    const getTeamAccess = jest
      .spyOn(tasksService, "getTeamAccess")
      .mockRejectedValue(apiError(503, "SERVICE_UNAVAILABLE", {}));
    await renderWithMenu(MANAGER);
    await openMenu();
    expect(entry("Painel da equipe")).toBeUndefined();

    getTeamAccess.mockResolvedValue({ isManager: true });
    await renderWithMenu(MANAGER);
    await openMenu();
    expect(entry("Painel da equipe")).toBeDefined();

    // Sem conexão, noutra tela: o menu novo começa com a última resposta.
    getTeamAccess.mockRejectedValue(new TypeError("Network request failed"));
    await renderWithMenu(MANAGER, [PANEL]);
    await openMenu();
    expect(getTeamAccess).toHaveBeenCalledTimes(3);
    expect(entry("Painel da equipe")).toBeDefined();
  });
});

describe("carga, erro e falta de conexão", () => {
  it("carregando, mostra o esqueleto e a legenda (TAR 38.02)", async () => {
    let answer;
    jest.spyOn(tasksService, "getTeamPanel").mockReturnValue(
      new Promise((resolve) => {
        answer = resolve;
      }),
    );
    await render(MANAGER, [PANEL]);

    expect(texts()).toEqual(
      expect.arrayContaining(["Painel da equipe", "Pessoas da equipe", "Carregando o painel…"]),
    );
    expect(screen().findAllByType(TeamIndicatorsSkeleton)).toHaveLength(1);

    const panel = await tasksMock.getTeamPanel({}, contextOf(MANAGER));
    await act(async () => answer(panel));
    expect(texts()).not.toContain("Carregando o painel…");
    expect(texts()).toContain(`Pessoas da equipe · ${panel.members.length}`);
  });

  it("o erro oferece tentar de novo (TAR 38.04)", async () => {
    tasksMock.setTasksMockScenario("error");
    await render(MANAGER, [PANEL]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível carregar o painel",
        "Confira sua internet e tente novamente.",
      ]),
    );
    expect(rows()).toHaveLength(0);

    tasksMock.resetTasksMock();
    await press(button("Tentar novamente"));
    expect(rows().length).toBeGreaterThan(0);
    expect(texts()).not.toContain("Não foi possível carregar o painel");
  });

  it("a falha ao atualizar mantém os dados na tela", async () => {
    await render(MANAGER, [PANEL]);
    const count = rows().length;
    jest
      .spyOn(tasksService, "getTeamPanel")
      .mockRejectedValue(apiError(503, "SERVICE_UNAVAILABLE"));

    await leaveAndReturn();

    expect(rows()).toHaveLength(count);
    expect(texts()).toContain("Não foi possível atualizar o painel.");
  });

  it("sem conexão, os dados ficam, com a hora deles (TAR 38.05)", async () => {
    await render(MANAGER, [PANEL]);
    const count = rows().length;
    goOffline();
    jest.spyOn(tasksService, "getTeamPanel").mockRejectedValue(apiError(0, "NETWORK_ERROR"));

    await leaveAndReturn();

    expect(rows()).toHaveLength(count);
    expect(
      texts().some((text) =>
        /^Sem internet\. Você vê os dados de hoje às \d{2}:\d{2}\. Atribuir tarefa volta quando a internet voltar\.$/.test(
          text,
        ),
      ),
    ).toBe(true);
    expect(pressable("Filtrar por propriedade").props.disabled).toBe(true);
  });

  it("a rede que cai com o painel aberto mostra a hora dos dados, e a volta tira o aviso (TAR 38.05)", async () => {
    await render(MANAGER, [PANEL]);
    const count = rows().length;
    const hasOfflineNotice = () => texts().some((text) => text.startsWith("Sem internet."));
    expect(hasOfflineNotice()).toBe(false);

    await changeNetwork(false);

    expect(rows()).toHaveLength(count);
    expect(hasOfflineNotice()).toBe(true);
    expect(pressable("Filtrar por propriedade").props.disabled).toBe(true);

    await changeNetwork(true);

    expect(hasOfflineNotice()).toBe(false);
    expect(pressable("Filtrar por propriedade").props.disabled).toBe(false);
  });

  it("a equipe sem nenhuma pessoa diz isso", async () => {
    tasksMock.setTasksMockScenario("empty");
    await render(MANAGER, [PANEL]);

    expect(rows()).toHaveLength(0);
    expect(texts()).toContain("Ninguém na equipe por enquanto");
    expect(texts()).not.toContain(IDLE_MESSAGE);
  });
});
