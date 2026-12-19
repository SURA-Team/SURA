// Gancho das telas de item (SPEC-040, T066; cenário 2.5; D11 e D12): com a
// tela aberta, os avisos do item ficam lidos ao abrir, ao chegar o push e ao
// sair, e o resumo do módulo muda junto.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = { isAuthenticated: true, accessStage: "ready", user: { id: "user-ana" } };
const mockReceivedListeners = new Set();
const mockNotifications = {
  setNotificationHandler: jest.fn(),
  addNotificationReceivedListener: (listener) => {
    mockReceivedListeners.add(listener);
    return { remove: () => mockReceivedListeners.delete(listener) };
  },
};

jest.mock("@/hooks/useAuth", () => () => mockAuth);
jest.mock("@/services/notifications/notifications-native", () => ({
  getNotificationsModule: () => mockNotifications,
}));
jest.mock("@/services/notifications/push-registration", () => ({
  PUSH_PERMISSION: { UNSUPPORTED: "unsupported" },
  subscribePushTokenChanges: () => () => {},
  syncPushRegistration: async () => "granted",
}));
jest.mock("expo-network", () => ({ addNetworkStateListener: () => ({ remove: jest.fn() }) }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const useOpenNotificationItem = require("@/features/notifications/useOpenNotificationItem").default;
const useNotifications = require("@/features/notifications/useNotifications").default;
const NotificationsProvider = require("@/providers/NotificationsProvider").default;
const { isPushForOpenItem } = require("@/services/notifications/notification-handler");
const notificationsMock = require("@/services/notifications/notifications-service.mock");

const USER = { userId: "user-ana" };
let value;
let renderer;

function task(id, itemId) {
  return {
    id,
    type: "tasks.assigned",
    module: "tasks",
    title: "Tarefa",
    summary: "Resumo.",
    occurredAt: new Date().toISOString(),
    itemId,
    target: { screen: "notificationCenter", params: {} },
  };
}

function TaskScreen({ id }) {
  useOpenNotificationItem("tasks", [id]);
  return null;
}

function Probe() {
  const current = useNotifications();
  React.useEffect(() => {
    value = current;
  });
  return null;
}

async function flush() {
  for (let index = 0; index < 8; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

function tree(showTask) {
  return React.createElement(
    NotificationsProvider,
    null,
    React.createElement(Probe),
    showTask ? React.createElement(TaskScreen, { id: "tarefa-1" }) : null,
  );
}

async function tasksUnread() {
  const summary = await notificationsMock.getNotificationUnreadSummary(USER);
  return summary.modules.find((entry) => entry.module === "tasks")?.unreadCount ?? 0;
}

beforeEach(() => {
  notificationsMock.resetNotificationsMock();
  mockReceivedListeners.clear();
  notificationsMock.addMockNotification(USER.userId, task("t-1", "tarefa-1"));
  notificationsMock.addMockNotification(USER.userId, task("t-2", "tarefa-2"));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("marca ao abrir, e o resumo do módulo muda junto", async () => {
  await act(async () => {
    renderer = create(tree(true));
  });
  await flush();
  expect(await tasksUnread()).toBe(1);
  expect(value.unreadCount).toBe(3);
  expect(isPushForOpenItem({ module: "tasks", itemId: "tarefa-1" })).toBe(true);
  expect(isPushForOpenItem({ module: "tasks", itemId: "tarefa-2" })).toBe(false);
});

it("marca de novo quando chega o push do item, e ao sair da tela", async () => {
  await act(async () => {
    renderer = create(tree(true));
  });
  await flush();

  // O resultado chega antes do aviso: o aviso novo também fica lido.
  notificationsMock.addMockNotification(USER.userId, task("t-3", "tarefa-1"));
  await act(async () => {
    for (const listener of [...mockReceivedListeners]) {
      listener({ request: { content: { data: { module: "tasks", itemId: "tarefa-1" } } } });
    }
  });
  await flush();
  expect(await tasksUnread()).toBe(1);

  notificationsMock.addMockNotification(USER.userId, task("t-4", "tarefa-1"));
  await act(async () => {
    renderer.update(tree(false));
  });
  await flush();
  expect(await tasksUnread()).toBe(1);
  expect(isPushForOpenItem({ module: "tasks", itemId: "tarefa-1" })).toBe(false);
});
