// Atualização do sino (SPEC-040, T067; D13): o resumo é pedido ao entrar, ao
// voltar ao primeiro plano, ao reconectar, ao chegar um push e ao abrir uma tela
// principal, no máximo a cada 30 segundos, sem temporizador; o logout zera.
const mockAuth = { isAuthenticated: true, accessStage: "ready", user: { id: "user-ana" } };
let mockNetworkListener;
let mockReceivedListener;
let mockHandlerOptions;

jest.mock("@/hooks/useAuth", () => () => mockAuth);
jest.mock("expo-network", () => ({
  addNetworkStateListener: (listener) => {
    mockNetworkListener = listener;
    return { remove: jest.fn() };
  },
}));
jest.mock("@/services/notifications/notifications-service", () => ({
  getNotificationUnreadSummary: jest.fn(),
  markAllNotificationsAsRead: jest.fn(),
  markNotificationsAsRead: jest.fn(),
}));
jest.mock("@/services/notifications/push-registration", () => ({
  PUSH_PERMISSION: { GRANTED: "granted", DENIED: "denied", UNSUPPORTED: "unsupported" },
  subscribePushTokenChanges: jest.fn(() => () => {}),
  syncPushRegistration: jest.fn(async () => "granted"),
}));
jest.mock("@/services/notifications/notification-handler", () => ({
  installNotificationHandler: (options) => {
    mockHandlerOptions = options;
    return () => {};
  },
  subscribeNotificationsReceived: (listener) => {
    mockReceivedListener = listener;
    return () => {};
  },
}));

const React = require("react");
const { AppState } = require("react-native");
const { act, create } = require("react-test-renderer");
const NotificationsProvider = require("@/providers/NotificationsProvider").default;
const useNotifications = require("@/features/notifications/useNotifications").default;
const service = require("@/services/notifications/notifications-service");
const registration = require("@/services/notifications/push-registration");

let value;
let appStateListener;
let renderer;

function Probe() {
  const current = useNotifications();
  React.useEffect(() => {
    value = current;
  });
  return null;
}

async function flush() {
  for (let index = 0; index < 6; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

async function mount() {
  await act(async () => {
    renderer = create(
      React.createElement(NotificationsProvider, null, React.createElement(Probe)),
    );
  });
  await flush();
}

beforeEach(() => {
  jest.clearAllMocks();
  mockAuth.isAuthenticated = true;
  mockAuth.accessStage = "ready";
  mockAuth.user = { id: "user-ana" };
  service.getNotificationUnreadSummary.mockResolvedValue({
    unreadCount: 3,
    modules: [{ module: "files", unreadCount: 3, unreadItemCount: 2 }],
  });
  jest.spyOn(AppState, "addEventListener").mockImplementation((event, listener) => {
    appStateListener = listener;
    return { remove: jest.fn() };
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("ao entrar, pede o resumo, a permissão e não liga temporizador", async () => {
  const setIntervalSpy = jest.spyOn(global, "setInterval");
  await mount();
  expect(service.getNotificationUnreadSummary).toHaveBeenCalledTimes(1);
  expect(registration.syncPushRegistration).toHaveBeenCalledWith(
    expect.objectContaining({ requestPermission: true }),
  );
  expect(value.unreadCount).toBe(3);
  expect(value.permission).toBe("granted");
  expect(setIntervalSpy).not.toHaveBeenCalled();
  setIntervalSpy.mockRestore();
});

it("atualiza ao voltar ao primeiro plano, ao reconectar e ao chegar um push", async () => {
  await mount();
  await act(async () => appStateListener("active"));
  await flush();
  expect(service.getNotificationUnreadSummary).toHaveBeenCalledTimes(2);

  await act(async () => mockNetworkListener({ isConnected: false }));
  await act(async () => mockNetworkListener({ isConnected: true, isInternetReachable: true }));
  await flush();
  expect(service.getNotificationUnreadSummary).toHaveBeenCalledTimes(3);
  expect(value.connectionVersion).toBe(1);

  await act(async () => mockReceivedListener({ module: "files" }));
  await flush();
  expect(service.getNotificationUnreadSummary).toHaveBeenCalledTimes(4);
});

it("a tela principal pede o resumo no máximo a cada 30 segundos", async () => {
  const now = jest.spyOn(Date, "now").mockReturnValue(1_000_000);
  await mount();
  await act(async () => value.refreshOnMainScreen());
  expect(service.getNotificationUnreadSummary).toHaveBeenCalledTimes(1);
  now.mockReturnValue(1_000_000 + 30_001);
  await act(async () => value.refreshOnMainScreen());
  expect(service.getNotificationUnreadSummary).toHaveBeenCalledTimes(2);
  now.mockRestore();
});

it("depois de marcar, o contador vem da resposta", async () => {
  service.markNotificationsAsRead.mockResolvedValue({ unreadCount: 1 });
  service.markAllNotificationsAsRead.mockResolvedValue({ unreadCount: 0 });
  await mount();
  await act(async () => value.markItemsRead("files", ["f1"]));
  expect(service.markNotificationsAsRead).toHaveBeenCalledWith(
    { items: { module: "files", itemIds: ["f1"] } },
    expect.objectContaining({ userId: "user-ana" }),
  );
  expect(value.unreadCount).toBe(1);
  await act(async () => value.markAllRead());
  expect(value.unreadCount).toBe(0);
});

it("o push do item aberto é marcado como lido pelo aviso", async () => {
  service.markNotificationsAsRead.mockResolvedValue({ unreadCount: 2 });
  await mount();
  await act(async () => mockHandlerOptions.onOpenItemPush({ notificationId: "n1", module: "files" }));
  expect(service.markNotificationsAsRead).toHaveBeenCalledWith(
    { notificationIds: ["n1"] },
    expect.anything(),
  );
});

it("o logout zera o sino e a última lista", async () => {
  await mount();
  act(() => value.setCachedList({ items: [{ id: "n1" }], nextCursor: null }));
  expect(value.cachedList.items).toHaveLength(1);

  mockAuth.isAuthenticated = false;
  mockAuth.user = null;
  await act(async () => {
    renderer.update(React.createElement(NotificationsProvider, null, React.createElement(Probe)));
  });
  expect(value.unreadCount).toBe(0);
  expect(value.cachedList).toBeNull();
  expect(value.isEnabled).toBe(false);
});
