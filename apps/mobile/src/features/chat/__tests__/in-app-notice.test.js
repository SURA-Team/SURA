// Aviso no topo do CHAT 28.02 (SPEC-028, T041; cenários 2.7 e 2.8; plano, D9).
// Com o aplicativo aberto, o push do Chat de outra conversa vira o aviso no
// topo, no lugar do aviso do sistema: mostra o título do push e "Nova mensagem
// · toque para abrir", sem o texto da mensagem, e o toque abre a conversa
// (decisões da UX/UI de 2026-12-19). O push da conversa aberta não gera aviso.
// Sem push (web, permissão negada, sem FCM e APNs), não há aviso: o aplicativo
// não abre conexão em tempo real para isso.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const mockReceivedListeners = new Set();
const mockNative = { available: true };
const mockNotificationsValue = {
  isEnabled: true,
  serviceContext: {},
  markNotificationsRead: jest.fn(() => Promise.resolve(null)),
};

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => true },
}));
jest.mock("@/features/notifications/useNotifications", () => () => mockNotificationsValue);
jest.mock("@/services/notifications/notifications-native", () => ({
  getNotificationsModule: () =>
    mockNative.available
      ? {
          setNotificationHandler: jest.fn(),
          addNotificationReceivedListener: (listener) => {
            mockReceivedListeners.add(listener);
            return { remove: () => mockReceivedListeners.delete(listener) };
          },
        }
      : null,
}));

