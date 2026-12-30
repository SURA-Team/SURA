// Central de notificações (SPEC-040, T063; cenários 2.2, 2.6 e 2.7; NOTIF 40.03
// a 40.07), com o mock de cliente do Serviço de Notificações (ADR-021).
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = {
  isAuthenticated: true,
  accessStage: "ready",
  user: { id: "user-ana", email: "ana@rede.com", roles: ["admin"] },
};
let mockNetworkListener;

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
  addNetworkStateListener: (listener) => {
    mockNetworkListener = listener;
    return { remove: jest.fn() };
  },
}));

const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const NotificationCenterScreen = require("@/app/notifications/index").default;
const BackButton = require("@/components/ui/BackButton").default;
const Icon = require("@/components/ui/Icon").default;
const NotificationsProvider = require("@/providers/NotificationsProvider").default;
const NotificationList = require("@/features/notifications/components/NotificationList").default;
const { CENTER_STATUS } = require("@/features/notifications/useNotificationCenter");
const { dayGroupLabel } = require("@/features/notifications/notification-list-model");
const notificationsMock = require("@/services/notifications/notifications-service.mock");
const { MOCK_NOTIFICATION_IDS } = require("@/services/mocks/fixtures/notifications-fixtures");

jest.setTimeout(20000);

let renderer;

async function flush() {
  for (let index = 0; index < 10; index += 1) {
    await act(async () => {
      await Promise.resolve();
    });
  }
}

async function mount() {
  await act(async () => {
    renderer = create(
      React.createElement(
        NotificationsProvider,
        null,
        React.createElement(NotificationCenterScreen),
      ),
    );
  });
  await flush();
}

function texts() {
  return renderer.root
    .findAllByType(Text)
    .map((node) => [].concat(node.props.children).join(""));
}

function hasText(value) {
  return texts().includes(value);
}

function findTestId(testID) {
  return renderer.root.findAll((node) => node.props.testID === testID && typeof node.type !== "string");
}

