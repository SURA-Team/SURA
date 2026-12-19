// Conversa aberta e os avisos do Chat (SPEC-028, T040; cenários 2.4 e 2.9): a
// tela da conversa usa `useOpenNotificationItem` com o módulo `chat` e o item
// igual à conversa. Os avisos dela ficam lidos ao abrir, e o push dela, com o
// aplicativo aberto, não aparece. O push de outra conversa não é escondido.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
const mockMarkItemsRead = jest.fn(() => Promise.resolve(null));

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/features/notifications/useNotifications", () => () => ({
  isEnabled: true,
  markItemsRead: mockMarkItemsRead,
}));
jest.mock("@/services/notifications/notifications-native", () => ({
  getNotificationsModule: () => ({
    setNotificationHandler: jest.fn(),
    addNotificationReceivedListener: () => ({ remove: jest.fn() }),
  }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const {
  createNotificationHandler,
  HIDDEN_BEHAVIOR,
  resetOpenNotificationItems,
} = require("@/services/notifications/notification-handler");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

let renderer;

function push(data) {
  return { request: { identifier: "p1", content: { title: "Ana Souza", data } } };
}

async function render(conversationId) {
  mockSession.user = ADMIN;
  mockParams.id = conversationId;
  await act(async () => {
    renderer = create(React.createElement(ConversationScreen));
  });
}

beforeEach(() => {
  resetChatMock();
  resetOpenNotificationItems();
  mockMarkItemsRead.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("(cenário 2.9) abrir a conversa marca como lidos os avisos dela", async () => {
  await render(IDS.general);
  expect(mockMarkItemsRead).toHaveBeenCalledWith("chat", [IDS.general]);
});

it("(cenário 2.4) o push da conversa aberta não aparece e fica lido; o de outra conversa não é escondido", async () => {
  await render(IDS.general);
  const onOpenItemPush = jest.fn();
  const handler = createNotificationHandler({ onOpenItemPush });

  const own = { type: "chat.message", module: "chat", itemId: IDS.general, screen: "conversation" };
  await expect(handler.handleNotification(push(own))).resolves.toEqual(HIDDEN_BEHAVIOR);
  expect(onOpenItemPush).toHaveBeenCalledWith(own);

  onOpenItemPush.mockClear();
  const other = { ...own, itemId: IDS.group };
  await handler.handleNotification(push(other));
  expect(onOpenItemPush).not.toHaveBeenCalled();
});

it("ao sair da conversa, o push dela volta a ser tratado como de outra tela", async () => {
  await render(IDS.general);
  act(() => renderer.unmount());
  renderer = null;
  const onOpenItemPush = jest.fn();
  const handler = createNotificationHandler({ onOpenItemPush });
  await handler.handleNotification(push({ module: "chat", itemId: IDS.general }));
  expect(onOpenItemPush).not.toHaveBeenCalled();
});
