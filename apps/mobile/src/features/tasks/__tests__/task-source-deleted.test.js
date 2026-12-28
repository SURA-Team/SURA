// Origem da tarefa no detalhe (SPEC-030, T072 e T080; cenários 5.3 e 5.6; TAR 35.17
// a 35.19): a mensagem que existe abre a conversa nela; quem não participa vê só
// "Mensagem do Chat", sem link; apagada ou removida pela moderação, o selo e "O
// texto copiado na criação continua nesta tarefa.", e a tarefa continua.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const mockSession = { user: null };

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => true },
  useLocalSearchParams: () => ({}),
}));
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const { router } = require("expo-router");
const TaskSourceLink = require("@/features/tasks/components/TaskSourceLink").default;
const chat = require("@/services/chat/chat-service.mock");
const taskNotices = require("@/services/chat/task-notices-service");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const account = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: account.id, roles: [...account.roles] });
const ADMIN_CONTEXT = Object.freeze({ roles: ADMIN.roles, userId: ADMIN.id });
const KEPT = "O texto copiado na criação continua nesta tarefa.";

let renderer;

async function renderSource(source) {
  mockSession.user = ADMIN;
  await act(async () => {
    renderer = create(React.createElement(TaskSourceLink, { isInline: true, source }));
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

// O "Mensagem do Chat" que abre a conversa.
const links = () =>
  renderer.root.findAll(
    (node) => node.props.accessibilityRole === "link" && typeof node.props.onPress === "function",
    { deep: false },
  );
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

async function sentMessage() {
  return chat.sendMessage(
    IDS.group,
    { clientMessageId: "00000000-0000-4000-9030-000000000072", body: "Liberar late checkout do 304" },
    ADMIN_CONTEXT,
  );
}

const sourceOf = (message) => ({
  type: "chatMessage",
  conversationId: message.conversationId,
  messageId: message.id,
});

beforeEach(() => {
  chat.resetChatMock();
  jest.clearAllMocks();
});

afterEach(() => {
  act(() => renderer?.unmount());
  jest.restoreAllMocks();
});

it("(cenário 5.3) a mensagem que existe abre a conversa nela", async () => {
  const message = await sentMessage();
  await renderSource(sourceOf(message));

  expect(texts()).toEqual(["Mensagem do Chat"]);
  const [link] = links();
  expect(link).toBeDefined();
  act(() => link.props.onPress());
  expect(router.push).toHaveBeenCalledWith({
    pathname: "/chat/[id]",
    params: { id: IDS.group, open: "message", seq: String(message.seq) },
  });
});

it("(cenário 5.3; TAR 35.17) quem não participa vê só o texto, sem link nem conteúdo", async () => {
  await renderSource({ type: "chatMessage", conversationId: "conversa-de-outros", messageId: "msg-1" });

  expect(texts()).toEqual(["Mensagem do Chat", "Você não participa desta conversa."]);
  expect(links()).toHaveLength(0);
});

it("(cenário 5.6; TAR 35.18) a mensagem apagada mostra o aviso, e a tarefa continua", async () => {
  const message = await sentMessage();
  await chat.deleteMessage(message.conversationId, message.id, ADMIN_CONTEXT);
  await renderSource(sourceOf(message));

  expect(texts()).toEqual(["Mensagem apagada", KEPT]);
  expect(links()).toHaveLength(0);
});

it("(cenário 5.6; TAR 35.19) a removida pela moderação mostra o aviso da moderação", async () => {
  jest.spyOn(taskNotices, "getMessageReference").mockResolvedValue({
    conversationId: IDS.group,
    messageId: "msg-1",
    seq: 4,
    state: "removed",
  });
  await renderSource({ type: "chatMessage", conversationId: IDS.group, messageId: "msg-1" });

  expect(texts()).toEqual(["Removida pela moderação", KEPT]);
});

it("sem resposta do Chat, mostra só o texto, sem link", async () => {
  jest.spyOn(taskNotices, "getMessageReference").mockRejectedValue(new Error("rede"));
  await renderSource({ type: "chatMessage", conversationId: IDS.group, messageId: "msg-1" });

  expect(texts()).toEqual(["Mensagem do Chat"]);
  expect(links()).toHaveLength(0);
});
