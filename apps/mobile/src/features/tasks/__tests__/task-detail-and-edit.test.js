// Detalhe e edição da tarefa (SPEC-036, T051), sobre o mock: os cenários 3.1 a 3.3,
// 3.5 e 3.7, a recusa (404, 409 e 412) e a falta de conexão. Os cenários 3.4 e 3.6
// são do servidor (T046). A lista, o detalhe e a edição rodam numa pilha de rotas,
// como no app.
//
// O app usa `react-test-renderer` nos testes de tela.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockPermissions = { granted: [], isLoading: false, hasError: false, reload: jest.fn() };
// Pilha de rotas: a última é a tela em foco.
const mockNavigation = { stack: [], onChange: () => {}, Route: null };

jest.mock("expo-router", () => {
  const { createContext, useContext, useEffect } = require("react");
  const Route = createContext({ params: {}, focused: true });
  mockNavigation.Route = Route;
  const go = (stack) => {
    mockNavigation.stack = stack;
    mockNavigation.onChange(stack);
  };

  return {
    router: {
      back: jest.fn(() => go(mockNavigation.stack.slice(0, -1))),
      push: jest.fn((href) => go([...mockNavigation.stack, href])),
      replace: jest.fn((href) => go([...mockNavigation.stack.slice(0, -1), href])),
      canGoBack: () => mockNavigation.stack.length > 1,
    },
    useLocalSearchParams: () => useContext(Route).params,
    useFocusEffect: (effect) => {
      const { focused } = useContext(Route);
      useEffect(() => (focused ? effect() : undefined), [effect, focused]);
    },
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/hooks/useUserPermissions", () => ({
  usePermissionsState: () => ({
    can: (permission) => mockPermissions.granted.includes(permission),
    isLoading: mockPermissions.isLoading,
    hasError: mockPermissions.hasError,
    reload: mockPermissions.reload,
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
const { StyleSheet, Text, TextInput, View } = require("react-native");
const Button = require("@/components/ui/Button").default;
const Icon = require("@/components/ui/Icon").default;
const PageHeading = require("@/components/ui/PageHeading").default;
const StateCard = require("@/components/ui/StateCard").default;
const AssigneePicker = require("@/features/tasks/components/AssigneePicker").default;
const TaskListItem = require("@/features/tasks/components/TaskListItem").default;
const TaskSourceLink = require("@/features/tasks/components/TaskSourceLink").default;
const TaskStatusBadge = require("@/features/tasks/components/TaskStatusBadge").default;
const { clearTaskCache } = require("@/features/tasks/task-cache");
const { clearTaskNotice, currentTaskNotice } = require("@/features/tasks/task-notice");
const { takeTaskRefusal } = require("@/features/tasks/task-refusal");
const { ApiRequestError } = require("@/services/http/errors");
const { isOnline } = require("@/services/network/network-service");
const { PERMISSIONS } = require("@/services/permissions/permissions-service");
const tasksService = require("@/services/tasks/tasks-service");
const tasksMock = require("@/services/tasks/tasks-service.mock");
const { forgetMyName } = require("@/services/users/my-name");
const usersService = require("@/services/users/users-service");
const { colors, fontVariants } = require("@/theme");
const TaskDetailScreen = require("../../../app/tasks/[id]/index").default;
const EditTaskScreen = require("../../../app/tasks/[id]/edit").default;
const MyTasksScreen = require("../../../app/tasks/index").default;

const { TASK_STATUS } = tasksService;

// Das fixtures do Chat: user-2, user-3 e user-6 são ativos da mesma propriedade.
const ANA = Object.freeze({ id: "user-2", roles: ["employee"] });
const BRUNO = Object.freeze({ id: "user-3", roles: ["employee"] });
const OTHER_ID = "user-6";
const contextOf = (user) => ({ userId: user.id, roles: user.roles });

const CHANGED_MESSAGE =
  "Sua mudança não foi salva: a tarefa mudou. A tela já mostra como ela está agora.";
const UNAVAILABLE_MESSAGE = "Esta tarefa não está mais disponível.";
const ONLY_CREATOR_MESSAGE =
  "Só quem criou pode editar o título, a descrição, o prazo e o responsável.";
const SOURCE = Object.freeze({
  type: "chatMessage",
  conversationId: "conv-1",
  messageId: "msg-1",
});

let renderer;
let updateTask;
let sequence;

function createTask(input, author = ANA) {
  sequence += 1;

  return tasksService.createTask(input, `chave-${sequence}`, contextOf(author));
}

/** Edita fora da tela, sem contar em `updateTask`. */
function editElsewhere(task, changes, version = task.version) {
  return tasksMock.updateTask(task.id, changes, version, contextOf(ANA));
}

const apiError = (status, code, details) =>
  new ApiRequestError("Falha.", { status, code, details });
const nameOf = async (id) => {
  const task = await createTask({ title: "Nome", assigneeId: id }, id === ANA.id ? BRUNO : ANA);

  return (await tasksMock.getTask(task.id, contextOf(id === ANA.id ? BRUNO : ANA))).assignee.name;
};

/** Uma tela da pilha. As de baixo continuam montadas, como no app. */
function StackScreen({ href, focused }) {
  const [, id, page] = /^\/tasks(?:\/([^/]+))?(?:\/(edit))?$/.exec(href);
  const Screen = page ? EditTaskScreen : id ? TaskDetailScreen : MyTasksScreen;
  const value = React.useMemo(
    () => ({ params: id ? { id: decodeURIComponent(id) } : {}, focused }),
    [focused, id],
  );

  return React.createElement(
    mockNavigation.Route.Provider,
    { value },
    React.createElement(Screen),
  );
}

function App() {
  const [stack, setStack] = React.useState(mockNavigation.stack);
  React.useLayoutEffect(() => {
    mockNavigation.onChange = setStack;
  }, []);

  return React.createElement(
    View,
    null,
    stack.map((href, index) =>
      React.createElement(StackScreen, {
        focused: index === stack.length - 1,
        href,
        key: `${index}-${href}`,
      }),
    ),
  );
}

async function render(user, stack = ["/tasks"]) {
  mockSession.user = user;
  mockNavigation.stack = stack;
  await act(async () => {
    renderer = create(React.createElement(App));
  });
}

/** Renderiza as telas de novo, com a sessão e as permissões do momento. */
async function rerender() {
  await act(async () => mockNavigation.onChange([...mockNavigation.stack]));
}

/** A renovação do token traz os mesmos papéis noutra referência. */
async function renewToken(user) {
  mockSession.user = { ...user, roles: [...user.roles] };
  await rerender();
}

/** Uma resposta que o teste entrega quando quiser. */
function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((onResolve, onReject) => {
    resolve = onResolve;
    reject = onReject;
  });

  return { promise, resolve, reject };
}

const detailPath = (task) => `/tasks/${task.id}`;
const editPath = (task) => `/tasks/${task.id}/edit`;
const path = () => mockNavigation.stack.at(-1);
const screen = () => renderer.root.findAllByType(StackScreen).at(-1);
const texts = () =>
  screen()
    .findAllByType(Text)
    .map((node) => node.props.children)
    .filter((value) => typeof value === "string");
const badgeLabels = () =>
  screen()
    .findAllByType(TaskStatusBadge)
    .map((node) => node.findByType(Text).props.children);
const badgeLabel = () => screen().findByType(TaskStatusBadge).findByType(Text).props.children;
const titles = () =>
  screen()
    .findAllByType(TaskListItem)
    .map((node) => node.props.item.title);
const pressable = (label) =>
  screen().findAll(
    (node) => Boolean(node.props.onPress) && node.props.accessibilityLabel?.startsWith(label),
  )[0];
const button = (label) =>
  screen()
    .findAllByType(Button)
    .find((node) => node.props.label === label);
const input = (label) =>
  screen()
    .findAllByType(TextInput)
    .find((node) => node.props.accessibilityLabel === label);

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
}

async function type(label, value) {
  await act(async () => input(label).props.onChangeText(value));
}

/** Abre a escolha do responsável e fica com o colega, ou com "Eu (lembrete)". */
async function chooseAssignee(id) {
  await press(pressable("Trocar o responsável"));
  const picker = screen().findByType(AssigneePicker);
  const { items } = await tasksService.listAssigneeOptions({}, contextOf(mockSession.user));
  await act(async () => picker.props.onSelect(items.find((item) => item.id === id) ?? null));
}

beforeEach(() => {
  tasksMock.resetTasksMock();
  forgetMyName();
  sequence = 0;
  updateTask = jest.spyOn(tasksService, "updateTask");
  mockPermissions.granted = [
    PERMISSIONS.TASKS_READ,
    PERMISSIONS.TASKS_CREATE,
    PERMISSIONS.TASKS_UPDATE,
  ];
  mockPermissions.isLoading = false;
  mockPermissions.hasError = false;
  mockPermissions.reload = jest.fn();
  clearTaskCache();
  isOnline.mockImplementation(async () => true);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  act(() => clearTaskNotice());
  jest.restoreAllMocks();
});

describe("detalhe", () => {
  it("(cenário 3.1) o toque no item abre os dados da tarefa, com a origem", async () => {
    const anaName = await nameOf(ANA.id);
    tasksMock.resetTasksMock();
    const task = await createTask({
      title: "Levar berço",
      description: "Quarto 304",
      assigneeId: BRUNO.id,
      dueDate: "2099-12-04",
      dueTime: "14:00",
      source: SOURCE,
    });
    await render(BRUNO);

    await press(pressable("Levar berço"));

    expect(path()).toBe(detailPath(task));
    expect(badgeLabel()).toBe("A fazer");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Recebida",
        "Levar berço",
        "Quarto 304",
        "Prazo",
        "Responsável",
        "Você",
        "Criada por",
        anaName,
        "Origem",
        "Datas",
      ]),
    );
    expect(texts().some((text) => text.includes("14:00"))).toBe(true);
    expect(texts().some((text) => text.startsWith("Criada hoje às "))).toBe(true);
    expect(screen().findByType(TaskSourceLink).props.source).toEqual(SOURCE);
    // Os ícones das linhas de dados, na ordem do frame (AJUSTE-002).
    const icons = screen().findAllByType(Icon).map((icon) => icon.props.name);
    expect(icons).toEqual(
      expect.arrayContaining(["calendar", "user", "user-plus", "thread", "clock"]),
    );
  });

  it("o aviso de quem não criou, o Voltar e o prazo atrasado seguem os frames", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    jest.spyOn(tasksService, "getTask").mockResolvedValue({ ...task, overdue: true });
    await render(BRUNO, ["/tasks", detailPath(task)]);

    // TAR 36.11: fundo lilás, ícone e texto azul-marinho.
    const note = screen()
      .findAllByType(Text)
      .find((node) => node.props.children === ONLY_CREATOR_MESSAGE);
    expect(StyleSheet.flatten(note.props.style)).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: colors.brand.deep,
    });
    const noteBox = screen().find(
      (node) =>
        node.type === View &&
        node.props.style &&
        StyleSheet.flatten(node.props.style).backgroundColor === colors.palette.primary[50],
    );
    expect(StyleSheet.flatten(noteBox.props.style)).toMatchObject({
      gap: 10,
      paddingHorizontal: 14,
      paddingVertical: 12,
      borderRadius: 12,
    });
    expect(screen().findByType(PageHeading).props.variant).toBe("frame");
    // TAR 36.21: o prazo atrasado em SemiBold vermelho.
    const due = screen()
      .findAllByType(Text)
      .find((node) => {
        const style = StyleSheet.flatten(node.props.style);

        return style?.color === colors.tasks.overdue && style.fontSize === 14;
      });
    expect(StyleSheet.flatten(due.props.style)).toMatchObject(fontVariants.inter.semiBold);
  });

  it("a tarefa vencida mostra Atrasada no topo, e a concluída, não (TAR 36.21)", async () => {
    const task = await createTask({
      title: "Levar berço",
      assigneeId: BRUNO.id,
      dueDate: "2020-01-06",
    });
    await render(BRUNO);
    await press(pressable("Levar berço"));

    expect(badgeLabels()).toEqual(["A fazer", "Atrasada"]);
    expect(texts()).toContain("Recebida");
    // Com a letra grande, a aba passa para a linha de baixo em vez de sair da tela.
    const row = screen().find(
      (node) =>
        node.type === View && node.props.children?.[0]?.[0]?.type === TaskStatusBadge,
    );
    expect(StyleSheet.flatten(row.props.style).flexWrap).toBe("wrap");

    await press(button("Concluir tarefa"));
    expect(path()).toBe(detailPath(task));
    expect(badgeLabels()).toEqual(["Concluída"]);
  });

  it("mostra o cargo de cada pessoa (D23)", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    const { assignee } = await tasksMock.getTask(task.id, contextOf(ANA));
    expect(assignee.jobTitleName).toEqual(expect.any(String));
    await render(ANA, ["/tasks", detailPath(task)]);

    expect(texts()).toEqual(
      expect.arrayContaining(["Enviada", assignee.name, assignee.jobTitleName, "Você criou"]),
    );
  });

  it("sem os nomes, o detalhe abre com o aviso no lugar deles", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    jest
      .spyOn(tasksService, "getTask")
      .mockResolvedValue({ ...task, assignee: undefined, createdBy: undefined });
    await render(ANA, ["/tasks", detailPath(task)]);

    expect(texts()).toEqual(expect.arrayContaining(["Levar berço", "Nome indisponível no momento"]));
  });

  it("(cenário 3.3) o responsável muda o status e conclui, mas não vê Editar", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, ["/tasks", detailPath(task)]);

    expect(button("Editar")).toBeUndefined();
    expect(texts()).toContain(ONLY_CREATOR_MESSAGE);

    await press(pressable("Em andamento"));
    expect(badgeLabel()).toBe("Em andamento");

    await press(button("Concluir tarefa"));
    expect(badgeLabel()).toBe("Concluída");
    expect(button("Concluir tarefa")).toBeUndefined();
    expect(button("Reabrir").props.disabled).toBe(false);
    expect(texts()).not.toContain(ONLY_CREATOR_MESSAGE);
  });

  it("quem criou vê Editar, sem o seletor de status, e na concluída só Reabrir", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task)]);

    expect(button("Editar")).toBeDefined();
    expect(pressable("Em andamento")).toBeUndefined();
    expect(texts()).not.toContain(ONLY_CREATOR_MESSAGE);

    await press(button("Concluir tarefa"));
    expect(button("Editar")).toBeUndefined();
    await press(button("Reabrir"));
    expect(badgeLabel()).toBe("A fazer");
    expect(button("Editar")).toBeDefined();
  });

  it("sem tasks.tasks.update, mostra só os dados", async () => {
    mockPermissions.granted = [PERMISSIONS.TASKS_READ];
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, ["/tasks", detailPath(task)]);

    expect(texts()).toContain("Levar berço");
    expect(pressable("Em andamento")).toBeUndefined();
    expect(button("Concluir tarefa")).toBeUndefined();
  });

  it("sem tasks.tasks.read, avisa e não consulta", async () => {
    mockPermissions.granted = [];
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    const getTask = jest.spyOn(tasksService, "getTask");
    await render(BRUNO, ["/tasks", detailPath(task)]);

    expect(getTask).not.toHaveBeenCalled();
    expect(screen().findByType(StateCard).props.title).toBe("Você não pode ver tarefas");
  });

  it("412 ao mudar o status mostra a tarefa atualizada com o aviso (TAR 36.15)", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, ["/tasks", detailPath(task)]);
    await editElsewhere(task, { title: "Levar dois berços" });

    await press(button("Concluir tarefa"));

    expect(texts()).toEqual(expect.arrayContaining(["Levar dois berços", CHANGED_MESSAGE]));
    expect(badgeLabel()).toBe("A fazer");

    await press(button("Concluir tarefa"));
    expect(badgeLabel()).toBe("Concluída");
    expect(texts()).not.toContain(CHANGED_MESSAGE);
  });

  it("404 ao abrir avisa e volta para a lista", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO);
    await editElsewhere(task, { assigneeId: OTHER_ID });

    await press(pressable("Levar berço"));

    expect(path()).toBe("/tasks");
    expect(currentTaskNotice()).toBe(UNAVAILABLE_MESSAGE);
    expect(titles()).toEqual([]);
  });

  it("404 ao concluir avisa e volta para a lista", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, ["/tasks", detailPath(task)]);
    await editElsewhere(task, { assigneeId: OTHER_ID });

    await press(button("Concluir tarefa"));

    expect(path()).toBe("/tasks");
    expect(currentTaskNotice()).toBe(UNAVAILABLE_MESSAGE);
  });

  it("o 404 que chega depois de a pessoa sair não volta outra tela nem avisa", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    const answer = deferred();
    jest.spyOn(tasksService, "getTask").mockReturnValue(answer.promise);
    await render(BRUNO, ["/tasks", "/tasks", detailPath(task)]);

    await press(pressable("Voltar"));
    await act(async () => answer.reject(apiError(404, "TASK_NOT_FOUND")));

    expect(mockNavigation.stack).toEqual(["/tasks", "/tasks"]);
    expect(currentTaskNotice()).toBeNull();
  });

  it("o toque duplo em Voltar volta uma tela só", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, ["/tasks", "/tasks", detailPath(task)]);

    const { onPress } = pressable("Voltar").props;
    await act(async () => {
      onPress();
      onPress();
    });

    expect(mockNavigation.stack).toEqual(["/tasks", "/tasks"]);
  });

  it.each([["antes"], ["depois"]])(
    "a exclusão com uma consulta que recebe 404 %s dela volta uma tela, com o aviso certo",
    async (order) => {
      const task = await createTask({ title: "Comprar pilhas" });
      await render(ANA, ["/tasks", "/tasks", detailPath(task)]);
      await press(button("Excluir"));
      // A volta da permissão de ver consulta a tarefa com a confirmação aberta.
      const { granted } = mockPermissions;
      const load = deferred();
      jest.spyOn(tasksService, "getTask").mockReturnValue(load.promise);
      mockPermissions.granted = [];
      await rerender();
      mockPermissions.granted = granted;
      await rerender();
      const removal = deferred();
      jest.spyOn(tasksService, "deleteTask").mockReturnValue(removal.promise);
      await act(async () => {
        button("Sim, excluir").props.onPress();
      });

      const answers = [
        () => load.reject(apiError(404, "TASK_NOT_FOUND")),
        () => removal.resolve(),
      ];
      if (order === "depois") answers.reverse();
      for (const answer of answers) await act(async () => answer());

      expect(mockNavigation.stack).toEqual(["/tasks", "/tasks"]);
      expect(currentTaskNotice()).toBe("Lembrete excluído.");
    },
  );

  it("erro ao abrir oferece tentar de novo", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    jest
      .spyOn(tasksService, "getTask")
      .mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));
    await render(BRUNO, ["/tasks", detailPath(task)]);

    const { title, action } = screen().findByType(StateCard).props;
    expect(title).toBe("Não foi possível carregar a tarefa");
    await act(async () => action.onPress());
    expect(texts()).toContain("Levar berço");
  });

  it("offline, os dados continuam, e as ações ficam indisponíveis (TAR 36.16)", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task)]);
    isOnline.mockImplementation(async () => false);
    jest
      .spyOn(tasksService, "changeTaskStatus")
      .mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await press(button("Concluir tarefa"));

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Levar berço",
        "Sem internet. Concluir e editar voltam quando a internet voltar.",
      ]),
    );
    expect(button("Concluir tarefa").props.disabled).toBe(true);
    expect(button("Editar").props.disabled).toBe(true);
  });

  // Na API, as permissões são lidas a cada tela: sem internet, a leitura delas também
  // falha, e o detalhe aberto pelo aviso não pode parar nela (SPEC-037, "Sem conexão").
  describe("aberto pelo aviso sem internet (TAR 37.06)", () => {
    const NEEDS_INTERNET = "Você precisa de internet para abrir esta tarefa";
    const ERROR_TITLE = "Não foi possível carregar a tarefa";
    let getTask;

    beforeEach(() => jest.useFakeTimers());
    afterEach(() => jest.useRealTimers());

    /** O aparelho confere a rede a cada 3 segundos, e a tela lê de novo 1 depois. */
    async function waitForNextRead() {
      await act(async () => jest.advanceTimersByTimeAsync(3000));
      await act(async () => jest.advanceTimersByTimeAsync(1000));
    }

    function failNetwork() {
      getTask = jest
        .spyOn(tasksService, "getTask")
        .mockImplementation(async () => Promise.reject(apiError(0, "NETWORK_ERROR")));
    }

    function disconnect() {
      mockPermissions.hasError = true;
      isOnline.mockImplementation(async () => false);
      failNetwork();
    }

    async function reconnect() {
      getTask.mockRestore();
      isOnline.mockImplementation(async () => true);
      // Como no gancho real: ler de novo volta a "carregando" até a resposta.
      mockPermissions.reload.mockImplementation(() => {
        Object.assign(mockPermissions, { hasError: false, isLoading: true });
      });
      await waitForNextRead();
      await rerender();
      mockPermissions.isLoading = false;
      await rerender();
    }

    it("a tarefa já aberta mostra os últimos dados, com as ações indisponíveis", async () => {
      const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
      await render(BRUNO, ["/tasks", detailPath(task)]);
      disconnect();
      await render(BRUNO, [detailPath(task)]);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Repor o frigobar",
          "Sem internet. Concluir, mudar o status e devolver voltam quando a internet voltar.",
        ]),
      );
      expect(texts()).not.toContain(ERROR_TITLE);
      expect(button("Concluir tarefa").props.disabled).toBe(true);
      expect(button("Devolver a quem criou").props.disabled).toBe(true);

      await tasksMock.updateTask(task.id, { title: "Repor o cofre" }, task.version, contextOf(ANA));
      await reconnect();
      expect(mockPermissions.reload).toHaveBeenCalledTimes(1);
      expect(texts()).toContain("Repor o cofre");
    });

    it("a tarefa nunca aberta avisa que precisa de internet e abre quando ela volta", async () => {
      const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
      disconnect();
      await render(BRUNO, [detailPath(task)]);

      expect(texts()).toContain(NEEDS_INTERNET);
      expect(texts()).not.toContain(ERROR_TITLE);
      expect(texts()).not.toContain("Levar berço");

      // Ainda sem internet, o botão tenta de novo, e o aviso continua.
      await act(async () => screen().findByType(StateCard).props.action.onPress());
      expect(mockPermissions.reload).toHaveBeenCalledTimes(1);
      expect(texts()).toContain(NEEDS_INTERNET);

      await reconnect();
      expect(texts()).toContain("Levar berço");
      expect(texts()).not.toContain(NEEDS_INTERNET);
    });

    // A rede está no ar, mas o pedido não chega ao servidor: nada avisa que a conexão
    // voltou, e os dados guardados continuam antigos até uma leitura dar certo.
    it("com a rede no ar, os últimos dados ficam com a faixa até uma leitura dar certo", async () => {
      const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
      await render(BRUNO, ["/tasks", detailPath(task)]);
      const banner =
        "Sem internet. Concluir, mudar o status e devolver voltam quando a internet voltar.";
      await tasksMock.updateTask(task.id, { title: "Repor o cofre" }, task.version, contextOf(ANA));
      failNetwork();
      await render(BRUNO, [detailPath(task)]);
      expect(texts()).toEqual(expect.arrayContaining(["Repor o frigobar", banner]));

      for (let attempt = 0; attempt < 2; attempt += 1) {
        await waitForNextRead();
        expect(texts()).toEqual(expect.arrayContaining(["Repor o frigobar", banner]));
        expect(button("Concluir tarefa").props.disabled).toBe(true);
      }
      expect(getTask.mock.calls.length).toBeGreaterThanOrEqual(3);

      getTask.mockRestore();
      await waitForNextRead();
      expect(texts()).toContain("Repor o cofre");
      expect(texts()).not.toContain(banner);
      expect(button("Concluir tarefa").props.disabled).toBe(false);
    });

    // O pedido saiu e não voltou a tempo: ler não muda nada no servidor, e a tela trata
    // como falta de conexão, como a central de avisos.
    it("o tempo esgotado também mostra os últimos dados, com a faixa", async () => {
      const task = await createTask({ title: "Repor o frigobar", assigneeId: BRUNO.id });
      await render(BRUNO, ["/tasks", detailPath(task)]);
      getTask = jest
        .spyOn(tasksService, "getTask")
        .mockImplementation(async () => Promise.reject(apiError(0, "REQUEST_TIMEOUT")));
      await render(BRUNO, [detailPath(task)]);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Repor o frigobar",
          "Sem internet. Concluir, mudar o status e devolver voltam quando a internet voltar.",
        ]),
      );
      expect(texts()).not.toContain(ERROR_TITLE);
    });

    it("com a rede no ar, a tarefa nunca aberta abre sozinha quando o servidor responde", async () => {
      const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
      failNetwork();
      await render(BRUNO, [detailPath(task)]);
      expect(texts()).toContain(NEEDS_INTERNET);

      await waitForNextRead();
      expect(texts()).toContain(NEEDS_INTERNET);

      getTask.mockRestore();
      await waitForNextRead();
      expect(texts()).toContain("Levar berço");
      expect(texts()).not.toContain(NEEDS_INTERNET);
    });

    // O servidor volta entre as duas leituras: a das permissões falha, e a da tarefa, não.
    describe("a tarefa chega, mas a leitura das permissões ainda falhou", () => {
      /** Uma leitura das permissões que termina em falha ou com a lista. */
      async function finishPermissions(hasError) {
        await rerender();
        Object.assign(mockPermissions, { hasError, isLoading: false });
        await rerender();
      }

      beforeEach(async () => {
        const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
        disconnect();
        mockPermissions.reload.mockImplementation(() => {
          Object.assign(mockPermissions, { hasError: false, isLoading: true });
        });
        await render(BRUNO, [detailPath(task)]);
        isOnline.mockImplementation(async () => true);
        await waitForNextRead();
        getTask.mockRestore();
        await finishPermissions(true);
      });

      it("mostra a tarefa com a faixa e lê as permissões de novo sozinha", async () => {
        expect(texts()).toContain("Levar berço");
        expect(texts()).not.toContain(ERROR_TITLE);
        expect(button("Concluir tarefa").props.disabled).toBe(true);

        await waitForNextRead();
        expect(mockPermissions.reload).toHaveBeenCalledTimes(2);
        await finishPermissions(false);
        expect(texts()).toContain("Levar berço");
        expect(button("Concluir tarefa").props.disabled).toBe(false);
      });

      it("se falhar outra vez, fica no erro com nova tentativa, sem repetir", async () => {
        await waitForNextRead();
        await finishPermissions(true);
        expect(texts()).toContain(ERROR_TITLE);

        await waitForNextRead();
        await waitForNextRead();
        expect(mockPermissions.reload).toHaveBeenCalledTimes(2);
      });
    });

    it("com internet, a falha das permissões continua no erro com nova tentativa", async () => {
      const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
      mockPermissions.hasError = true;
      await render(BRUNO, ["/tasks", detailPath(task)]);

      const { title, action } = screen().findByType(StateCard).props;
      expect(title).toBe(ERROR_TITLE);
      expect(texts()).not.toContain("Levar berço");
      await act(async () => action.onPress());
      expect(mockPermissions.reload).toHaveBeenCalledTimes(1);
    });
  });
});

