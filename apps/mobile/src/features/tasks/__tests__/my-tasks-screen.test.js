// Tela Minhas tarefas sobre o mock (SPEC-036, T032): as três abas, pedidas só ao
// abrir (cenário 1.1, D16); os grupos na ordem do servidor (1.2); a atrasada
// (1.3); a pessoa de cada aba (1.4); Concluídas recolhido (1.5); a aba vazia
// (1.7); sem permissão de criar ou de ver; a volta da criação; o erro, a falta de
// conexão e a página seguinte.
//
// O app usa `react-test-renderer` nos testes de tela.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockPermissions = { granted: [], isLoading: false, hasError: false, reload: jest.fn() };
const mockFocus = { effects: new Set() };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");

  return {
    router: { back: jest.fn(), push: jest.fn(), replace: jest.fn(), canGoBack: () => false },
    // Guarda os efeitos da tela montada para o teste simular a volta a ela. A tela
    // tem mais de um: o da lista e o das novidades (SPEC-037).
    useFocusEffect: (effect) => {
      useEffect(() => {
        mockFocus.effects.add(effect);
        return () => mockFocus.effects.delete(effect);
      }, [effect]);
      useEffect(effect, [effect]);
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
// O controle usa Reanimated e gestos, que não rodam no Jest: aqui, só as abas.
jest.mock("@/components/ui/SegmentedControl", () => {
  const { createElement } = require("react");
  const { Pressable, Text } = require("react-native");

  return {
    __esModule: true,
    SEGMENTED_CONTROL_APPEARANCES: { SOFT: "soft" },
    default: ({ options, value, onChange }) =>
      options.map((option) =>
        createElement(
          Pressable,
          {
            accessibilityLabel: option.label,
            accessibilityRole: "tab",
            accessibilityState: { selected: option.value === value },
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
const { SectionList, StyleSheet, Text, TextInput } = require("react-native");
const Button = require("@/components/ui/Button").default;
const Icon = require("@/components/ui/Icon").default;
const StateCard = require("@/components/ui/StateCard").default;
const { OfflineBanner } = require("@/features/chat/components/ChatParts");
const TaskListItem = require("@/features/tasks/components/TaskListItem").default;
const TaskListSkeleton = require("@/features/tasks/components/TaskListSkeleton").default;
const { ApiRequestError } = require("@/services/http/errors");
const { isOnline } = require("@/services/network/network-service");
const { PERMISSIONS } = require("@/services/permissions/permissions-service");
const tasksService = require("@/services/tasks/tasks-service");
const { resetTasksMock } = require("@/services/tasks/tasks-service.mock");
const { colors } = require("@/theme");
const MyTasksScreen = require("../../../app/tasks/index").default;

const { TASK_STATUS } = tasksService;

// Das fixtures do Chat: user-2, user-3 e user-6 são ativos da mesma propriedade.
const ANA = Object.freeze({ id: "user-2", roles: ["employee"] });
const BRUNO = Object.freeze({ id: "user-3", roles: ["employee"] });
const contextOf = (user) => ({ userId: user.id, roles: user.roles });

const YESTERDAY = dateAfter(-1);
const TOMORROW = dateAfter(1);

let renderer;
let listMyTasks;
let sequence;

function dateAfter(days) {
  const date = new Date();
  date.setDate(date.getDate() + days);
  const pad = (number) => String(number).padStart(2, "0");

  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** Cria a tarefa de `author`; sem `assigneeId`, um lembrete. */
function createTask(input, author = ANA) {
  sequence += 1;

  return tasksService.createTask(input, `chave-${sequence}`, contextOf(author));
}

async function completeTask(input, author = ANA) {
  const task = await createTask(input, author);

  return tasksService.changeTaskStatus(task.id, TASK_STATUS.DONE, 1, contextOf(author));
}

async function render(user = ANA) {
  mockSession.user = user;
  await act(async () => {
    renderer = create(React.createElement(MyTasksScreen));
  });
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .map((node) => node.props.children)
    .filter((value) => typeof value === "string");
const items = () => renderer.root.findAllByType(TaskListItem);
const titles = () => items().map((node) => node.props.item.title);
const button = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);
const pressable = (label) =>
  renderer.root.findAll(
    (node) => Boolean(node.props.onPress) && node.props.accessibilityLabel?.startsWith(label),
  )[0];
const requests = () => listMyTasks.mock.calls.map(([params]) => params);

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
}

async function openTab(label) {
  await press(pressable(label));
}

async function focusAgain() {
  await act(async () => {
    for (const effect of [...mockFocus.effects]) effect();
  });
}

async function reachEnd() {
  await act(async () => {
    renderer.root.findByType(SectionList).props.onEndReached?.({ distanceFromEnd: 0 });
  });
}

const networkError = () => new ApiRequestError("Sem conexão.", { status: 0, code: "NETWORK_ERROR" });
const serverError = () =>
  new ApiRequestError("Indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" });

beforeEach(() => {
  resetTasksMock();
  sequence = 0;
  listMyTasks = jest.spyOn(tasksService, "listMyTasks");
  Object.assign(mockPermissions, {
    granted: [PERMISSIONS.TASKS_READ, PERMISSIONS.TASKS_CREATE, PERMISSIONS.TASKS_UPDATE],
    isLoading: false,
    hasError: false,
  });
  mockPermissions.reload.mockClear();
  isOnline.mockImplementation(async () => true);
  router.push.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

describe("abas e grupos", () => {
  it("(cenários 1.1 e 1.4) abre em Recebidas e pede cada aba só ao abrir", async () => {
    await createTask({ title: "Meu lembrete" });
    const sent = await createTask({ title: "Pedido ao Bruno", assigneeId: BRUNO.id });
    await createTask({ title: "Pedido à Ana", assigneeId: ANA.id }, BRUNO);
    const people = await tasksService.getTask(sent.id, contextOf(ANA));

    await render();
    expect(titles()).toEqual(["Pedido à Ana"]);
    expect(texts()).toContain(`De ${people.assignee.name}`);
    expect(requests()).toEqual([{ box: "received", section: "open", page: 1 }]);

    await openTab("Lembretes");
    expect(titles()).toEqual(["Meu lembrete"]);

    await openTab("Enviadas");
    expect(titles()).toEqual(["Pedido ao Bruno"]);
    expect(texts()).toContain(`Para ${people.assignee.name}`);

    // A aba já aberta não é pedida de novo.
    await openTab("Recebidas");
    expect(titles()).toEqual(["Pedido à Ana"]);
    expect(requests().map((params) => params.box)).toEqual(["received", "reminders", "sent"]);
  });

  it("(cenários 1.2 e 1.3) agrupa por prazo com as contagens, e a atrasada tem o sinal", async () => {
    await createTask({ title: "Sem prazo" });
    await createTask({ title: "Amanhã", dueDate: TOMORROW });
    await createTask({ title: "Ontem", dueDate: YESTERDAY, dueTime: "18:00" });

    await render();
    await openTab("Lembretes");

    expect(titles()).toEqual(["Ontem", "Amanhã", "Sem prazo"]);
    const headings = texts().filter((text) => /^[A-ZÓ ]+ · \d+$/.test(text));
    expect(headings).toEqual(["ATRASADAS · 1", "PRÓXIMAS · 1", "SEM PRAZO · 1"]);
    expect(texts()).toContain("Atrasada · ontem, 18:00");
  });

  it("(cenário 1.5) Concluídas começa recolhido e só pede a seção ao abrir", async () => {
    await createTask({ title: "Aberta" });
    await completeTask({ title: "Feita" });

    await render();
    await openTab("Lembretes");
    expect(titles()).toEqual(["Aberta"]);
    expect(texts()).toContain("Concluídas · 1");
    expect(requests().some((params) => params.section === "completed")).toBe(false);

    await press(pressable("Concluídas · 1"));
    expect(titles()).toEqual(["Aberta", "Feita"]);
    expect(texts()).toContain("CONCLUÍDAS · ÚLTIMOS 30 DIAS");
    expect(requests().at(-1)).toEqual({ box: "reminders", section: "completed", page: 1 });

    // TAR 36.04: o cabeçalho inteiro, de 44, é a área de toque de "Recolher".
    const collapse = pressable("Recolher concluídas");
    const collapseTexts = collapse.findAllByType(Text).map((node) => node.props.children);
    expect(collapseTexts).toEqual(["CONCLUÍDAS · ÚLTIMOS 30 DIAS", "Recolher"]);
    expect(collapse.props.accessibilityRole).toBe("button");
    expect(StyleSheet.flatten(collapse.props.style({ pressed: false })).minHeight).toBe(44);
    await press(collapse);
    expect(titles()).toEqual(["Aberta"]);
  });

  it("as concluídas com uma aberta que a lista não tem recarregam as abertas, uma vez", async () => {
    const task = await completeTask({ title: "Feita" });
    await render();
    await openTab("Lembretes");
    // Reaberta noutro aparelho: a resposta das concluídas vem vazia, com uma aberta.
    await tasksService.changeTaskStatus(task.id, TASK_STATUS.TODO, 2, contextOf(ANA));
    listMyTasks.mockClear();

    await press(pressable("Concluídas · 1"));

    expect(titles()).toEqual(["Feita"]);
    expect(renderer.root.findAllByType(TaskListSkeleton)).toHaveLength(0);
    expect(requests().map((params) => params.section)).toEqual(["completed", "open"]);
  });

  it("contagens que nunca batem com as abertas não entram em laço", async () => {
    await completeTask({ title: "Feita" });
    const { listMyTasks: list } = jest.requireActual("@/services/tasks/tasks-service.mock");
    listMyTasks.mockImplementation(async (params, context) => {
      const result = await list(params, context);

      return { ...result, counts: { ...result.counts, today: 1 } };
    });
    await render();
    await openTab("Lembretes");
    listMyTasks.mockClear();

    await press(pressable("Concluídas · 1"));

    expect(requests().map((params) => params.section)).toEqual(["completed", "open"]);
  });

  it("só com concluídas, mostra o grupo recolhido e não o vazio", async () => {
    await completeTask({ title: "Feita" });

    await render();
    await openTab("Lembretes");

    expect(texts()).toContain("Concluídas · 1");
    expect(renderer.root.findAllByType(StateCard)).toHaveLength(0);
    expect(button("Nova tarefa")).toBeDefined();
  });

  it("o toque no item abre o detalhe, e não há campo de busca", async () => {
    const task = await createTask({ title: "Pedido", assigneeId: ANA.id }, BRUNO);

    await render();
    await press(pressable("Pedido"));

    expect(router.push).toHaveBeenCalledWith(`/tasks/${task.id}`);
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);
  });
});

describe("criação", () => {
  it.each([
    ["Lembretes", "Nenhum lembrete por aqui", "Criar lembrete"],
    ["Recebidas", "Nada recebido por enquanto", "Criar tarefa"],
    ["Enviadas", "Nada enviado por enquanto", "Criar tarefa"],
  ])("(cenário 1.7) %s vazia convida a criar", async (tab, title, action) => {
    await render();
    await openTab(tab);

    expect(renderer.root.findByType(StateCard).props.title).toBe(title);
    expect(button("Nova tarefa")).toBeUndefined();
    await press(button(action));
    expect(router.push).toHaveBeenCalledWith("/tasks/new");
  });

  it("sem tasks.tasks.create, não há nenhuma opção de criar", async () => {
    mockPermissions.granted = [PERMISSIONS.TASKS_READ];
    await createTask({ title: "Pedido", assigneeId: ANA.id }, BRUNO);

    await render();
    expect(button("Nova tarefa")).toBeUndefined();

    await openTab("Lembretes");
    expect(renderer.root.findByType(StateCard).props.title).toBe("Nenhum lembrete por aqui");
    expect(renderer.root.findAllByType(Button)).toHaveLength(0);
  });

  it("na volta da criação, recarrega a aba aberta e mostra o item novo", async () => {
    await createTask({ title: "Primeiro" });
    await render();
    await openTab("Lembretes");
    await press(button("Nova tarefa"));
    expect(router.push).toHaveBeenCalledWith("/tasks/new");

    await createTask({ title: "Segundo" });
    listMyTasks.mockClear();
    await focusAgain();

    expect(titles()).toEqual(["Primeiro", "Segundo"]);
    // Recebidas, já carregada, só é pedida de novo quando for aberta.
    expect(requests()).toEqual([{ box: "reminders", section: "open", page: 1 }]);
    await openTab("Recebidas");
    expect(requests().at(-1).box).toBe("received");
  });
});

describe("estados", () => {
  it("mostra o esqueleto enquanto a aba carrega", async () => {
    listMyTasks.mockImplementation(() => new Promise(() => {}));
    await render();

    expect(renderer.root.findAllByType(TaskListSkeleton)).toHaveLength(1);
    expect(texts()).toContain("Carregando suas tarefas…");
    // TAR 36.05: a legenda em 13/19, cinza 500.
    const caption = renderer.root
      .findAllByType(Text)
      .find((node) => node.props.children === "Carregando suas tarefas…");
    expect(StyleSheet.flatten(caption.props.style)).toMatchObject({
      fontSize: 13,
      lineHeight: 19,
      color: colors.palette.grey[500],
    });
    expect(button("Nova tarefa")).toBeUndefined();
  });

  it("o erro oferece nova tentativa, sem repetir sozinho", async () => {
    await createTask({ title: "Pedido", assigneeId: ANA.id }, BRUNO);
    listMyTasks.mockRejectedValueOnce(serverError());

    await render();
    expect(renderer.root.findByType(StateCard).props.title).toBe(
      "Não foi possível carregar suas tarefas",
    );
    expect(listMyTasks).toHaveBeenCalledTimes(1);

    await press(button("Tentar novamente"));
    expect(titles()).toEqual(["Pedido"]);
  });

  it("a falha ao recarregar mantém os itens e oferece nova tentativa", async () => {
    await createTask({ title: "Pedido", assigneeId: ANA.id }, BRUNO);
    await render();
    listMyTasks.mockRejectedValueOnce(serverError());
    await focusAgain();

    expect(titles()).toEqual(["Pedido"]);
    expect(texts()).toContain("Não foi possível atualizar suas tarefas.");

    await press(button("Tentar novamente"));
    expect(texts()).not.toContain("Não foi possível atualizar suas tarefas.");
  });

  it("sem conexão, mantém os itens com o aviso, e criar fica indisponível", async () => {
    await createTask({ title: "Pedido", assigneeId: ANA.id }, BRUNO);
    await render();
    expect(renderer.root.findAllByType(OfflineBanner)).toHaveLength(0);

    isOnline.mockImplementation(async () => false);
    listMyTasks.mockRejectedValueOnce(networkError());
    await focusAgain();

    expect(titles()).toEqual(["Pedido"]);
    expect(items()[0].props.isOffline).toBe(true);
    expect(renderer.root.findAllByType(OfflineBanner)).toHaveLength(1);
    // TAR 36.09: o ícone da faixa é branco, e o botão fica cinza, sem esmaecer.
    expect(renderer.root.findByType(OfflineBanner).findByType(Icon).props).toMatchObject({
      color: colors.text.onBrand,
      name: "wifi-off",
    });
    // A faixa usa o recuo, o espaço e o texto das tarefas, não o padrão do Chat.
    expect(StyleSheet.flatten(renderer.root.findByType(OfflineBanner).props.style)).toMatchObject({
      alignItems: "flex-start",
      gap: 10,
      paddingHorizontal: 14,
    });
    expect(StyleSheet.flatten(renderer.root.findByType(OfflineBanner).props.textStyle)).toMatchObject(
      { fontSize: 13, lineHeight: 19 },
    );
    expect(button("Nova tarefa").props.disabled).toBe(true);
    expect(StyleSheet.flatten(button("Nova tarefa").props.style)).toMatchObject({
      backgroundColor: colors.palette.grey[200],
      opacity: 1,
    });
  });

  it("sem tasks.tasks.read, mostra o acesso negado e não pede a lista", async () => {
    mockPermissions.granted = [];
    await render();

    expect(renderer.root.findByType(StateCard).props.title).toBe("Você não pode ver tarefas");
    expect(listMyTasks).not.toHaveBeenCalled();
  });

  it("o 403 do servidor mostra o mesmo acesso negado", async () => {
    listMyTasks.mockRejectedValueOnce(
      new ApiRequestError("Sem permissão.", { status: 403, code: "FORBIDDEN" }),
    );
    await render();

    expect(renderer.root.findByType(StateCard).props.title).toBe("Você não pode ver tarefas");
    expect(button("Nova tarefa")).toBeUndefined();
  });

  it("a falha das permissões oferece nova tentativa", async () => {
    mockPermissions.hasError = true;
    await render();

    await press(button("Tentar novamente"));
    expect(mockPermissions.reload).toHaveBeenCalled();
    expect(listMyTasks).not.toHaveBeenCalled();
  });
});

describe("páginas", () => {
  /** Serve a lista em páginas de 2 itens, sem criar 50 tarefas. */
  function serveSmallPages() {
    const { listMyTasks: list } = jest.requireActual("@/services/tasks/tasks-service.mock");
    listMyTasks.mockImplementation((params, context) => list({ ...params, pageSize: 2 }, context));
  }

  it("ao rolar, junta a página seguinte, e Concluídas só aparece no fim", async () => {
    for (const title of ["A", "B", "C"]) await createTask({ title });
    await completeTask({ title: "Feita" });
    serveSmallPages();

    await render();
    await openTab("Lembretes");
    expect(titles()).toEqual(["A", "B"]);
    expect(texts()).toContain("SEM PRAZO · 3");
    expect(texts()).not.toContain("Concluídas · 1");

    await reachEnd();
    expect(titles()).toEqual(["A", "B", "C"]);
    expect(texts()).toContain("Concluídas · 1");

    // Sem página seguinte, não há novo pedido.
    listMyTasks.mockClear();
    await reachEnd();
    expect(listMyTasks).not.toHaveBeenCalled();
  });

  /** Segura a próxima resposta da lista; devolve a função que a entrega. */
  function holdNextPage() {
    const serve = listMyTasks.getMockImplementation();
    let release;
    const gate = new Promise((resolve) => (release = resolve));
    listMyTasks.mockImplementationOnce(async (...args) => {
      await gate;
      return serve(...args);
    });

    return () => act(async () => release());
  }

  it("a página pedida durante a recarga é buscada quando ela termina", async () => {
    for (const title of ["A", "B", "C"]) await createTask({ title });
    serveSmallPages();
    await render();
    await openTab("Lembretes");
    const release = holdNextPage();
    listMyTasks.mockClear();

    await focusAgain();
    await reachEnd();
    expect(requests().map((params) => params.page)).toEqual([1]);
    await release();

    expect(titles()).toEqual(["A", "B", "C"]);
    expect(requests().map((params) => params.page)).toEqual([1, 2]);
  });

  it("a página em curso quando a recarga começa é pedida de novo depois dela", async () => {
    for (const title of ["A", "B", "C"]) await createTask({ title });
    serveSmallPages();
    await render();
    await openTab("Lembretes");
    const release = holdNextPage();

    await reachEnd();
    await focusAgain();
    await release();

    expect(titles()).toEqual(["A", "B", "C"]);
  });

  it("com falha na recarga, a página pedida espera a nova tentativa", async () => {
    for (const title of ["A", "B", "C"]) await createTask({ title });
    serveSmallPages();
    await render();
    await openTab("Lembretes");
    let fail;
    listMyTasks.mockImplementationOnce(() => new Promise((_, reject) => (fail = reject)));

    await focusAgain();
    await reachEnd();
    listMyTasks.mockClear();
    await act(async () => fail(serverError()));
    expect(listMyTasks).not.toHaveBeenCalled();

    await press(button("Tentar novamente"));
    expect(titles()).toEqual(["A", "B", "C"]);
  });

  it("a falha da página seguinte não se repete ao rolar, só ao tentar de novo", async () => {
    for (const title of ["A", "B", "C"]) await createTask({ title });
    serveSmallPages();
    await render();
    await openTab("Lembretes");

    listMyTasks.mockRejectedValueOnce(serverError());
    await reachEnd();
    expect(texts()).toContain("Não foi possível carregar mais tarefas.");

    listMyTasks.mockClear();
    await reachEnd();
    expect(listMyTasks).not.toHaveBeenCalled();

    await press(button("Tentar novamente"));
    expect(titles()).toEqual(["A", "B", "C"]);
  });
});
