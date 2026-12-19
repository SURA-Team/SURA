// Novidades de Tarefas (SPEC-037, T029; cenário 3.3; D13; TAR 37.07 a 37.09): a marca
// de novo nos itens de Minhas tarefas e o contador da entrada no menu vêm do Serviço
// de Notificações; abrir o detalhe marca os avisos da tarefa como lidos, e a marca e
// o contador somem.
//
// O app usa `react-test-renderer` nos testes de tela.
const mockReceivedListeners = new Set();

jest.mock("@/services/notifications/notifications-native", () => ({
  getNotificationsModule: () => ({
    setNotificationHandler: jest.fn(),
    addNotificationReceivedListener: (listener) => {
      mockReceivedListeners.add(listener);
      return { remove: () => mockReceivedListeners.delete(listener) };
    },
  }),
}));
jest.mock("@/services/notifications/push-registration", () => ({
  PUSH_PERMISSION: { UNSUPPORTED: "unsupported" },
  subscribePushTokenChanges: () => () => {},
  syncPushRegistration: async () => "granted",
}));
jest.mock("expo-network", () => ({ addNetworkStateListener: () => ({ remove: jest.fn() }) }));

const {
  act,
  ANA,
  BRUNO,
  contextOf,
  createTask,
  items,
  press,
  pressable,
  render,
  OTHER_ID,
  root,
  setUp,
  tasksMock,
  tearDown,
} = require("@/features/tasks/test-support/task-screens");

const React = require("react");
const { AppState, Text } = require("react-native");
const { router } = require("expo-router");
const AppHeader = require("@/components/layout/AppHeader").default;
const TaskListItem = require("@/features/tasks/components/TaskListItem").default;
const { tasksNewsCountOf } = require("@/features/tasks/useTasksNews");
const NotificationsProvider = require("@/providers/NotificationsProvider").default;
const notificationsMock = require("@/services/notifications/notifications-service.mock");

jest.setTimeout(20000);

const TASKS_READ = "tasks.tasks.read";

function notice(task, id = `aviso-${task.id}`) {
  return notificationsMock.addMockNotification(BRUNO.id, {
    id,
    type: "tasks.taskAssigned",
    module: "tasks",
    title: "Nova tarefa",
    summary: "Ana passou uma tarefa para você.",
    occurredAt: new Date().toISOString(),
    itemId: task.id,
    target: { screen: "taskDetail", params: { taskId: task.id } },
  });
}

