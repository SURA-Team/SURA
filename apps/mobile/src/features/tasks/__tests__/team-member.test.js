// Tarefas de uma pessoa da equipe e o detalhe aberto pelo painel (SPEC-038, T024): os
// grupos, sem círculo e sem lembretes (cenário 2.1; TAR 38.11 e 38.12), o detalhe só para
// ver (2.2 e 2.3; TAR 38.13), as ações de quem criou (2.4; TAR 38.14) e a pessoa que
// deixou a equipe (2.5).
const {
  act,
  apiError,
  badgeLabels,
  button,
  buttons,
  contextOf,
  createTask,
  goOffline,
  items,
  path,
  press,
  pressable,
  render,
  screen,
  setUp,
  tasksMock,
  tasksService,
  tearDown,
  texts,
  titles,
} = require("@/features/tasks/test-support/task-screens");
const {
  CARLOS,
  day,
  FERNANDA,
  linkOf,
  MANAGER,
} = require("@/features/tasks/test-support/team-fixtures");
const { router } = require("expo-router");
const TeamMemberCard = require("@/features/tasks/components/TeamMemberCard").default;
const TeamMemberRow = require("@/features/tasks/components/TeamMemberRow").default;
const { currentTaskNotice } = require("@/features/tasks/task-notice");
const taskNoticesService = require("@/services/chat/task-notices-service");

const PANEL = "/tasks/team";
const CARLOS_PATH = `${PANEL}/${CARLOS.id}`;
const SOURCE = { type: "chatMessage", conversationId: "conversa-da-ana", messageId: "mensagem-1" };
const ONLY_TO_SEE =
  "Só para ver. Você acompanha esta tarefa como gestor. Só quem criou ou é responsável pode mudar.";
const ABSENT = "Você não participa desta conversa.";

const circles = () => screen().findAllByProps({ testID: "task-circle" });
const panelMemberIds = () =>
  screen()
    .findAllByType(TeamMemberRow)
    .map((node) => node.props.member.id);

beforeEach(setUp);
afterEach(tearDown);

describe("tarefas da pessoa (cenário 2.1)", () => {
  it("agrupa por prazo, com quem criou, e só para ver (TAR 38.11)", async () => {
    await createTask(
      { title: "Trocar as cortinas", assigneeId: CARLOS.id, dueDate: day(-1) },
      FERNANDA,
    );
    await createTask({ title: "Levar as malas", assigneeId: CARLOS.id, dueDate: day(0) }, MANAGER);
    await createTask({ title: "Limpar o 308", assigneeId: CARLOS.id }, FERNANDA);
    await createTask({ title: "Lembrete do Carlos" }, CARLOS);
    await createTask({ title: "De outra pessoa", assigneeId: FERNANDA.id }, MANAGER);

    await render(MANAGER, [PANEL, CARLOS_PATH]);

    expect(titles()).toEqual(["Trocar as cortinas", "Levar as malas", "Limpar o 308"]);
    const { jobTitle, property } = linkOf(CARLOS);
    expect(texts()).toEqual(
      expect.arrayContaining([
        CARLOS.name,
        `${jobTitle.name} · ${property.name}`,
        "3 abertas",
        "1 atrasada",
        "ATRASADAS · 1",
        "HOJE · 1",
        "SEM PRAZO · 1",
        `De ${FERNANDA.name}`,
        "Criada por você",
      ]),
    );
    expect(circles()).toHaveLength(0);
    expect(pressable("Concluir")).toBeUndefined();
  });

  it("sem tarefas abertas, diz isso e oferece as concluídas (TAR 38.12)", async () => {
    const task = await createTask({ title: "Levar as malas", assigneeId: CARLOS.id }, MANAGER);
    await tasksService.changeTaskStatus(task.id, "done", task.version, contextOf(CARLOS));
    await render(MANAGER, [PANEL, CARLOS_PATH]);

    expect(titles()).toEqual([]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhuma tarefa aberta",
        `${CARLOS.name} não tem tarefas atribuídas agora.`,
        "Concluídas · 1",
      ]),
    );

    await press(pressable("Concluídas · 1"));
    expect(titles()).toEqual(["Levar as malas"]);
    expect(circles()).toHaveLength(0);
  });

  it("sem conexão, o que carregou fica, com a hora dos dados", async () => {
    await createTask({ title: "Levar as malas", assigneeId: CARLOS.id }, MANAGER);
    await render(MANAGER, [PANEL, CARLOS_PATH]);
    goOffline();
    jest.spyOn(tasksService, "getTeamPanel").mockRejectedValue(apiError(0, "NETWORK_ERROR"));
    jest.spyOn(tasksService, "listTeamMemberTasks").mockRejectedValue(apiError(0, "NETWORK_ERROR"));

    await act(async () => router.push("/tasks"));
    await act(async () => router.back());

    expect(titles()).toEqual(["Levar as malas"]);
    expect(texts().some((text) => text.startsWith("Sem internet. Você vê os dados de hoje"))).toBe(
      true,
    );
  });

  it("o erro oferece tentar de novo", async () => {
    await createTask({ title: "Levar as malas", assigneeId: CARLOS.id }, MANAGER);
    const list = jest
      .spyOn(tasksService, "listTeamMemberTasks")
      .mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));
    await render(MANAGER, [PANEL, CARLOS_PATH]);
    expect(texts()).toContain("Não foi possível carregar as tarefas");
    expect(screen().findAllByType(TeamMemberCard)).toHaveLength(0);

    await press(button("Tentar novamente"));

    expect(list).toHaveBeenCalledTimes(2);
    expect(titles()).toEqual(["Levar as malas"]);
    expect(screen().findAllByType(TeamMemberCard)).toHaveLength(1);
  });
});