describe("edição", () => {
  it("(cenário 3.2) quem criou edita e salva, e o detalhe mostra os valores novos", async () => {
    const otherName = await nameOf(OTHER_ID);
    tasksMock.resetTasksMock();
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task)]);
    await press(button("Editar"));
    expect(path()).toBe(editPath(task));
    expect(input("TÍTULO").props.value).toBe("Levar berço");

    await type("TÍTULO", "Levar dois berços");
    await type("DESCRIÇÃO", "Quartos 304 e 305");
    await type("Data do prazo, DD/MM/AAAA", "04122099");
    await type("Hora do prazo, HH:MM", "1430");
    await chooseAssignee(OTHER_ID);
    await press(button("Salvar alterações"));

    expect(updateTask).toHaveBeenCalledTimes(1);
    expect(updateTask).toHaveBeenCalledWith(
      task.id,
      {
        title: "Levar dois berços",
        description: "Quartos 304 e 305",
        dueDate: "2099-12-04",
        dueTime: "14:30",
        assigneeId: OTHER_ID,
      },
      task.version,
      contextOf(ANA),
    );
    expect(path()).toBe(detailPath(task));
    // D18: as pessoas vêm da nova consulta do detalhe.
    expect(texts()).toEqual(
      expect.arrayContaining(["Levar dois berços", "Quartos 304 e 305", otherName]),
    );
    expect(texts().some((text) => text.includes("14:30"))).toBe(true);
    expect(texts()).not.toContain(CHANGED_MESSAGE);
  });

  it("\"Salvar alterações\" e \"Cancelar\" usam a mesma letra (TAR 36.17)", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);

    for (const label of ["Salvar alterações", "Cancelar"]) {
      expect(StyleSheet.flatten(button(label).findByType(Text).props.style)).toMatchObject({
        ...fontVariants.inter.semiBold,
        fontSize: 16,
        lineHeight: 20,
      });
    }
  });

  it("envia só o que mudou; sem mudança, volta sem pedido", async () => {
    const task = await createTask({
      title: "Levar berço",
      description: "Quarto 304",
      assigneeId: BRUNO.id,
      dueDate: "2099-12-04",
      dueTime: "14:00",
    });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await press(button("Salvar alterações"));
    expect(updateTask).not.toHaveBeenCalled();
    expect(path()).toBe(detailPath(task));

    await press(button("Editar"));
    await type("Data do prazo, DD/MM/AAAA", "");
    expect(input("Hora do prazo, HH:MM").props.value).toBe("");
    await press(button("Salvar alterações"));
    expect(updateTask.mock.calls[0][1]).toEqual({ dueDate: null });
    expect(texts()).toContain("Sem prazo");
  });

  describe("aviso do novo prazo (TAR 36.17)", () => {
    const DUE_HINT = "Sem hora, o prazo vence no fim do dia.";
    const dueNotices = () => texts().filter((text) => text.endsWith("avisado do novo prazo."));

    it("mudar o prazo da tarefa de um colega diz que ele vai ser avisado", async () => {
      const name = await nameOf(BRUNO.id);
      tasksMock.resetTasksMock();
      const task = await createTask({
        title: "Levar berço",
        assigneeId: BRUNO.id,
        dueDate: "2099-12-04",
        dueTime: "14:00",
      });
      await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
      expect(dueNotices()).toEqual([]);
      expect(texts()).toContain(DUE_HINT);

      await type("Data do prazo, DD/MM/AAAA", "05122099");
      expect(dueNotices()).toEqual([`${name} vai ser avisado do novo prazo.`]);
      expect(texts()).not.toContain(DUE_HINT);

      // De volta ao prazo de antes, não há o que avisar.
      await type("Data do prazo, DD/MM/AAAA", "04122099");
      expect(dueNotices()).toEqual([]);
      expect(texts()).toContain(DUE_HINT);
    });

    it("com o prazo que já passou, os dois avisos aparecem", async () => {
      const name = await nameOf(BRUNO.id);
      tasksMock.resetTasksMock();
      const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
      await render(ANA, ["/tasks", detailPath(task), editPath(task)]);

      await type("Data do prazo, DD/MM/AAAA", "06012020");

      expect(texts()).toContain("Esse prazo já passou. A tarefa vai ficar atrasada.");
      expect(dueNotices()).toEqual([`${name} vai ser avisado do novo prazo.`]);
    });

    it("no lembrete, a frase não aparece", async () => {
      const task = await createTask({ title: "Comprar pilhas" });
      await render(ANA, ["/tasks", detailPath(task), editPath(task)]);

      await type("Data do prazo, DD/MM/AAAA", "05122099");

      expect(dueNotices()).toEqual([]);
      expect(texts()).toContain(DUE_HINT);
    });
  });

  it("no lembrete, o avatar tem as iniciais do perfil de quem entrou (AJUSTE-033)", async () => {
    const task = await createTask({ title: "Comprar pilhas" });
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue({ id: ANA.id, name: "Ana Souza" });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);

    expect(texts()).toEqual(expect.arrayContaining(["AS", "Eu (lembrete)"]));
  });

  it("(cenário 3.5) colega no lembrete avisa e, ao salvar, o item sai de Lembretes", async () => {
    const task = await createTask({ title: "Comprar pilhas" });
    await render(ANA);
    await press(pressable("Lembretes"));
    await press(pressable("Comprar pilhas"));
    expect(texts()).toContain("Lembrete · só você vê");
    await press(button("Editar"));
    expect(texts()).toEqual(expect.arrayContaining(["Editar lembrete", "Eu (lembrete)"]));

    await chooseAssignee(BRUNO.id);
    expect(
      texts().some((text) =>
        /^Ao salvar, sai de Lembretes e vai para Enviadas\. .+ passa a ver\.$/.test(text),
      ),
    ).toBe(true);
    await press(button("Salvar alterações"));

    expect(updateTask.mock.calls[0][1]).toEqual({ assigneeId: BRUNO.id });
    expect(path()).toBe(detailPath(task));
    expect(texts()).toContain("Enviada");

    await press(pressable("Voltar"));
    expect(path()).toBe("/tasks");
    expect(titles()).toEqual([]);
    await press(pressable("Enviadas"));
    expect(titles()).toEqual(["Comprar pilhas"]);
  });

  it("escolher Eu (lembrete) numa tarefa manda o id de quem criou", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);

    await chooseAssignee(null);
    await press(button("Salvar alterações"));

    expect(updateTask.mock.calls[0][1]).toEqual({ assigneeId: ANA.id });
    expect(texts()).toContain("Lembrete · só você vê");
  });

  it("(cenário 3.7) título vazio mostra o aviso no campo e mantém o resto", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await type("DESCRIÇÃO", "Quarto 304");
    await type("TÍTULO", "   ");

    await press(button("Salvar alterações"));

    expect(updateTask).not.toHaveBeenCalled();
    expect(texts()).toContain("Digite um título para a tarefa.");
    expect(input("DESCRIÇÃO").props.value).toBe("Quarto 304");
    expect(path()).toBe(editPath(task));
  });

  it("enquanto salva, o botão e os campos ficam indisponíveis, e o toque duplo não repete", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await type("TÍTULO", "Levar dois berços");
    let finish;
    updateTask.mockImplementation(() => new Promise((resolve) => (finish = resolve)));

    const { onPress } = button("Salvar alterações").props;
    await act(async () => {
      onPress();
      onPress();
    });

    expect(updateTask).toHaveBeenCalledTimes(1);
    expect(button("Salvando…").props.disabled).toBe(true);
    expect(button("Cancelar").props.disabled).toBe(true);
    expect(input("TÍTULO").props.editable).toBe(false);
    // TAR 36.19: o texto dos campos travados fica cinza 600.
    expect(StyleSheet.flatten(input("TÍTULO").props.style).color).toBe(colors.palette.grey[600]);
    expect(screen().findAllByType(PageHeading).every((node) => node.props.variant === "frame")).toBe(
      true,
    );
    // Sair não desfaz a mudança: a tela espera a resposta.
    await press(pressable("Voltar"));
    expect(path()).toBe(editPath(task));

    await act(async () => finish(task));
    expect(path()).toBe(detailPath(task));
  });

  it("412 volta ao detalhe atualizado, com o aviso uma vez (D4)", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await editElsewhere(task, { description: "Mudou em outro aparelho" });
    await type("TÍTULO", "Levar dois berços");

    await press(button("Salvar alterações"));

    expect(path()).toBe(detailPath(task));
    expect(texts()).toEqual(
      expect.arrayContaining(["Levar berço", "Mudou em outro aparelho", CHANGED_MESSAGE]),
    );
    expect(takeTaskRefusal(task.id)).toBe(false);

    // A edição seguinte parte da versão nova.
    await press(button("Editar"));
    await type("TÍTULO", "Levar dois berços");
    await press(button("Salvar alterações"));
    expect(texts()).toContain("Levar dois berços");
    expect(texts()).not.toContain(CHANGED_MESSAGE);
  });

  it("a renovação do token não recarrega a tarefa: salvar usa a versão lida ao abrir", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await type("TÍTULO", "Levar dois berços");
    await editElsewhere(task, { title: "Levar três berços" });
    const getTask = jest.spyOn(tasksService, "getTask");

    await renewToken(ANA);
    expect(getTask).not.toHaveBeenCalled();
    expect(input("TÍTULO").props.value).toBe("Levar dois berços");
    await press(button("Salvar alterações"));

    expect(updateTask.mock.calls[0][2]).toBe(task.version);
    expect(path()).toBe(detailPath(task));
    // A mudança da outra pessoa continua.
    expect(texts()).toEqual(expect.arrayContaining(["Levar três berços", CHANGED_MESSAGE]));
  });

  it("a releitura das permissões mantém o formulário e a versão lida ao abrir", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await type("TÍTULO", "Levar dois berços");
    await editElsewhere(task, { title: "Levar três berços" });

    const { granted } = mockPermissions;
    Object.assign(mockPermissions, { granted: [], isLoading: true });
    await rerender();
    expect(input("TÍTULO").props.value).toBe("Levar dois berços");
    Object.assign(mockPermissions, { granted, isLoading: false });
    await rerender();

    expect(path()).toBe(editPath(task));
    expect(input("TÍTULO").props.value).toBe("Levar dois berços");
    await press(button("Salvar alterações"));
    expect(updateTask.mock.calls[0][2]).toBe(task.version);
  });

  it("o 404 que chega depois de sair da edição não tira a pessoa do detalhe", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task)]);
    const answer = deferred();
    jest.spyOn(tasksService, "getTask").mockReturnValueOnce(answer.promise);
    await press(button("Editar"));

    await press(pressable("Voltar"));
    await act(async () => answer.reject(apiError(404, "TASK_NOT_FOUND")));

    expect(mockNavigation.stack).toEqual(["/tasks", detailPath(task)]);
    expect(currentTaskNotice()).toBeNull();
  });

  it("409 por tarefa concluída nesse meio-tempo volta ao detalhe com o aviso", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await tasksMock.changeTaskStatus(task.id, TASK_STATUS.DONE, task.version, contextOf(BRUNO));
    updateTask.mockRejectedValueOnce(apiError(409, "TASK_ACTION_NOT_ALLOWED"));
    await type("TÍTULO", "Levar dois berços");

    await press(button("Salvar alterações"));

    expect(texts()).toContain(CHANGED_MESSAGE);
    expect(badgeLabel()).toBe("Concluída");
    expect(button("Editar")).toBeUndefined();
  });

  it("404 ao salvar avisa e volta para a lista", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    const notFound = apiError(404, "TASK_NOT_FOUND");
    updateTask.mockRejectedValueOnce(notFound);
    jest.spyOn(tasksService, "getTask").mockRejectedValue(notFound);
    await type("TÍTULO", "Levar dois berços");

    await press(button("Salvar alterações"));

    expect(path()).toBe("/tasks");
    expect(currentTaskNotice()).toBe(UNAVAILABLE_MESSAGE);
  });

  it("offline mantém o texto, com salvar indisponível", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    isOnline.mockImplementation(async () => false);
    updateTask.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));
    await type("TÍTULO", "Levar dois berços");

    await press(button("Salvar alterações"));

    expect(path()).toBe(editPath(task));
    expect(input("TÍTULO").props.value).toBe("Levar dois berços");
    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(texts()).toContain(
      "Sem internet. Você pode continuar preenchendo. Salvar volta quando a internet voltar.",
    );
    await type("TÍTULO", "Levar três berços");
    expect(input("TÍTULO").props.value).toBe("Levar três berços");
  });

  it("erro do servidor mantém o texto e oferece tentar de novo", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    updateTask.mockRejectedValueOnce(apiError(503, "SERVICE_UNAVAILABLE"));
    await type("TÍTULO", "Levar dois berços");
    await press(button("Salvar alterações"));
    expect(input("TÍTULO").props.value).toBe("Levar dois berços");

    await press(button("Tentar novamente"));

    expect(path()).toBe(detailPath(task));
    expect(texts()).toContain("Levar dois berços");
  });

  it("colega que não pode mais receber reabre a escolha, com o aviso no campo", async () => {
    const message = "Essa pessoa não pode mais receber a tarefa. Escolha outro colega.";
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(ANA, ["/tasks", detailPath(task), editPath(task)]);
    await chooseAssignee(OTHER_ID);
    updateTask.mockRejectedValueOnce(
      apiError(400, "VALIDATION_ERROR", { field: "assigneeId", reason: "assignee_not_eligible" }),
    );

    await press(button("Salvar alterações"));

    const picker = screen().findByType(AssigneePicker);
    expect(picker.props.notice).toBe(message);
    await act(async () => picker.props.onBack());
    expect(texts()).toContain(message);
    expect(path()).toBe(editPath(task));
  });

  it("quem não pode editar volta para o detalhe", async () => {
    const task = await createTask({ title: "Levar berço", assigneeId: BRUNO.id });
    await render(BRUNO, ["/tasks", detailPath(task), editPath(task)]);

    expect(path()).toBe(detailPath(task));
    expect(button("Editar")).toBeUndefined();
  });
});
