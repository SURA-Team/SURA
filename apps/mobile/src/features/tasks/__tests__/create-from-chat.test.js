// Tela "Nova tarefa" aberta a partir do Chat (SPEC-035, T084; história 3,
// frame 35.15): a rota com o texto e a origem preenche título e descrição e
// mostra a origem, que pode ser editada antes de salvar (cenário 3.1); salvar
// envia `source`, mostra o aviso e volta para a conversa (3.4); cancelar não
// cria nada (3.8). O texto longo vai cortado ao título (3.3).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockRoute = { params: {} };

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), replace: jest.fn(), canGoBack: () => true },
  useLocalSearchParams: () => mockRoute.params,
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "chave-chat") }));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/hooks/useUserPermissions", () => ({
  usePermissionsState: () => ({
    can: () => true,
    isLoading: false,
    hasError: false,
    reload: jest.fn(),
  }),
}));
jest.mock("@/services/network/network-service", () => ({
  isOnline: jest.fn(async () => true),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text } = require("react-native");
const Button = require("@/components/ui/Button").default;
const TextField = require("@/components/ui/TextField").default;
const TaskSourceLink = require("@/features/tasks/components/TaskSourceLink").default;
const { clearTaskNotice, currentTaskNotice } = require("@/features/tasks/task-notice");
const { TASK_TITLE_MAX_LENGTH } = require("@/features/tasks/task-form-model");
const tasksService = require("@/services/tasks/tasks-service");
const { resetTasksMock } = require("@/services/tasks/tasks-service.mock");
const NewTaskScreen = require("../../../app/tasks/new").default;

const ANA = Object.freeze({ id: "user-2", name: "Ana Souza", roles: ["employee"] });
const MESSAGE = "Pessoal, o hóspede do 304 pediu late checkout até as 14h.";
const SOURCE = Object.freeze({ type: "chatMessage", conversationId: "conv-7", messageId: "msg-42" });

let renderer;

async function render(params) {
  mockSession.user = ANA;
  mockRoute.params = params;
  await act(async () => {
    renderer = create(React.createElement(NewTaskScreen));
  });
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .map((node) => node.props.children)
    .flat()
    .filter((value) => typeof value === "string");

const field = (label) => renderer.root.find((node) => node.type === TextField && node.props.label === label);
const button = (label) => renderer.root.find((node) => node.type === Button && node.props.label === label);
const sourceCards = () =>
  renderer.root.findAll((node) => node.type === TaskSourceLink && node.props.source != null);

async function press(label) {
  await act(async () => {
    await button(label).props.onPress();
  });
}

const chatParams = (text = MESSAGE) => ({
  text,
  conversationId: SOURCE.conversationId,
  messageId: SOURCE.messageId,
});

beforeEach(() => {
  jest.restoreAllMocks();
  resetTasksMock();
  clearTaskNotice();
  router.back.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
});

it("(cenário 3.1) abre com título, descrição e a origem visível", async () => {
  await render(chatParams());

  expect(field("TÍTULO").props.value).toBe(MESSAGE);
  expect(field("DESCRIÇÃO").props.value).toBe(MESSAGE);
  expect(field("TÍTULO").props.hint).toBe("Começo da mensagem. Ajuste se quiser.");
  expect(sourceCards()).toHaveLength(1);
  expect(texts()).toEqual(
    expect.arrayContaining(["A partir de uma mensagem do Chat.", "Mensagem de origem", "Mensagem do Chat"]),
  );
});

it("(cenários 3.1 e 3.4) o texto pode ser mudado; salvar envia a origem, avisa e volta", async () => {
  const spy = jest.spyOn(tasksService, "createTask");
  await render(chatParams());

  await act(async () => {
    field("TÍTULO").props.onChangeText("Late checkout do 304");
  });
  await press("Criar lembrete");

  expect(spy).toHaveBeenCalledWith(
    { title: "Late checkout do 304", description: MESSAGE, source: SOURCE },
    "chave-chat",
    { roles: ANA.roles, userId: ANA.id },
  );
  await expect(spy.mock.results[0].value).resolves.toMatchObject({ source: SOURCE });
  // SPEC-030 (CHAT 30.17): aberta do Chat, a confirmação traz o título da tarefa.
  expect(currentTaskNotice()).toBe("Tarefa “Late checkout do 304” criada.");
  // Volta para a tela de onde a criação foi aberta: a conversa (DEC-034 q2).
  expect(router.back).toHaveBeenCalledTimes(1);
});

it("(cenário 3.3) texto longo vai cortado ao título e inteiro à descrição", async () => {
  const long = `${MESSAGE}\n${"Mais detalhes do pedido. ".repeat(15)}`;
  await render(chatParams(long));

  const title = field("TÍTULO").props.value;
  expect(title.length).toBeLessThanOrEqual(TASK_TITLE_MAX_LENGTH);
  expect(title).not.toMatch(/\n/);
  expect(long.startsWith(title.slice(0, MESSAGE.length))).toBe(true);
  expect(field("DESCRIÇÃO").props.value).toBe(long);
});

it("(cenário 3.8) cancelar não cria a tarefa", async () => {
  const spy = jest.spyOn(tasksService, "createTask");
  await render(chatParams());

  await act(async () => {
    renderer.root
      .findAll((node) => typeof node.props?.onPress === "function" && node.props.label === "Cancelar")[0]
      .props.onPress();
  });

  expect(spy).not.toHaveBeenCalled();
  expect(currentTaskNotice()).toBeNull();
  expect(router.back).toHaveBeenCalledTimes(1);
});

it("sem os identificadores da mensagem, abre sem origem", async () => {
  await render({ text: MESSAGE, conversationId: SOURCE.conversationId });

  expect(field("TÍTULO").props.value).toBe(MESSAGE);
  expect(sourceCards()).toHaveLength(0);
  expect(texts()).toEqual(expect.arrayContaining(["Anote algo para você ou peça a um colega."]));
});

it("aberta sem parâmetros, continua o formulário vazio", async () => {
  await render({});

  expect(field("TÍTULO").props.value).toBe("");
  expect(field("TÍTULO").props.hint).toBeUndefined();
  expect(sourceCards()).toHaveLength(0);
});