describe("pessoa que deixou a equipe (cenário 2.5)", () => {
  it("avisa e volta para o painel, que não a mostra mais", async () => {
    await render(MANAGER, [PANEL]);
    expect(panelMemberIds()).toContain(CARLOS.id);
    // Sai da equipe com o painel ainda aberto.
    jest.spyOn(tasksService, "getTeamPanel").mockImplementation(async (params, context) => {
      const panel = await tasksMock.getTeamPanel(params, context);

      return { ...panel, members: panel.members.filter((member) => member.id !== CARLOS.id) };
    });
    jest
      .spyOn(tasksService, "listTeamMemberTasks")
      .mockRejectedValue(apiError(404, "TASK_NOT_FOUND"));
    router.back.mockClear();

    await act(async () => router.push(CARLOS_PATH));

    expect(path()).toBe(PANEL);
    expect(router.back).toHaveBeenCalledTimes(1);
    expect(currentTaskNotice()).toBe("Essa pessoa não está mais na sua equipe.");
    expect(panelMemberIds()).not.toContain(CARLOS.id);
  });

  it("procura na unidade do filtro quem está além das 200 do painel sem filtro", async () => {
    const { property, sector } = linkOf(CARLOS);
    // Sem filtro, o painel parou em 200 pessoas e Carlos ficou de fora (plan.md, D9).
    const getPanel = jest
      .spyOn(tasksService, "getTeamPanel")
      .mockImplementation(async (params, context) => {
        const panel = await tasksMock.getTeamPanel(params, context);
        if (params.propertyId) return panel;

        return { ...panel, members: panel.members.filter((member) => member.id !== CARLOS.id) };
      });
    router.back.mockClear();

    await render(MANAGER, [
      PANEL,
      `${CARLOS_PATH}?propertyId=${property.id}&sectorId=${sector.id}`,
    ]);

    expect(router.back).not.toHaveBeenCalled();
    expect(currentTaskNotice()).toBeNull();
    expect(screen().findAllByType(TeamMemberCard)).toHaveLength(1);
    expect(getPanel).toHaveBeenCalledWith(
      { propertyId: property.id, sectorId: sector.id },
      expect.anything(),
    );
  });

  it("quem não é gestor não vê as tarefas de ninguém", async () => {
    await render(FERNANDA, ["/tasks", CARLOS_PATH]);

    expect(texts()).toContain("Você não tem acesso a este painel");
    expect(items()).toHaveLength(0);
  });
});

