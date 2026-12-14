// Concluir pelo círculo e mudar o status (SPEC-036, T041), sobre o mock: os
// cenários 2.1 a 2.4, o toque duplo, o "Desfazer", a falta de conexão e a recusa
// (404, 409 e 412). O cenário 2.5 é do servidor (T034).
//
// O app usa `react-test-renderer` nos testes de tela.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockPermissions = { granted: [] };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");

  return {
    router: { back: jest.fn(), push: jest.fn(), replace: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/hooks/useUserPermissions", () => ({
  usePermissionsState: () => ({
    can: (permission) => mockPermissions.granted.includes(permission),
    isLoading: false,
    hasError: false,
    reload: () => {},
  }),
}));
// O controle usa Reanimated e gestos, que não rodam no Jest: aqui, só as opções.
jest.mock("@/components/ui/SegmentedControl", () => {
  const { createElement } = require("react");
  const { Pressable, Text } = require("react-native");

  return {
    __esModule: true,
    SEGMENTED_CONTROL_APPEARANCES: { SOFT: "soft" },
    default: ({ options, value, onChange, disabled = false }) =>
      options.map((option) =>
        createElement(
          Pressable,
          {
            accessibilityLabel: option.label,
            accessibilityRole: "tab",
            accessibilityState: { disabled, selected: option.value === value },
            disabled,
            key: option.value,
            onPress: () => onChange(option.value),
          },
          createElement(Text, null, option.label),
        ),
      ),
  };
});
jest.mock("@/services/network/network-service", () => ({
  isOnline: jest.fn(async () => true),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text, View } = require("react-native");
const Button = require("@/components/ui/Button").default;
const { OfflineBanner } = require("@/features/chat/components/ChatParts");
const TaskListItem = require("@/features/tasks/components/TaskListItem").default;
const TaskNoticeHost = require("@/features/tasks/components/TaskNoticeHost").default;
const {
  default: TaskStatusControl,
  TaskStatusAction,
} = require("@/features/tasks/components/TaskStatusControl");
const { clearTaskNotice, currentTaskNotice } = require("@/features/tasks/task-notice");
const useTaskStatusChange = require("@/features/tasks/useTaskStatusChange").default;
const { ApiRequestError } = require("@/services/http/errors");
const { isOnline } = require("@/services/network/network-service");
const { PERMISSIONS } = require("@/services/permissions/permissions-service");
const tasksService = require("@/services/tasks/tasks-service");
const tasksMock = require("@/services/tasks/tasks-service.mock");
const MyTasksScreen = require("../../../app/tasks/index").default;

const { TASK_STATUS } = tasksService;

// Das fixtures do Chat: user-2 e user-3 são ativos da mesma propriedade.
const ANA = Object.freeze({ id: "user-2", roles: ["employee"] });
const BRUNO = Object.freeze({ id: "user-3", roles: ["employee"] });
const contextOf = (user) => ({ userId: user.id, roles: user.roles });

const CHANGED_MESSAGE =
  "Sua mudança não foi salva: a tarefa mudou. A tela já mostra como ela está agora.";
const UNAVAILABLE_MESSAGE = "Esta tarefa não está mais disponível.";

let renderer;
let changeTaskStatus;
let sequence;

function createTask(input, author = ANA) {
  sequence += 1;

  return tasksService.createTask(input, `chave-${sequence}`, contextOf(author));
}

/** Muda o status fora da tela, sem contar em `changeTaskStatus`. */
function changeElsewhere(task, status, user) {
  return tasksMock.changeTaskStatus(task.id, status, task.version, contextOf(user));
}

const apiError = (status, code) => new ApiRequestError("Falha.", { status, code });

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .map((node) => node.props.children)
    .filter((value) => typeof value === "string");
const itemOf = (title) =>
  renderer.root.findAllByType(TaskListItem).find((node) => node.props.item.title === title);
const titles = () =>
  renderer.root.findAllByType(TaskListItem).map((node) => node.props.item.title);
const pressable = (label) =>
  renderer.root.findAll(
    (node) => Boolean(node.props.onPress) && node.props.accessibilityLabel?.startsWith(label),
  )[0];
const circleOf = (title) => pressable(`Concluir ${title}`);
const button = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
}

/** O tempo do aviso na tela acaba. */
async function hideNotice() {
  await act(async () => clearTaskNotice());
}

beforeEach(() => {
  tasksMock.resetTasksMock();
  sequence = 0;
  changeTaskStatus = jest.spyOn(tasksService, "changeTaskStatus");
  mockPermissions.granted = [
    PERMISSIONS.TASKS_READ,
    PERMISSIONS.TASKS_CREATE,
    PERMISSIONS.TASKS_UPDATE,
  ];
  isOnline.mockImplementation(async () => true);
  router.push.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  act(() => clearTaskNotice());
  jest.restoreAllMocks();
});

describe("círculo da lista", () => {
  async function render(user) {
    mockSession.user = user;
    await act(async () => {
      renderer = create(
        React.createElement(
          View,
          null,
          React.createElement(MyTasksScreen),
          React.createElement(TaskNoticeHost),
        ),
      );
    });
  }

  it("(cenário 2.1) o responsável conclui com um toque, e o item vai para Concluídas", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await createTask({ title: "Outra", assigneeId: BRUNO.id });
    await render(BRUNO);

    await press(circleOf("Levar berço"));

    expect(changeTaskStatus).toHaveBeenCalledTimes(1);
    expect(changeTaskStatus).toHaveBeenCalledWith(
      task.id,
      TASK_STATUS.DONE,
      task.version,
      contextOf(BRUNO),
    );
    // SC-002: sem abrir o detalhe.
    expect(router.push).not.toHaveBeenCalled();
    // Enquanto o aviso está na tela, o item fica riscado no lugar (TAR 36.10).
    expect(texts()).toEqual(expect.arrayContaining(["Tarefa concluída.", "Desfazer"]));
    expect(titles()).toEqual(["Levar berço", "Outra"]);
    expect(texts()).toContain("Concluída agora");
    expect(texts()).toContain("SEM PRAZO · 2");
    expect(circleOf("Levar berço")).toBeUndefined();

    await hideNotice();
    expect(titles()).toEqual(["Outra"]);
    expect(texts()).toContain("Concluídas · 1");
    await expect(tasksService.getTask(task.id, contextOf(ANA))).resolves.toMatchObject({
      status: "done",
      completedAt: expect.any(String),
    });
  });

  it("(cenário 2.2) quem criou conclui pelo círculo em Enviadas", async () => {
    await createTask({ title: "Pedido ao Bruno", assigneeId: BRUNO.id });
    await render(ANA);
    await press(pressable("Enviadas"));

    await press(circleOf("Pedido ao Bruno"));
    expect(currentTaskNotice()).toBe("Tarefa concluída.");

    await hideNotice();
    expect(titles()).toEqual([]);
    expect(texts()).toContain("Concluídas · 1");
  });

  it("toque duplo conclui uma vez, e o círculo fica indisponível até a resposta", async () => {
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    let finish;
    changeTaskStatus.mockImplementation(() => new Promise((resolve) => (finish = resolve)));

    const { onPress } = circleOf("Levar berço").props;
    await act(async () => {
      onPress();
      onPress();
    });
    expect(changeTaskStatus).toHaveBeenCalledTimes(1);
    expect(circleOf("Levar berço").props.disabled).toBe(true);

    await act(async () =>
      finish({ ...itemOf("Levar berço").props.item, status: "done", version: 2 }),
    );
    expect(texts()).toContain("Concluída agora");
  });

  it("Desfazer devolve o item a A fazer, com a versão da conclusão", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await changeElsewhere(task, TASK_STATUS.IN_PROGRESS, BRUNO);
    await render(BRUNO);
    await press(circleOf("Levar berço"));

    await press(pressable("Desfazer"));

    expect(changeTaskStatus.mock.calls.map(([, status, version]) => [status, version])).toEqual([
      [TASK_STATUS.DONE, 2],
      [TASK_STATUS.TODO, 3],
    ]);
    expect(currentTaskNotice()).toBeNull();
    expect(itemOf("Levar berço").props.item).toMatchObject({ status: "todo", version: 4 });
    expect(texts()).not.toContain("Concluídas · 1");

    // E pode ser concluída de novo, sem versão antiga.
    await press(circleOf("Levar berço"));
    expect(texts()).toContain("Concluída agora");
  });

  it("em conclusões seguidas, as anteriores esperam o último aviso, em qualquer aba", async () => {
    await createTask({ title: "Primeira", assigneeId: BRUNO.id });
    await createTask({ title: "Segunda", assigneeId: BRUNO.id });
    await createTask({ title: "Lembrete" }, BRUNO);
    await render(BRUNO);

    await press(circleOf("Primeira"));
    await press(circleOf("Segunda"));
    expect(titles()).toEqual(["Primeira", "Segunda"]);
    await press(pressable("Lembretes"));
    await press(circleOf("Lembrete"));

    await hideNotice();
    expect(titles()).toEqual([]);
    await press(pressable("Recebidas"));
    expect(titles()).toEqual([]);
    expect(texts()).toContain("Concluídas · 2");
  });

  it("com Concluídas aberto, a recém-concluída não aparece duas vezes", async () => {
    await createTask({ title: "Primeira", assigneeId: BRUNO.id });
    const old = await createTask({ title: "Antiga", assigneeId: BRUNO.id });
    await changeElsewhere(old, TASK_STATUS.DONE, BRUNO);
    await render(BRUNO);
    await press(circleOf("Primeira"));
    await press(pressable("Concluídas"));

    expect(titles()).toEqual(["Primeira", "Antiga"]);
    await hideNotice();
    expect(titles().sort()).toEqual(["Antiga", "Primeira"]);
    // Na concluída, o círculo não faz nada: reabrir é pelo detalhe.
    expect(circleOf("Antiga")).toBeUndefined();
  });

  it("offline, o círculo fica indisponível, com a faixa de sem conexão", async () => {
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    isOnline.mockImplementation(async () => false);
    changeTaskStatus.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await press(circleOf("Levar berço"));

    expect(circleOf("Levar berço").props.disabled).toBe(true);
    expect(renderer.root.findAllByType(OfflineBanner)).toHaveLength(1);
    expect(currentTaskNotice()).toBeNull();
    expect(itemOf("Levar berço").props.item.status).toBe("todo");
  });

  it("sem tasks.tasks.update, o círculo só mostra a situação", async () => {
    mockPermissions.granted = [PERMISSIONS.TASKS_READ];
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);

    expect(titles()).toEqual(["Levar berço"]);
    expect(circleOf("Levar berço")).toBeUndefined();
  });

  it("412: avisa, recarrega a aba, e o círculo volta a funcionar", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    await changeElsewhere(task, TASK_STATUS.IN_PROGRESS, BRUNO);

    await press(circleOf("Levar berço"));

    expect(currentTaskNotice()).toBe(CHANGED_MESSAGE);
    expect(itemOf("Levar berço").props.item).toMatchObject({ status: "inProgress", version: 2 });

    await press(circleOf("Levar berço"));
    expect(currentTaskNotice()).toBe("Tarefa concluída.");
  });

  it("409: avisa e recarrega a aba (D25)", async () => {
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    const listMyTasks = jest.spyOn(tasksService, "listMyTasks");
    changeTaskStatus.mockRejectedValueOnce(apiError(409, "TASK_ACTION_NOT_ALLOWED"));

    await press(circleOf("Levar berço"));

    expect(currentTaskNotice()).toBe(CHANGED_MESSAGE);
    expect(listMyTasks).toHaveBeenCalledTimes(1);
  });

  it("404: avisa, e a tarefa que saiu da vista some da aba", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    await tasksService.updateTask(task.id, { assigneeId: ANA.id }, task.version, contextOf(ANA));

    await press(circleOf("Levar berço"));

    expect(currentTaskNotice()).toBe(UNAVAILABLE_MESSAGE);
    expect(titles()).toEqual([]);
  });

  it("erro do servidor avisa e mantém o item aberto", async () => {
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    changeTaskStatus.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));

    await press(circleOf("Levar berço"));

    expect(currentTaskNotice()).toBe("Não foi possível concluir a tarefa. Tente novamente.");
    expect(circleOf("Levar berço").props.disabled).toBe(false);
  });

  it("Desfazer sem conexão avisa que a tarefa continua concluída, além da faixa", async () => {
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    await press(circleOf("Levar berço"));
    isOnline.mockImplementation(async () => false);
    changeTaskStatus.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await press(pressable("Desfazer"));

    expect(currentTaskNotice()).toBe(
      "Não foi possível desfazer. Para reabrir, abra a tarefa em Concluídas.",
    );
    expect(renderer.root.findAllByType(OfflineBanner)).toHaveLength(1);
  });

  it("a falha ao desfazer avisa, e o item vai para Concluídas", async () => {
    await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    await press(circleOf("Levar berço"));
    changeTaskStatus.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));

    await press(pressable("Desfazer"));

    expect(currentTaskNotice()).toContain("Não foi possível desfazer.");
    expect(titles()).toEqual([]);
    expect(texts()).toContain("Concluídas · 1");
  });
});

