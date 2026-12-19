// Toque no aviso de tarefa (SPEC-037, T028; cenário 3.2, D12 e TAR 37.04 a 37.06): o
// destino `taskDetail` confere a tarefa com `getTask` e abre o detalhe; em 403 ou 404,
// a tarefa indisponível; sem conexão, o detalhe, que mostra os últimos dados ou avisa
// que precisa de internet. O push agrupado de prazo abre a central com o `groupId`.
//
// O app usa `react-test-renderer` nos testes de tela.
const {
  act,
  ANA,
  apiError,
  BRUNO,
  button,
  contextOf,
  createTask,
  detailPath,
  goOffline,
  OTHER_ID,
  render,
  setUp,
  tasksMock,
  tasksService,
  tearDown,
  texts,
} = require("@/features/tasks/test-support/task-screens");

const React = require("react");
const { Text } = require("react-native");
const { create } = require("react-test-renderer");
const { router } = require("expo-router");
const TaskUnavailableScreen = require("@/app/tasks/unavailable").default;
const { clearTaskCache } = require("@/features/tasks/task-cache");
const { isOnline } = require("@/services/network/network-service");
const { notificationFromPushData } = require("@/services/notifications/notification-response");
const { resolveNotificationTarget } = require("@/services/notifications/notification-targets");

jest.setTimeout(20000);

// Com o `taskId`, para o indisponível marcar os avisos dela como lidos.
const unavailable = (taskId) => ({ pathname: "/tasks/unavailable", params: { taskId } });
const detailRoute = (task) => ({ pathname: "/tasks/[id]", params: { id: task.id } });
const taskNotice = (taskId, itemId = taskId) => ({
  itemId,
  target: { screen: "taskDetail", params: taskId ? { taskId } : {} },
});

beforeEach(() => {
  setUp();
  clearTaskCache();
});

afterEach(tearDown);

describe("destino taskDetail", () => {
  it("abre o detalhe da tarefa que a pessoa vê (TAR 37.04)", async () => {
    const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });

    await expect(resolveNotificationTarget(taskNotice(task.id), contextOf(BRUNO))).resolves.toEqual(
      detailRoute(task),
    );
  });

  it("a tarefa passada a outra pessoa abre o indisponível (cenário 2.4; TAR 37.05)", async () => {
    const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    await tasksMock.updateTask(task.id, { assigneeId: OTHER_ID }, task.version, contextOf(ANA));

    await expect(resolveNotificationTarget(taskNotice(task.id), contextOf(BRUNO))).resolves.toEqual(
      unavailable(task.id),
    );
  });

  it.each([
    [403, "FORBIDDEN"],
    [404, "TASK_NOT_FOUND"],
  ])("HTTP %i abre o indisponível", async (status, code) => {
    jest.spyOn(tasksService, "getTask").mockRejectedValueOnce(apiError(status, code));

    await expect(resolveNotificationTarget(taskNotice("t-1"), contextOf(BRUNO))).resolves.toEqual(
      unavailable("t-1"),
    );
  });

  it("sem conexão ou com o serviço fora, abre o detalhe, que trata o estado", async () => {
    const getTask = jest.spyOn(tasksService, "getTask");
    getTask.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));
    await expect(resolveNotificationTarget(taskNotice("t-1"), contextOf(BRUNO))).resolves.toEqual(
      detailRoute({ id: "t-1" }),
    );

    getTask.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));
    await expect(resolveNotificationTarget(taskNotice("t-1"), contextOf(BRUNO))).resolves.toEqual(
      detailRoute({ id: "t-1" }),
    );
  });

  it("sem taskId usa o itemId; sem nenhum, abre o indisponível", async () => {
    const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });

    await expect(
      resolveNotificationTarget(taskNotice(null, task.id), contextOf(BRUNO)),
    ).resolves.toEqual(detailRoute(task));
    await expect(
      resolveNotificationTarget(taskNotice(null, undefined), contextOf(BRUNO)),
    ).resolves.toEqual({ pathname: "/tasks/unavailable" });
  });
});

describe("dados do push", () => {
  it("o push de tarefa traz o taskId solto nos dados", () => {
    expect(
      notificationFromPushData({
        notificationId: "n-1",
        type: "tasks.taskAssigned",
        module: "tasks",
        itemId: "t-1",
        screen: "taskDetail",
        taskId: "t-1",
      }),
    ).toEqual({
      id: "n-1",
      type: "tasks.taskAssigned",
      module: "tasks",
      itemId: "t-1",
      target: { screen: "taskDetail", params: { taskId: "t-1" } },
    });
  });

  it("o push agrupado de prazo abre a central com o groupId (TAR 37.03; D10)", async () => {
    const groupId = "cd".repeat(32);
    const notification = notificationFromPushData({
      type: "tasks.dueToday",
      module: "tasks",
      screen: "notificationCenter",
      groupId,
    });

    await expect(resolveNotificationTarget(notification, contextOf(BRUNO))).resolves.toEqual({
      pathname: "/notifications",
      params: { groupId },
    });
  });
});

describe("tarefa indisponível (TAR 37.05)", () => {
  let renderer;

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
  });

  it("mostra os textos do frame e leva a Minhas tarefas", async () => {
    await act(async () => {
      renderer = create(React.createElement(TaskUnavailableScreen));
    });
    const shown = renderer.root
      .findAllByType(Text)
      .map((node) => node.props.children)
      .filter((value) => typeof value === "string");

    expect(shown).toEqual(
      expect.arrayContaining([
        "Voltar",
        "Esta tarefa não está mais disponível",
        "Ela foi passada para outra pessoa ou você não tem mais acesso a ela.",
      ]),
    );
    const action = renderer.root.find(
      (node) => node.props.label === "Ir para Minhas tarefas" && node.props.onPress,
    );
    act(() => action.props.onPress());
    expect(router.replace).toHaveBeenCalledWith("/tasks");
  });
});

describe("detalhe aberto sem conexão (TAR 37.06)", () => {
  it("sem dados carregados antes, avisa que precisa de internet e tenta de novo", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    goOffline();
    jest.spyOn(tasksService, "getTask").mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await render(BRUNO, [detailPath(task)]);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Sem internet. A tarefa abre quando a internet voltar.",
        "Você precisa de internet para abrir esta tarefa",
        "Quando a tarefa já foi carregada antes, ela abre com os últimos dados.",
      ]),
    );
    expect(texts()).not.toContain("Levar berço");

    isOnline.mockImplementation(async () => true);
    await act(async () => button("Tentar novamente").props.onPress());
    expect(texts()).toContain("Levar berço");
  });

  it("com a tarefa já lida pela pessoa, abre com os últimos dados", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, [detailPath(task)]);
    expect(texts()).toContain("Levar berço");

    goOffline();
    jest.spyOn(tasksService, "getTask").mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));
    await render(BRUNO, [detailPath(task)]);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Levar berço",
        "Sem internet. Concluir, mudar o status e devolver voltam quando a internet voltar.",
      ]),
    );
    expect(texts()).not.toContain("Você precisa de internet para abrir esta tarefa");
  });

  it("os últimos dados de uma pessoa não aparecem para outra no mesmo aparelho", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, [detailPath(task)]);

    goOffline();
    jest.spyOn(tasksService, "getTask").mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));
    await render({ id: OTHER_ID, roles: ["employee"] }, [detailPath(task)]);

    expect(texts()).toContain("Você precisa de internet para abrir esta tarefa");
    expect(texts()).not.toContain("Levar berço");
  });
});
