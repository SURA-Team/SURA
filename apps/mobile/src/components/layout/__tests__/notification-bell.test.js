// Sino do cabeçalho (SPEC-040, T061; cenário 2.1; NOTIF 40.01 e 40.02).
let mockPathname = "/home";
jest.mock("expo-router", () => ({
  router: { push: jest.fn() },
  usePathname: () => mockPathname,
}));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const NotificationBell = require("@/features/notifications/components/NotificationBell").default;
const {
  DEFAULT_NOTIFICATIONS_VALUE,
  NotificationsContext,
} = require("@/providers/notifications-context");

let renderer;

function render(overrides = {}) {
  const value = { ...DEFAULT_NOTIFICATIONS_VALUE, refreshOnMainScreen: jest.fn(), ...overrides };
  act(() => {
    renderer = create(
      React.createElement(
        NotificationsContext.Provider,
        { value },
        React.createElement(NotificationBell),
      ),
    );
  });
  return value;
}

function bell() {
  return renderer.root.findByProps({ testID: "notification-bell" });
}

function counterText() {
  const counters = renderer.root.findAll(
    (node) => node.props.testID === "notification-bell-counter" && typeof node.type === "string",
  );
  if (counters.length === 0) return null;
  return renderer.root
    .findByProps({ testID: "notification-bell-counter" })
    .findByType(Text).props.children;
}

beforeEach(() => {
  jest.clearAllMocks();
  mockPathname = "/home";
});

afterEach(() => act(() => renderer?.unmount()));

it("mostra o número de não lidos e o total para o leitor de tela", () => {
  render({ unreadCount: 3 });
  expect(counterText()).toBe("3");
  expect(bell().props.accessibilityLabel).toBe("Notificações, 3 não lidas");
});

it("acima de 99 mostra 99+, e o leitor de tela lê o total exato", () => {
  render({ unreadCount: 150 });
  expect(counterText()).toBe("99+");
  expect(bell().props.accessibilityLabel).toBe("Notificações, 150 não lidas");
});

it("sem não lidos, fica sem contador (40.02)", () => {
  render({ unreadCount: 0 });
  expect(counterText()).toBeNull();
  expect(bell().props.accessibilityLabel).toBe("Notificações, nenhuma não lida");
});

it("o toque abre a central, e a tela principal pede o resumo", () => {
  const value = render({ unreadCount: 1 });
  expect(value.refreshOnMainScreen).toHaveBeenCalledTimes(1);
  act(() => bell().props.onPress());
  expect(router.push).toHaveBeenCalledWith("/notifications");
});

it("na própria central, o toque não empilha outra", () => {
  mockPathname = "/notifications";
  render({ unreadCount: 1 });
  act(() => bell().props.onPress());
  expect(router.push).not.toHaveBeenCalled();
});