describe("TaskStatusControl", () => {
  const handlers = {
    onChanged: jest.fn(),
    onRefused: jest.fn(),
    onUnavailable: jest.fn(),
    onFailure: jest.fn(),
  };

  beforeEach(() => Object.values(handlers).forEach((handler) => handler.mockClear()));

  /** Como no detalhe (T049): o seletor e o botão com a mesma mudança. */
  function Detail({ initialTask, user, isOffline }) {
    const [task, setTask] = React.useState(initialTask);
    const change = useTaskStatusChange({
      task,
      context: contextOf(user),
      onChanged: (next) => {
        handlers.onChanged(next);
        setTask(next);
      },
      onRefused: (next) => {
        handlers.onRefused(next);
        setTask(next);
      },
      onUnavailable: handlers.onUnavailable,
      onFailure: handlers.onFailure,
    });
    const props = { task, userId: user.id, change, isOffline };

    return React.createElement(
      React.Fragment,
      null,
      React.createElement(TaskStatusControl, props),
      React.createElement(TaskStatusAction, props),
    );
  }

  async function render(task, user, { isOffline = false } = {}) {
    const initialTask = await tasksService.getTask(task.id, contextOf(user));
    await act(async () => {
      renderer = create(React.createElement(Detail, { initialTask, user, isOffline }));
    });
  }

  const isSelected = (label) => pressable(label).props.accessibilityState.selected;

  it("(cenário 2.3) o responsável muda para Em andamento, e quem criou vê a mudança", async () => {
    const task = await createTask({ title: "Arrumar o 312", assigneeId: BRUNO.id });
    await render(task, BRUNO);
    expect(isSelected("A fazer")).toBe(true);

    await press(pressable("Em andamento"));

    expect(isSelected("Em andamento")).toBe(true);
    // As pessoas que a tela tinha continuam nela (D18).
    expect(handlers.onChanged).toHaveBeenCalledWith(
      expect.objectContaining({
        status: "inProgress",
        version: 2,
        assignee: expect.objectContaining({ id: BRUNO.id }),
        createdBy: expect.objectContaining({ id: ANA.id }),
      }),
    );
    await expect(tasksService.getTask(task.id, contextOf(ANA))).resolves.toMatchObject({
      status: "inProgress",
    });
  });

  it("(cenário 2.3) quem criou não vê o seletor, só Concluir", async () => {
    const task = await createTask({ title: "Arrumar o 312", assigneeId: BRUNO.id });
    await render(task, ANA);

    expect(pressable("Em andamento")).toBeUndefined();
    expect(texts()).not.toContain("STATUS");
    expect(button("Concluir tarefa")).toBeDefined();
  });

  it.each([
    ["o responsável", BRUNO],
    ["quem criou", ANA],
  ])("(cenário 2.4) %s conclui e reabre, e a tarefa volta para A fazer", async (_, user) => {
    const task = await createTask({ title: "Arrumar o 312", assigneeId: BRUNO.id });
    await render(task, user);

    await press(button("Concluir tarefa"));
    expect(button("Concluir tarefa")).toBeUndefined();
    expect(pressable("Em andamento")).toBeUndefined();

    await press(button("Reabrir"));
    const reopened = handlers.onChanged.mock.calls.at(-1)[0];
    expect(reopened).toMatchObject({ status: "todo", version: 3 });
    expect(reopened.completedAt).toBeUndefined();
    expect(button("Concluir tarefa")).toBeDefined();
  });

  it("no lembrete, o botão diz Concluir lembrete (TAR 36.14)", async () => {
    await render(await createTask({ title: "Conferir o estoque" }), ANA);

    expect(button("Concluir lembrete")).toBeDefined();
    expect(pressable("Em andamento")).toBeDefined();
  });

  it("uma mudança por vez: o toque duplo e o outro botão esperam a resposta", async () => {
    await render(await createTask({ title: "Conferir o estoque" }), ANA);
    let finish;
    changeTaskStatus.mockImplementation(() => new Promise((resolve) => (finish = resolve)));

    const { onPress } = pressable("Em andamento").props;
    await act(async () => {
      onPress();
      onPress();
    });
    expect(changeTaskStatus).toHaveBeenCalledTimes(1);
    expect(isSelected("Em andamento")).toBe(true);
    expect(pressable("A fazer").props.disabled).toBe(true);
    expect(button("Concluir lembrete").props.disabled).toBe(true);

    await act(async () => finish({ id: "x", status: "inProgress", createdById: ANA.id }));
  });

  it("offline, o seletor e o botão ficam indisponíveis (TAR 36.16)", async () => {
    await render(await createTask({ title: "Conferir o estoque" }), ANA, { isOffline: true });

    expect(pressable("Em andamento").props.disabled).toBe(true);
    expect(button("Concluir lembrete").props.disabled).toBe(true);
  });

  it("412: entrega a tarefa atualizada, sem a mudança", async () => {
    const task = await createTask({ title: "Arrumar o 312", assigneeId: BRUNO.id });
    await render(task, ANA);
    await changeElsewhere(task, TASK_STATUS.IN_PROGRESS, BRUNO);

    await press(button("Concluir tarefa"));

    expect(handlers.onRefused).toHaveBeenCalledWith(
      expect.objectContaining({ status: "inProgress", version: 2 }),
    );
    expect(handlers.onChanged).not.toHaveBeenCalled();
  });

  it("409: consulta a tarefa de novo e mostra como ela está (D25)", async () => {
    const task = await createTask({ title: "Arrumar o 312", assigneeId: BRUNO.id });
    await render(task, BRUNO);
    await changeElsewhere(task, TASK_STATUS.DONE, ANA);

    await press(pressable("Em andamento"));

    expect(handlers.onRefused).toHaveBeenCalledWith(expect.objectContaining({ status: "done" }));
    expect(button("Reabrir")).toBeDefined();
  });

  it("404: avisa que a tarefa não está mais disponível", async () => {
    const task = await createTask({ title: "Arrumar o 312", assigneeId: BRUNO.id });
    await render(task, BRUNO);
    await tasksService.updateTask(task.id, { assigneeId: ANA.id }, task.version, contextOf(ANA));

    await press(button("Concluir tarefa"));

    expect(handlers.onUnavailable).toHaveBeenCalledTimes(1);
    expect(handlers.onRefused).not.toHaveBeenCalled();
  });

  it("as demais falhas voltam a opção anterior e vão para a tela", async () => {
    await render(await createTask({ title: "Conferir o estoque" }), ANA);
    changeTaskStatus.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await press(pressable("Em andamento"));

    expect(handlers.onFailure).toHaveBeenCalledWith("offline");
    expect(isSelected("A fazer")).toBe(true);
  });
});