beforeEach(() => {
  mockRouteParams = {};
  notificationsMock.resetNotificationsMock();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("mostra o esqueleto enquanto carrega, com o \"Marcar todos\" desabilitado (40.05)", () => {
  act(() => {
    renderer = create(
      React.createElement(NotificationList, {
        hasMore: false,
        hasUnread: true,
        isLoadingMore: false,
        items: [],
        loadMoreFailed: false,
        status: CENTER_STATUS.LOADING,
      }),
    );
  });
  expect(findTestId("notification-center-loading").length).toBeGreaterThan(0);
  expect(renderer.root.findByProps({ testID: "notification-mark-all" }).props.disabled).toBe(true);
});

it("lista os avisos com os campos do 40.03, em HOJE e ONTEM", async () => {
  await mount();
  expect(hasText("Notificações")).toBe(true);
  expect(hasText("HOJE")).toBe(true);
  expect(hasText("ONTEM")).toBe(true);
  expect(hasText("Arquivo liberado")).toBe(true);
  expect(hasText('"Manual do colaborador" já aparece em Ver arquivos.')).toBe(true);
  expect(texts().some((text) => /^\d\d:\d\d · Usuários · Ana Ribeiro$/.test(text))).toBe(true);

  const unread = renderer.root.findByProps({
    testID: `notification-row-${MOCK_NOTIFICATION_IDS.FILE_RELEASED}`,
  });
  expect(unread.props.accessibilityLabel).toMatch(/^Não lida\. Arquivo liberado/);
  const markAll = renderer.root.findByProps({ testID: "notification-mark-all" });
  expect(markAll.props.disabled).toBe(false);
});

// AJUSTE-015.
it("o \"Voltar\" é roxo e fica perto do título, com 48 de toque (40.03)", async () => {
  await mount();
  const back = renderer.root.findByType(BackButton);
  expect(back.findByType(Icon).props).toMatchObject({ name: "arrow-left", color: "#4A45BF" });
  expect(StyleSheet.flatten(back.findByType(Text).props.style).color).toBe("#4A45BF");

  const style = StyleSheet.flatten(back.children[0].props.style);
  expect(style.minHeight).toBe(48);
  // A linha ocupa 20, como no frame.
  expect(style.minHeight + 2 * style.marginVertical).toBe(20);
});

it("o tipo desconhecido aparece com o título e o resumo recebidos", async () => {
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
  expect(hasText("Aviso novo")).toBe(true);
  expect(hasText("Resumo do servidor.")).toBe(true);
});

it("sem avisos, mostra o 40.04 sem o \"Marcar todos\"", async () => {
  notificationsMock.setNotificationsMockScenario(notificationsMock.NOTIFICATIONS_MOCK_SCENARIOS.EMPTY);
  await mount();
  expect(hasText("Nenhuma notificação")).toBe(true);
  expect(hasText("Os avisos de conversas, tarefas, arquivos e convites aparecem aqui.")).toBe(true);
  expect(renderer.root.findAllByProps({ testID: "notification-mark-all" })).toHaveLength(0);
});

it("sem nada carregado, mostra o 40.07, e \"Tentar de novo\" carrega", async () => {
  notificationsMock.setNotificationsMockScenario(notificationsMock.NOTIFICATIONS_MOCK_SCENARIOS.ERROR);
  await mount();
  expect(hasText("Não foi possível carregar as notificações")).toBe(true);
  expect(hasText("Confira sua internet e tente novamente.")).toBe(true);

  notificationsMock.setNotificationsMockScenario(null);
  const retry = renderer.root.findAll(
    (node) => node.props.accessibilityLabel === "Tentar de novo" && node.props.onPress,
  )[0];
  await act(async () => retry.props.onPress());
  await flush();
  expect(hasText("Arquivo liberado")).toBe(true);
});

it("sem conexão com a lista carregada, mostra o 40.06 e atualiza ao reconectar", async () => {
  await mount();
  notificationsMock.setNotificationsMockScenario(notificationsMock.NOTIFICATIONS_MOCK_SCENARIOS.OFFLINE);
  await act(async () => mockNetworkListener({ isConnected: false }));
  await act(async () => mockNetworkListener({ isConnected: true }));
  await flush();
  expect(
    hasText(
      "Sem conexão. Você está vendo as últimas notificações carregadas. Elas se atualizam quando a conexão voltar.",
    ),
  ).toBe(true);
  expect(hasText("Arquivo liberado")).toBe(true);
  expect(renderer.root.findByProps({ testID: "notification-mark-all" }).props.disabled).toBe(true);

  notificationsMock.setNotificationsMockScenario(null);
  await act(async () => mockNetworkListener({ isConnected: false }));
  await act(async () => mockNetworkListener({ isConnected: true }));
  await flush();
  expect(texts().some((text) => text.startsWith("Sem conexão."))).toBe(false);
});

it("carrega a página seguinte no fim da lista", async () => {
  for (let index = 0; index < 30; index += 1) {
    notificationsMock.addMockNotification("user-ana", {
      id: `extra-${String(index).padStart(2, "0")}`,
      type: "files.fileReleased",
      module: "files",
      title: `Extra ${index}`,
      summary: "Resumo.",
      occurredAt: new Date(Date.now() - index * 1000).toISOString(),
      itemId: `f-${index}`,
      target: { screen: "file", params: { fileId: `f-${index}` } },
    });
  }
  await mount();
  expect(hasText("Arquivo liberado")).toBe(false);
  const list = renderer.root.findByProps({ testID: "notification-center" });
  await act(async () => list.props.onEndReached());
  await flush();
  expect(hasText("Arquivo liberado")).toBe(true);
});

// DEC-115 q2: aberta pelo push agrupado (NOTIF 40.09), a central mostra
// primeiro os avisos do grupo, na ordem recebida; o resto segue por dia.
it("aberta pelo push agrupado, mostra os avisos do grupo no topo", async () => {
  const groupId = "a".repeat(64);
  const yesterday = Date.now() - 24 * 60 * 60 * 1000;
  for (const [id, offset] of [
    ["grupo-2", 60 * 1000],
    ["grupo-1", 0],
  ]) {
    notificationsMock.addMockNotification("user-ana", {
      id,
      groupId,
      type: "users.invitationCancelled",
      module: "users",
      title: `Convite cancelado ${id}`,
      summary: "Resumo.",
      occurredAt: new Date(yesterday - offset).toISOString(),
      itemId: id,
      target: { screen: "notificationCenter", params: {} },
    });
  }
  mockRouteParams = { groupId };
  await mount();

  const rowIds = renderer.root
    .findAll((node) => typeof node.type !== "string" && /^notification-row-/.test(node.props.testID ?? ""))
    .map((node) => node.props.testID.replace("notification-row-", ""));
  const unique = [...new Set(rowIds)];
  expect(unique.slice(0, 2)).toEqual(["grupo-1", "grupo-2"]);
  expect(unique).toContain(MOCK_NOTIFICATION_IDS.FILE_RELEASED);
  expect(findTestId("notification-push-group").length).toBeGreaterThan(0);
  // O grupo leva o título do dia dele, antes dos grupos por dia.
  const labels = texts().filter((text) => /^(HOJE|ONTEM|\d+ DE )/.test(text));
  expect(labels[0]).toBe(dayGroupLabel(new Date(yesterday).toISOString()));
  expect(labels.length).toBeGreaterThan(1);
});
