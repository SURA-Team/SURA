// Ações da central (SPEC-040, T065; cenários 2.3, 2.4 e 2.8): o toque abre o
// item, marca como lido e diminui o sino; "Marcar todos como lidos" zera; o
// item indisponível abre o NOTIF 40.10, que volta à central.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = {
  isAuthenticated: true,
  accessStage: "ready",
  user: { id: "user-ana", email: "ana@rede.com", roles: ["admin"] },
};

let mockRouteParams = {};

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), canGoBack: () => true, push: jest.fn(), replace: jest.fn() },
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
  useLocalSearchParams: () => mockRouteParams,
}));
jest.mock("@/hooks/useAuth", () => () => mockAuth);
jest.mock("@/services/notifications/notifications-native", () => ({
  getNotificationsModule: () => null,
}));
jest.mock("expo-network", () => ({
  addNetworkStateListener: () => ({ remove: jest.fn() }),
}));

const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const NotificationCenterScreen = require("@/app/notifications/index").default;
const UnavailableItemScreen = require("@/app/notifications/unavailable").default;
const useNotifications = require("@/features/notifications/useNotifications").default;
const BackButton = require("@/components/ui/BackButton").default;
const Icon = require("@/components/ui/Icon").default;
const NotificationsProvider = require("@/providers/NotificationsProvider").default;
const { fontVariants } = require("@/theme");
const notificationsMock = require("@/services/notifications/notifications-service.mock");
const { MOCK_FILE_IDS } = require("@/services/mocks/fixtures/files-fixtures");
const {
  MOCK_GONE_FILE_ID,
  MOCK_NOTIFICATION_IDS,
} = require("@/services/mocks/fixtures/notifications-fixtures");

jest.setTimeout(20000);

let renderer;
let value;

function Probe() {
  const current = useNotifications();
  React.useEffect(() => {
    value = current;
  });
  return null;
}

async function flush() {
  for (let index = 0; index < 10; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

async function mount(Screen = NotificationCenterScreen) {
  await act(async () => {
    renderer = create(
      React.createElement(
        NotificationsProvider,
        null,
        React.createElement(Probe),
        React.createElement(Screen),
      ),
    );
  });
  await flush();
}

function row(id) {
  return renderer.root.findByProps({ testID: `notification-row-${id}` });
}

beforeEach(() => {
  mockRouteParams = {};
  jest.clearAllMocks();
  notificationsMock.resetNotificationsMock();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("o toque abre o arquivo, marca o aviso como lido e diminui o sino", async () => {
  await mount();
  expect(value.unreadCount).toBe(2);

  await act(async () => row(MOCK_NOTIFICATION_IDS.FILE_RELEASED).props.onPress());
  await flush();

  expect(router.push).toHaveBeenCalledWith({
    pathname: "/files/[id]",
    params: { id: MOCK_FILE_IDS.PDF },
  });
  expect(value.unreadCount).toBe(1);
  expect(row(MOCK_NOTIFICATION_IDS.FILE_RELEASED).props.accessibilityLabel).not.toMatch(
    /^Não lida/,
  );
  const page = await notificationsMock.listNotifications({}, { userId: "user-ana" });
  expect(page.items.find((item) => item.id === MOCK_NOTIFICATION_IDS.FILE_RELEASED).isRead).toBe(
    true,
  );
});

// DEC-115 q1: o convite cancelado tem a central como destino. O toque marca
// como lido, aqui e no servidor, e a pessoa continua na central.
it("o convite cancelado fica lido e a pessoa continua na central", async () => {
  await mount();
  expect(value.unreadCount).toBe(2);

  await act(async () => row(MOCK_NOTIFICATION_IDS.INVITATION_CANCELLED).props.onPress());
  await flush();

  expect(router.push).not.toHaveBeenCalled();
  expect(router.replace).not.toHaveBeenCalled();
  expect(value.unreadCount).toBe(1);
  expect(row(MOCK_NOTIFICATION_IDS.INVITATION_CANCELLED).props.accessibilityLabel).not.toMatch(
    /^Não lida/,
  );
  const page = await notificationsMock.listNotifications({}, { userId: "user-ana" });
  expect(
    page.items.find((item) => item.id === MOCK_NOTIFICATION_IDS.INVITATION_CANCELLED).isRead,
  ).toBe(true);
});

it("o aviso de tela desconhecida, que cai na central, também não navega", async () => {
  notificationsMock.addMockNotification("user-ana", {
    id: "novo-1",
    type: "chat.tipoQueAindaNaoExiste",
    module: "chat",
    title: "Aviso novo",
    summary: "Resumo do servidor.",
    occurredAt: new Date().toISOString(),
    itemId: "c1",
    target: { screen: "telaNova", params: {} },
  });
  await mount();
  await act(async () => row("novo-1").props.onPress());
  await flush();
  expect(router.push).not.toHaveBeenCalled();
  const page = await notificationsMock.listNotifications({}, { userId: "user-ana" });
  expect(page.items.find((item) => item.id === "novo-1").isRead).toBe(true);
});

it("\"Marcar todos como lidos\" zera o sino e a central", async () => {
  await mount();
  const markAll = renderer.root.findByProps({ testID: "notification-mark-all" });
  await act(async () => markAll.props.onPress());
  await flush();
  expect(value.unreadCount).toBe(0);
  expect(renderer.root.findByProps({ testID: "notification-mark-all" }).props.disabled).toBe(true);
  expect(renderer.root.findAllByProps({ testID: "notification-unread-dot" })).toHaveLength(0);
});

it("o item que não existe mais abre o 40.10, e o aviso continua na central", async () => {
  await mount();
  await act(async () => row(MOCK_NOTIFICATION_IDS.FILE_GONE).props.onPress());
  await flush();
  expect(router.push).toHaveBeenCalledWith({ pathname: "/notifications/unavailable" });
  const page = await notificationsMock.listNotifications({}, { userId: "user-ana" });
  expect(page.items.some((item) => item.itemId === MOCK_GONE_FILE_ID)).toBe(true);
});

// AJUSTE-015.
it("o 40.10 tem o \"Voltar\" roxo, e o título e o botão com a letra do frame", async () => {
  await mount(UnavailableItemScreen);
  const back = renderer.root.findByType(BackButton);
  expect(back.findByType(Icon).props.color).toBe("#4A45BF");
  const letterOf = (content) =>
    StyleSheet.flatten(
      renderer.root.find((node) => node.type === Text && node.props.children === content).props
        .style,
    );
  expect(letterOf("Voltar").color).toBe("#4A45BF");
  expect(letterOf("Este item não está mais disponível")).toMatchObject({
    ...fontVariants.inter.semiBold,
    fontSize: 18,
  });
  expect(letterOf("Voltar para as notificações").fontSize).toBe(15);
});

it("o 40.10 volta à central", async () => {
  await mount(UnavailableItemScreen);
  const back = renderer.root.findAll(
    (node) => node.props.accessibilityLabel === "Voltar para as notificações" && node.props.onPress,
  );
  expect(back.length).toBeGreaterThan(0);
  act(() => back[back.length - 1].props.onPress());
  expect(router.replace).toHaveBeenCalledWith("/notifications");
});