describe("detalhe da tarefa que o gestor não criou (cenários 2.2 e 2.3; TAR 38.13)", () => {
  it("mostra os dados, sem nenhuma ação", async () => {
    const task = await createTask(
      {
        title: "Trocar as cortinas",
        description: "Cortina rasgada no 305.",
        assigneeId: CARLOS.id,
        dueDate: day(-1),
        source: SOURCE,
      },
      FERNANDA,
    );
    await render(MANAGER, [PANEL, CARLOS_PATH]);

    await press(pressable("Trocar as cortinas"));

    expect(path()).toBe(`/tasks/${task.id}?from=team`);
    expect(badgeLabels()).toEqual(["A fazer", "Atrasada"]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        `Equipe · ${CARLOS.name}`,
        "Trocar as cortinas",
        "Cortina rasgada no 305.",
        ONLY_TO_SEE,
        CARLOS.name,
        FERNANDA.name,
        "Mensagem do Chat",
        ABSENT,
      ]),
    );
    // Nem concluir, editar, devolver, excluir ou mudar o status.
    expect(buttons()).toHaveLength(0);
    expect(screen().findAllByProps({ accessibilityRole: "tab" })).toHaveLength(0);
  });

  it("a concluída também é só para ver", async () => {
    const task = await createTask({ title: "Levar as malas", assigneeId: CARLOS.id }, FERNANDA);
    await tasksService.changeTaskStatus(task.id, "done", task.version, contextOf(CARLOS));
    // Sem `from`, como num link direto: quem vê continua sendo só o gestor.
    await render(MANAGER, [`/tasks/${task.id}`]);

    expect(badgeLabels()).toEqual(["Concluída"]);
    expect(texts()).toEqual(expect.arrayContaining([`Equipe · ${CARLOS.name}`, ONLY_TO_SEE]));
    expect(button("Reabrir")).toBeUndefined();
  });

  it("não diz que o gestor está fora da conversa se ele participa dela", async () => {
    const task = await createTask(
      { title: "Levar as malas", assigneeId: CARLOS.id, source: SOURCE },
      FERNANDA,
    );
    const getMessageReference = jest
      .spyOn(taskNoticesService, "getMessageReference")
      .mockResolvedValue({
        conversationId: SOURCE.conversationId,
        messageId: SOURCE.messageId,
        seq: 4,
        state: "available",
      });
    await render(MANAGER, [`/tasks/${task.id}?from=team`]);

    expect(getMessageReference).toHaveBeenCalledWith(
      SOURCE.conversationId,
      SOURCE.messageId,
      contextOf(MANAGER),
    );
    expect(texts()).toContain("Mensagem do Chat");
    expect(texts()).not.toContain(ABSENT);
  });

  it("o responsável continua com as ações dele", async () => {
    const task = await createTask(
      { title: "Levar as malas", assigneeId: CARLOS.id, source: SOURCE },
      FERNANDA,
    );
    await render(CARLOS, [`/tasks/${task.id}`]);

    expect(texts()).toContain("Recebida");
    expect(texts()).not.toContain(ONLY_TO_SEE);
    expect(button("Concluir tarefa")).toBeDefined();
  });
});

describe("detalhe da tarefa que o gestor criou (cenário 2.4; TAR 38.14)", () => {
  it("tem as ações de quem criou, e a volta atualiza a pessoa", async () => {
    await createTask(
      { title: "Repor os itens de banho", assigneeId: CARLOS.id, dueDate: day(-1) },
      MANAGER,
    );
    await render(MANAGER, [PANEL, CARLOS_PATH]);
    await press(pressable("Repor os itens de banho"));

    expect(badgeLabels()).toEqual(["A fazer", "Atrasada"]);
    expect(texts()).toEqual(
      expect.arrayContaining(["Equipe · criada por você", "Você", "Você criou"]),
    );
    expect(texts()).not.toContain(ONLY_TO_SEE);
    expect(buttons().map((node) => node.props.label)).toEqual(["Concluir tarefa", "Editar"]);

    await press(button("Concluir tarefa"));
    await act(async () => router.back());

    expect(path()).toBe(CARLOS_PATH);
    expect(titles()).toEqual([]);
    expect(texts()).toEqual(expect.arrayContaining(["0 abertas", "Concluídas · 1"]));
  });
});
