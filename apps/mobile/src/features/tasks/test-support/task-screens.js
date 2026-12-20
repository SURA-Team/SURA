// Apoio dos testes de tela das tarefas (SPEC-036, T061 e T068, e SPEC-038): a lista, a
// criação, o detalhe, a edição, o Painel da equipe e a pessoa numa pilha de rotas, como
// no app, sobre o mock do serviço.
// Só os testes usam; fica fora de `__tests__` para o Jest não o tratar como teste.
//
// O app usa `react-test-renderer` nos testes de tela.
/* global jest */
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const mockSession = { user: null };
const mockPermissions = { granted: [], hasError: false };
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
    usePathname: () => mockNavigation.stack.at(-1) ?? "/",
    useFocusEffect: (effect) => {
      const { focused } = useContext(Route);
      useEffect(() => (focused ? effect() : undefined), [effect, focused]);
    },
  };
});
jest.mock("react-native-safe-area-context", () => ({
  ...jest.requireActual("react-native-safe-area-context"),
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("expo-crypto", () => {
  let keySequence = 0;

  return {
    randomUUID: jest.fn(() => {
      keySequence += 1;
      return `chave-da-tela-${keySequence}`;
    }),
  };
});
// O voltar do Android vale para a tela em foco, como no app (`pressHardwareBack`).
const mockBackHandlers = [];
jest.mock("@/hooks/useHardwareBack", () => (handler) => {
  const { useContext, useEffect } = require("react");
  const { focused } = useContext(mockNavigation.Route);
  useEffect(() => {
    if (!focused) return undefined;
    mockBackHandlers.push(handler);

    return () => mockBackHandlers.splice(mockBackHandlers.indexOf(handler), 1);
  }, [focused, handler]);
});
// A sessão pronta também serve ao provedor de notificações (SPEC-037, T029).
jest.mock("@/hooks/useAuth", () => () => ({
  isAuthenticated: Boolean(mockSession.user),
  accessStage: "ready",
  user: mockSession.user,
}));
jest.mock("@/hooks/useUserPermissions", () => ({
  __esModule: true,
  // O cabeçalho lê a lista de permissões (SPEC-037, T029).
  default: () => mockPermissions.granted,
  usePermissionsState: () => ({
    can: (permission) => mockPermissions.granted.includes(permission),
    isLoading: false,
    hasError: mockPermissions.hasError,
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
const mockNetworkListeners = new Set();
jest.mock("expo-network", () => ({
  addNetworkStateListener: (listener) => {
    mockNetworkListeners.add(listener);

    return { remove: () => mockNetworkListeners.delete(listener) };
  },
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput, View } = require("react-native");
const Button = require("@/components/ui/Button").default;
const TaskListItem = require("@/features/tasks/components/TaskListItem").default;
const TaskStatusBadge = require("@/features/tasks/components/TaskStatusBadge").default;
const { clearTaskNotice } = require("@/features/tasks/task-notice");
const { resetTeamAccess } = require("@/features/tasks/team/useTeamAccess");
const { ApiRequestError } = require("@/services/http/errors");
const { isOnline } = require("@/services/network/network-service");
const { PERMISSIONS } = require("@/services/permissions/permissions-service");
const tasksService = require("@/services/tasks/tasks-service");
const tasksMock = require("@/services/tasks/tasks-service.mock");
const TaskDetailScreen = require("../../../app/tasks/[id]/index").default;
const EditTaskScreen = require("../../../app/tasks/[id]/edit").default;
const MyTasksScreen = require("../../../app/tasks/index").default;
const TaskSearchScreen = require("../../../app/tasks/search").default;
const NewTaskScreen = require("../../../app/tasks/new").default;
const TeamPanelScreen = require("../../../app/tasks/team/index").default;
const TeamMemberScreen = require("../../../app/tasks/team/[userId]").default;
const TaskUnavailableScreen = require("../../../app/tasks/unavailable").default;

// As rotas fixas antes da tarefa, como no Expo Router.
const ROUTES = [
  [/^\/tasks$/, MyTasksScreen],
  [/^\/tasks\/new$/, NewTaskScreen],
  [/^\/tasks\/search$/, TaskSearchScreen],
  [/^\/tasks\/team$/, TeamPanelScreen],
  [/^\/tasks\/team\/(?<userId>[^/]+)$/, TeamMemberScreen],
  [/^\/tasks\/unavailable$/, TaskUnavailableScreen],
  [/^\/tasks\/(?<id>[^/]+)\/edit$/, EditTaskScreen],
  [/^\/tasks\/(?<id>[^/]+)$/, TaskDetailScreen],
];

/** A tela e os parâmetros de um endereço. */
function routeOf(href) {
  const [pathname, query = ""] = href.split("?");
  const [pattern, Screen] = ROUTES.find(([candidate]) => candidate.test(pathname));
  const params = Object.fromEntries(
    Object.entries(pattern.exec(pathname).groups ?? {}).map(([name, value]) => [
      name,
      decodeURIComponent(value),
    ]),
  );

  return { Screen, params: { ...Object.fromEntries(new URLSearchParams(query)), ...params } };
}

// Das fixtures do Chat: user-2, user-3 e user-6 são ativos da mesma propriedade.
const ANA = Object.freeze({ id: "user-2", roles: ["employee"] });
const BRUNO = Object.freeze({ id: "user-3", roles: ["employee"] });
const OTHER_ID = "user-6";
const contextOf = (user) => ({ userId: user.id, roles: user.roles });

const CHANGED_MESSAGE =
  "Sua mudança não foi salva: a tarefa mudou. A tela já mostra como ela está agora.";
const UNAVAILABLE_MESSAGE = "Esta tarefa não está mais disponível.";

let renderer = null;
let sequence = 0;

/** Uma tela da pilha. As de baixo continuam montadas, como no app. */
function StackScreen({ href, focused }) {
  const { Screen, params } = React.useMemo(() => routeOf(href), [href]);
  const value = React.useMemo(() => ({ params, focused }), [focused, params]);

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

function unmount() {
  act(() => renderer?.unmount());
  renderer = null;
}

/**
 * Abre a pilha de telas com a conta; a da conta anterior sai. `granted` troca as
 * permissões de `setUp`, e `wrapper` envolve a pilha, como o `NotificationsProvider`
 * do app.
 */
async function render(user, stack = ["/tasks"], { granted, wrapper = null } = {}) {
  unmount();
  mockSession.user = user;
  if (granted) mockPermissions.granted = granted;
  mockNavigation.stack = stack;
  const app = React.createElement(App);
  await act(async () => {
    renderer = create(wrapper ? React.createElement(wrapper, null, app) : app);
  });
}

function setUp() {
  tasksMock.resetTasksMock();
  // A entrada do Painel da equipe no menu guarda a última resposta de cada pessoa.
  resetTeamAccess();
  sequence = 0;
  mockPermissions.granted = [
    PERMISSIONS.TASKS_READ,
    PERMISSIONS.TASKS_CREATE,
    PERMISSIONS.TASKS_UPDATE,
  ];
  mockPermissions.hasError = false;
  isOnline.mockImplementation(async () => true);
}

/** A leitura das permissões falha nas telas abertas a partir daqui. */
function failPermissions() {
  mockPermissions.hasError = true;
}

function tearDown() {
  unmount();
  act(() => clearTaskNotice());
  jest.restoreAllMocks();
}

function createTask(input, author = ANA) {
  sequence += 1;

  return tasksService.createTask(input, `chave-${sequence}`, contextOf(author));
}

/** Edita fora da tela, como em outro aparelho de quem criou. */
const editElsewhere = (task, changes) =>
  tasksMock.updateTask(task.id, changes, task.version, contextOf(ANA));

function goOffline() {
  isOnline.mockImplementation(async () => false);
}

/** A rede do aparelho cai ou volta com a tela aberta. */
async function changeNetwork(isConnected) {
  isOnline.mockImplementation(async () => isConnected);
  await act(async () => {
    mockNetworkListeners.forEach((listener) => listener({ isConnected }));
  });
}

const apiError = (status, code, details) =>
  new ApiRequestError("Falha.", { status, code, details });

const screen = () => renderer.root.findAllByType(StackScreen).at(-1);
/** A árvore inteira, com o que o `wrapper` de `render` acrescenta. */
const root = () => renderer.root;
const path = () => mockNavigation.stack.at(-1);
const detailPath = (task) => `/tasks/${task.id}`;
const texts = () =>
  screen()
    .findAllByType(Text)
    .map((node) => node.props.children)
    .filter((value) => typeof value === "string");
const badgeLabels = () =>
  screen()
    .findAllByType(TaskStatusBadge)
    .map((node) => node.findByType(Text).props.children);
const badgeLabel = () => badgeLabels()[0];
const items = () => screen().findAllByType(TaskListItem);
const titles = () => items().map((node) => node.props.item.title);
const pressable = (label) =>
  screen().findAll(
    (node) => Boolean(node.props.onPress) && node.props.accessibilityLabel?.startsWith(label),
  )[0];
const buttons = () => screen().findAllByType(Button);
const button = (label) => buttons().find((node) => node.props.label === label);
const input = (label) =>
  screen()
    .findAllByType(TextInput)
    .find((node) => node.props.accessibilityLabel === label);

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
}

/** O botão voltar do Android, na tela em foco. */
async function pressHardwareBack() {
  await act(async () => {
    mockBackHandlers.at(-1)?.();
  });
}

async function type(label, value) {
  await act(async () => input(label).props.onChangeText(value));
}

module.exports = {
  act,
  ANA,
  apiError,
  badgeLabel,
  badgeLabels,
  BRUNO,
  button,
  buttons,
  changeNetwork,
  CHANGED_MESSAGE,
  contextOf,
  createTask,
  detailPath,
  editElsewhere,
  failPermissions,
  goOffline,
  input,
  items,
  OTHER_ID,
  path,
  press,
  pressable,
  pressHardwareBack,
  render,
  root,
  screen,
  setUp,
  tasksMock,
  tasksService,
  tearDown,
  texts,
  titles,
  type,
  UNAVAILABLE_MESSAGE,
};