const React = require("react");
const { Pressable, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const ChatInAppNoticeHost = require("@/features/chat/components/ChatInAppNotice").default;
const { IN_APP_NOTICE_DURATION_MS, IN_APP_NOTICE_TEXT, inAppNoticeIconOf } = require("@/features/chat/in-app-notice");
const Avatar = require("@/components/ui/Avatar").default;
const ConversationIcon = require("@/features/chat/components/ConversationIcon").default;
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const {
  createNotificationHandler,
  HIDDEN_BEHAVIOR,
  registerOpenNotificationItems,
  resetOpenNotificationItems,
  SHOWN_BEHAVIOR,
} = require("@/services/notifications/notification-handler");
const { NOTIFICATION_ROUTES } = require("@/services/notifications/notification-targets");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const TITLE = "Ana Souza em Turno da noite";

let renderer;

function chatPush(conversationId, { title = TITLE, module = "chat", identifier = "p1", conversationType = "group" } = {}) {
  return {
    request: {
      identifier,
      content: {
        title,
        body: "2 novas mensagens",
        data: {
          type: "chat.message",
          module,
          itemId: conversationId,
          screen: "conversation",
          params: JSON.stringify({ conversationId, conversationType }),
        },
      },
    },
  };
}

function receive(notification) {
  act(() => {
    for (const listener of [...mockReceivedListeners]) {
      listener(notification);
    }
  });
}

async function render() {
  await act(async () => {
    renderer = create(React.createElement(ChatInAppNoticeHost));
  });
}

// Os textos do aviso, sem as iniciais do avatar.
function texts() {
  const columns = renderer.root.findAllByProps({ testID: "chat-in-app-notice-texts" });
  if (columns.length === 0) return [];
  return columns[0]
    .findAllByType(Text)
    .map((node) => [].concat(node.props.children).join(""));
}

async function flush() {
  for (let index = 0; index < 8; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

beforeEach(() => {
  resetChatMock();
  resetOpenNotificationItems();
  mockReceivedListeners.clear();
  mockNative.available = true;
  mockNotificationsValue.isEnabled = true;
  mockNotificationsValue.serviceContext = {
    userId: ADMIN_ACCOUNT.id,
    roles: [...ADMIN_ACCOUNT.roles],
  };
  jest.clearAllMocks();
});

afterEach(() => {
  jest.useRealTimers();
  if (renderer) act(() => renderer.unmount());
  renderer = null;
});

it("(cenário 2.7) o push de outra conversa mostra o título do push e o texto, sem o da mensagem", async () => {
  await render();
  expect(texts()).toEqual([]);

  receive(chatPush(IDS.general));
  expect(texts()).toEqual([TITLE, IN_APP_NOTICE_TEXT]);
  expect(IN_APP_NOTICE_TEXT).toBe("Nova mensagem · toque para abrir");
  expect(texts().join(" ")).not.toContain("novas mensagens");
});

it("no lugar do avatar, o ícone do tipo da conversa (UX/UI, 2026-12-19)", async () => {
  await render();
  receive(chatPush(IDS.general));
  expect(renderer.root.findByType(ConversationIcon).props.presentation).toEqual({ icon: "users", avatar: null });
  expect(renderer.root.findAllByType(Avatar)).toHaveLength(0);
});

it("o ícone segue o tipo do push; a solicitação, sem tipo, usa o da conversa 1 pra 1", () => {
  const data = (params) => ({ params: JSON.stringify(params) });
  expect(inAppNoticeIconOf(data({ conversationType: "direct" }))).toBe("thread");
  expect(inAppNoticeIconOf(data({ conversationType: "group" }))).toBe("users");
  expect(inAppNoticeIconOf(data({ conversationType: "channel" }))).toBe("hash");
  expect(inAppNoticeIconOf(data({}))).toBe("thread");
  expect(inAppNoticeIconOf({ conversationType: "group" })).toBe("users");
});

it("(cenário 2.7) o toque abre a conversa conferida no Chat e fecha o aviso", async () => {
  await render();
  receive(chatPush(IDS.general));

  const card = renderer.root.findByProps({ testID: "chat-in-app-notice" });
  await act(async () => {
    card.props.onPress();
  });
  await flush();

  expect(router.push).toHaveBeenCalledWith({
    pathname: NOTIFICATION_ROUTES.CONVERSATION,
    params: { id: IDS.general },
  });
  expect(texts()).toEqual([]);
});

it("o X fecha o aviso sem abrir a conversa", async () => {
  await render();
  receive(chatPush(IDS.general));

  const close = renderer.root.findByProps({ accessibilityLabel: "Fechar aviso" });
  act(() => close.props.onPress());
  expect(texts()).toEqual([]);
  expect(router.push).not.toHaveBeenCalled();
  expect(renderer.root.findAllByType(Pressable)).toHaveLength(0);
});

it("o aviso some sozinho depois de um tempo", async () => {
  jest.useFakeTimers();
  await render();
  receive(chatPush(IDS.general));
  expect(texts()).toHaveLength(2);
  act(() => {
    jest.advanceTimersByTime(IN_APP_NOTICE_DURATION_MS);
  });
  expect(texts()).toEqual([]);
});

it("um push novo substitui o aviso aberto", async () => {
  await render();
  receive(chatPush(IDS.general));
  receive(chatPush(IDS.group, { title: "Carlos Menezes", identifier: "p2" }));
  expect(texts()).toEqual(["Carlos Menezes", IN_APP_NOTICE_TEXT]);
});

it("(cenário 2.4) o push da conversa aberta não gera aviso", async () => {
  const release = registerOpenNotificationItems("chat", [IDS.general]);
  await render();
  receive(chatPush(IDS.general));
  expect(texts()).toEqual([]);
  release();
});

it("o push de outro módulo não gera aviso e continua como aviso do sistema", async () => {
  await render();
  const filePush = chatPush("file-1", { module: "files" });
  receive(filePush);
  expect(texts()).toEqual([]);

  const handler = createNotificationHandler();
  await expect(handler.handleNotification(filePush)).resolves.toEqual(SHOWN_BEHAVIOR);
});

it("com o aviso no topo montado, o push do Chat não aparece também como aviso do sistema", async () => {
  const handler = createNotificationHandler();
  await expect(handler.handleNotification(chatPush(IDS.general))).resolves.toEqual(SHOWN_BEHAVIOR);

  await render();
  await expect(handler.handleNotification(chatPush(IDS.general))).resolves.toEqual(HIDDEN_BEHAVIOR);

  act(() => renderer.unmount());
  renderer = null;
  await expect(handler.handleNotification(chatPush(IDS.general))).resolves.toEqual(SHOWN_BEHAVIOR);
});

it("(cenário 2.8) sem push no aparelho, como na web, não há aviso", async () => {
  mockNative.available = false;
  await render();
  expect(mockReceivedListeners.size).toBe(0);
  expect(texts()).toEqual([]);
});

it("sem sessão pronta, nada é ouvido", async () => {
  mockNotificationsValue.isEnabled = false;
  await render();
  expect(mockReceivedListeners.size).toBe(0);

  const handler = createNotificationHandler();
  await expect(handler.handleNotification(chatPush(IDS.general))).resolves.toEqual(SHOWN_BEHAVIOR);
});