async function flush() {
  for (let index = 0; index < 8; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function WithNotifications({ children }) {
  return React.createElement(NotificationsProvider, null, children);
}

function WithMenu({ children }) {
  return React.createElement(
    NotificationsProvider,
    null,
    React.createElement(AppHeader, { permissions: menuPermissions, user: BRUNO }),
    children,
  );
}

let menuPermissions = [TASKS_READ];

async function renderList(wrapper = WithNotifications) {
  await render(BRUNO, ["/tasks"], { wrapper });
  await flush();
}

const itemOf = (task) => items().find((node) => node.props.item.id === task.id);
const hostWith = (testID) =>
  root().findAll((node) => typeof node.type === "string" && node.props.testID === testID);
const newMarks = () => hostWith("task-new-mark");
const menuCounter = () => hostWith("menu-counter-my-tasks");
const menuEntry = () =>
  root().findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.accessibilityLabel?.startsWith("Minhas tarefas"),
  )[0];
const markRead = (task) =>
  notificationsMock.markNotificationsAsRead(
    { items: { module: "tasks", itemIds: [task.id] } },
    { userId: BRUNO.id },
  );
const unreadItems = async () =>
  (await notificationsMock.listUnreadNotificationItems("tasks", { userId: BRUNO.id })).itemIds;

async function openMenu() {
  const button = root().find(
    (node) => node.props.label === "Abrir menu" && typeof node.props.onPress === "function",
  );
  await act(async () => button.props.onPress());
  await flush();
}

beforeEach(() => {
  setUp();
  notificationsMock.resetNotificationsMock();
  mockReceivedListeners.clear();
  menuPermissions = [TASKS_READ];
});

afterEach(async () => {
  await flush();
  tearDown();
});

describe("contagem do resumo", () => {
  it("usa o unreadItemCount do módulo tasks", () => {
    expect(tasksNewsCountOf(undefined)).toBe(0);
    expect(tasksNewsCountOf([{ module: "files", unreadCount: 4, unreadItemCount: 2 }])).toBe(0);
    expect(
      tasksNewsCountOf([
        { module: "files", unreadCount: 4, unreadItemCount: 2 },
        { module: "tasks", unreadCount: 5, unreadItemCount: 3 },
      ]),
    ).toBe(3);
    expect(tasksNewsCountOf([{ module: "tasks", unreadItemCount: -1 }])).toBe(0);
  });
});

describe("avisos do mock de Tarefas, com as regras do servidor", () => {
  const taskNotices = async (user) =>
    (await notificationsMock.listNotifications({}, { userId: user.id })).items.filter(
      (item) => item.module === "tasks",
    );

  it("criar para um colega, concluir e devolver avisam; o lembrete, não", async () => {
    const sent = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    await createTask({ title: "Lembrete", assigneeId: ANA.id });

    const [assigned] = await taskNotices(BRUNO);
    expect(assigned).toMatchObject({
      type: "tasks.taskAssigned",
      title: "Nova tarefa",
      itemId: sent.id,
      isRead: false,
      target: { screen: "taskDetail", params: { taskId: sent.id } },
    });
    expect(assigned.summary).toMatch(/ te enviou uma tarefa\.$/);
    expect(JSON.stringify(assigned)).not.toContain("Repor o frigobar");
    expect(await taskNotices(ANA)).toEqual([]);

    await tasksMock.changeTaskStatus(sent.id, "done", sent.version, contextOf(BRUNO));
    const [completed] = await taskNotices(ANA);
    expect(completed).toMatchObject({ type: "tasks.taskCompleted", title: "Tarefa concluída" });

    const other = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await tasksMock.returnTask(other.id, "Não é comigo", other.version, contextOf(BRUNO));
    const [returned] = await taskNotices(ANA);
    expect(returned).toMatchObject({ type: "tasks.taskReturned", title: "Tarefa devolvida" });
    expect(JSON.stringify(returned)).not.toContain("Não é comigo");
  });

  it("trocar o responsável avisa os dois; mudar o prazo avisa o responsável", async () => {
    const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    const moved = await tasksMock.updateTask(
      task.id,
      { assigneeId: OTHER_ID },
      task.version,
      contextOf(ANA),
    );

    expect((await taskNotices(BRUNO)).map((item) => item.type)).toEqual([
      "tasks.taskReassigned",
      "tasks.taskAssigned",
    ]);
    expect((await taskNotices({ id: OTHER_ID })).map((item) => item.type)).toEqual([
      "tasks.taskAssigned",
    ]);

    await tasksMock.updateTask(task.id, { dueDate: "2027-01-10" }, moved.version, contextOf(ANA));
    expect((await taskNotices({ id: OTHER_ID })).map((item) => item.type)).toEqual([
      "tasks.dueDateChanged",
      "tasks.taskAssigned",
    ]);
  });
});

describe("marca de novo em Minhas tarefas (TAR 37.09)", () => {
  it("marca só a tarefa com aviso não lido", async () => {
    // Criar para Bruno já põe o aviso na central dele, como o servidor.
    const fresh = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    const seen = await createTask({ title: "Trocar a lâmpada", assigneeId: BRUNO.id });
    await markRead(seen);

    await renderList();

    expect(itemOf(fresh).props.isNew).toBe(true);
    expect(itemOf(seen).props.isNew).toBe(false);
    expect(newMarks()).toHaveLength(1);
    expect(itemOf(fresh).findAllByProps({ testID: "task-new-mark" }).length).toBeGreaterThan(0);
  });

  it("abrir o detalhe marca os avisos como lidos, e a marca some na volta", async () => {
    const fresh = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    notice(fresh, "aviso-2");
    await renderList();
    expect(itemOf(fresh).props.isNew).toBe(true);

    await press(pressable("Repor o frigobar"));
    await flush();
    expect(router.push).toHaveBeenCalled();
    expect(await unreadItems()).toEqual([]);

    await act(async () => router.back());
    await flush();
    expect(itemOf(fresh).props.isNew).toBe(false);
    expect(newMarks()).toHaveLength(0);
  });

  it("o push de um aviso novo de tarefa traz a marca sem sair da tela", async () => {
    const fresh = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    await markRead(fresh);
    await renderList();
    expect(itemOf(fresh).props.isNew).toBe(false);

    notice(fresh);
    await act(async () => {
      for (const listener of [...mockReceivedListeners]) {
        listener({ request: { content: { data: { module: "tasks", itemId: fresh.id } } } });
      }
    });
    await flush();

    expect(itemOf(fresh).props.isNew).toBe(true);
  });

  // Cenário 3.4: a marca some em todos os aparelhos, também com a lista já aberta.
  it("a volta ao primeiro plano atualiza a marca sem sair da tela", async () => {
    const listeners = new Set();
    const spy = jest.spyOn(AppState, "addEventListener").mockImplementation((event, listener) => {
      if (event === "change") listeners.add(listener);
      return { remove: () => listeners.delete(listener) };
    });
    const goTo = async (state) => {
      await act(async () => {
        for (const listener of [...listeners]) listener(state);
      });
      await flush();
    };
    try {
      const read = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
      const fresh = await createTask({ title: "Trocar a lâmpada", assigneeId: BRUNO.id });
      await markRead(fresh);
      await renderList();
      expect(itemOf(read).props.isNew).toBe(true);
      expect(itemOf(fresh).props.isNew).toBe(false);

      // Lida em outro aparelho, e um aviso novo da outra, com o app em segundo plano.
      await markRead(read);
      notice(fresh, "aviso-2");
      await goTo("background");
      expect(itemOf(read).props.isNew).toBe(true);

      await goTo("active");
      expect(itemOf(read).props.isNew).toBe(false);
      expect(itemOf(fresh).props.isNew).toBe(true);
    } finally {
      spy.mockRestore();
    }
  });
});

describe("contador de Minhas tarefas no menu (TAR 37.07 e 37.08)", () => {
  it("mostra as tarefas com novidade e some depois de lidas", async () => {
    const first = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    const second = await createTask({ title: "Trocar a lâmpada", assigneeId: BRUNO.id });
    notice(first, "aviso-2");
    await renderList(WithMenu);

    await openMenu();
    // Dois avisos da mesma tarefa contam uma vez.
    expect(menuCounter()).toHaveLength(1);
    expect(menuCounter()[0].findByType(Text).props.children).toBe("2");
    expect(menuEntry().props.accessibilityLabel).toBe("Minhas tarefas, 2 tarefas com novidade");

    // Lida em outro aparelho: ao abrir, o menu pede o resumo de novo.
    await renderList(WithMenu);
    await markRead(second);
    await openMenu();
    expect(menuCounter()[0].findByType(Text).props.children).toBe("1");
    expect(menuEntry().props.accessibilityLabel).toBe("Minhas tarefas, 1 tarefa com novidade");

    await renderList(WithMenu);
    await markRead(first);
    await openMenu();
    expect(menuCounter()).toHaveLength(0);
    expect(menuEntry().props.accessibilityLabel).toBe("Minhas tarefas");
  });

  it("sem a permissão de ver tarefas, a entrada não aparece", async () => {
    menuPermissions = ["files.files.read"];
    await renderList(WithMenu);
    await openMenu();

    expect(menuEntry()).toBeUndefined();
    // "Minhas tarefas" continua como título da tela; no menu some a seção inteira.
    const shown = root()
      .findAllByType(Text)
      .map((node) => node.props.children);
    expect(shown).toContain("Arquivos");
    expect(shown).not.toContain("Tarefas");
  });

  it("os avisos de outros módulos não contam", async () => {
    const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
    await markRead(task);
    notificationsMock.addMockNotification(BRUNO.id, {
      id: "aviso-arquivo",
      type: "files.fileShared",
      module: "files",
      title: "Arquivo",
      summary: "Um arquivo novo.",
      occurredAt: new Date().toISOString(),
      itemId: task.id,
      target: { screen: "fileDetail", params: { fileId: "f-1" } },
    });
    await renderList(WithMenu);
    await openMenu();

    expect(menuCounter()).toHaveLength(0);
    expect(itemOf(task).props.isNew).toBe(false);
    expect(root().findAllByType(TaskListItem)).toHaveLength(1);
  });
});
