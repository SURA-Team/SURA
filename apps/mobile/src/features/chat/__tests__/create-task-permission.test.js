// Criar tarefa sem permissão (SPEC-030, T070; cenário 5.4; CHAT 30.19): sem
// `tasks.tasks.create`, a ação "Criar tarefa" não aparece e o /tarefa mostra o
// aviso "Você não pode criar tarefas aqui"; o 403 do servidor ao salvar mostra o
// mesmo aviso sobre o formulário, e "Entendi" volta para a conversa.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(30000);

const mockSession = { user: null };
const mockParams = {};
const mockPermissions = { canCreateTask: false };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => true },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "chave-chat-030") }));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/services/network/network-service", () => ({ isOnline: jest.fn(async () => true) }));
jest.mock("@/hooks/useUserPermissions", () => {
  const actual = jest.requireActual("@/hooks/useUserPermissions");
  return {
    ...actual,
    usePermissionsState: () => ({
      can: (permission) => permission !== "tasks.tasks.create" || mockPermissions.canCreateTask,
      isLoading: false,
      hasError: false,
      reload: () => {},
    }),
  };
});

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const Composer = require("@/features/chat/components/Composer").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const chat = require("@/services/chat/chat-service.mock");
const taskNotices = require("@/services/chat/task-notices-service");
const tasksService = require("@/services/tasks/tasks-service");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const NewTaskScreen = require("../../../app/tasks/new").default;

const account = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: account.id, roles: [...account.roles] });
const ADMIN_CONTEXT = Object.freeze({ roles: ADMIN.roles, userId: ADMIN.id });
const FORBIDDEN_TITLE = "Você não pode criar tarefas aqui";
const FORBIDDEN_TEXT = "Você não tem permissão para criar tarefas nesta lista. Fale com o seu gestor.";

let renderer;

async function renderScreen(Screen, params) {
  mockSession.user = ADMIN;
  Object.keys(mockParams).forEach((key) => delete mockParams[key]);
  Object.assign(mockParams, params);
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

const forbiddenModal = () =>
  renderer.root.findAllByType(AppModal).find((node) => node.props.title === FORBIDDEN_TITLE);

beforeEach(() => {
  chat.resetChatMock();
  jest.clearAllMocks();
  mockPermissions.canCreateTask = false;
});

afterEach(() => {
  act(() => renderer?.unmount());
  jest.restoreAllMocks();
});

it("(cenário 5.4) sem a permissão, a ação não aparece", async () => {
  const message = await chat.sendMessage(
    IDS.group,
    { clientMessageId: "00000000-0000-4000-9030-000000000001", body: "Confere o 304?" },
    ADMIN_CONTEXT,
  );
  await renderScreen(ConversationScreen, { id: IDS.group });

  act(() => renderer.root.findByType(MessageArea).props.onLongPressMessage(message));
  const ids = renderer.root
    .findByType(MessageActions)
    .props.sections.flatMap((section) => section.items)
    .map((item) => item.id);

  expect(ids).toContain("quote");
  expect(ids).not.toContain("create-task");
});

it("com a permissão, a ação aparece", async () => {
  mockPermissions.canCreateTask = true;
  const message = await chat.sendMessage(
    IDS.group,
    { clientMessageId: "00000000-0000-4000-9030-000000000002", body: "Confere o 304?" },
    ADMIN_CONTEXT,
  );
  await renderScreen(ConversationScreen, { id: IDS.group });

  act(() => renderer.root.findByType(MessageArea).props.onLongPressMessage(message));
  const ids = renderer.root
    .findByType(MessageActions)
    .props.sections.flatMap((section) => section.items)
    .map((item) => item.id);

  expect(ids).toContain("create-task");
});

it("(cenário 5.4; CHAT 30.19) sem a permissão, o /tarefa mostra o aviso e não abre a criação", async () => {
  await renderScreen(ConversationScreen, { id: IDS.group });
  expect(forbiddenModal().props.visible).toBe(false);

  await act(async () => {
    renderer.root.findByType(Composer).props.command.onTask("Repor itens");
  });

  expect(router.push).not.toHaveBeenCalled();
  expect(forbiddenModal().props).toMatchObject({ visible: true, description: FORBIDDEN_TEXT });
  expect(forbiddenModal().props.primaryAction.label).toBe("Entendi");
});

it("(cenário 5.4; CHAT 30.19) o 403 ao salvar mostra o aviso sobre o formulário, sem aviso na conversa", async () => {
  mockPermissions.canCreateTask = true;
  jest
    .spyOn(tasksService, "createTask")
    .mockRejectedValue(new ApiRequestError("Sem permissão.", { status: 403, code: "FORBIDDEN" }));
  const publish = jest.spyOn(taskNotices, "publishTaskNotice");
  await renderScreen(NewTaskScreen, { text: "Repor itens", conversationId: IDS.group });

  await act(async () => {
    await renderer.root
      .find((node) => node.type === Button && node.props.label === "Criar lembrete")
      .props.onPress();
  });

  expect(forbiddenModal().props.visible).toBe(true);
  expect(publish).not.toHaveBeenCalled();
  // O formulário continua atrás do aviso; "Entendi" volta para a conversa.
  act(() => forbiddenModal().props.onRequestClose());
  expect(router.back).toHaveBeenCalledTimes(1);
});
