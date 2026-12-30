// Moldura do app (AJUSTE-037): o que o cabeçalho único recebe conforme a tela.
let mockSegments = ["home"];
const mockSignOut = jest.fn();
const mockUser = { id: "user-1" };
jest.mock("expo-router", () => ({
  router: { replace: jest.fn() },
  useSegments: () => mockSegments,
}));
jest.mock("expo-status-bar", () => ({ StatusBar: () => null }));
jest.mock("@/components/layout/AppHeader", () => () => null);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockUser, signOut: mockSignOut }));

const { router } = require("expo-router");
const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const AppHeader = require("@/components/layout/AppHeader");
const AppShell = require("@/components/layout/AppShell").default;
const {
  hasRecentInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { colors } = require("@/theme");

let renderer;

function openScreen(screen, segments = [screen]) {
  mockSegments = segments;
  act(() => {
    renderer = create(
      React.createElement(AppShell, { screen }, React.createElement("Navigator")),
    );
  });
}

const header = () => renderer.root.findByType(AppHeader).props;
const shell = () => renderer.root.findByProps({ collapsable: false });

beforeEach(() => {
  jest.clearAllMocks();
  resetUserActivity();
});

afterEach(() => act(() => renderer.unmount()));

// Na conversa, a barra branca dela cobre a sombra (CHAT 23.15, 24.01 e 30.12); nas outras
// telas, a sombra aparece (22.01).
it.each([
  [["home"], true],
  [["chat"], true],
  [["chat", "new"], true],
  [["chat", "[id]", "details"], true],
  [["chat", "[id]"], false],
  [["chat", "[id]", "messages", "[messageId]", "thread"], false],
  [["chat", "restricted"], false],
])("em %j, a sombra é %s", (segments, hasShadow) => {
  openScreen(segments[0], segments);
  expect(header().hasShadow).toBe(hasShadow);
});

it("sem tela do app em foco, mostra só o navegador", () => {
  openScreen(null, []);
  expect(renderer.root.findAllByType(AppHeader)).toHaveLength(0);
  expect(renderer.root.findAllByType("Navigator")).toHaveLength(1);
});

it("atrás dos cantos do cabeçalho, a cor é a da tela", () => {
  const background = () => StyleSheet.flatten(shell().props.style).backgroundColor;
  openScreen("home");
  expect(background()).toBe(colors.background.alt);
  act(() => renderer.unmount());
  openScreen("properties");
  expect(background()).toBe(colors.background.default);
});

// ADR-043, item 4: a conexão em tempo real só é refeita se houve interação.
it("no Chat, o toque em qualquer lugar conta como interação e segue para a tela", () => {
  openScreen("chat");
  expect(hasRecentInteraction()).toBe(false);
  expect(shell().props.onStartShouldSetResponderCapture()).toBe(false);
  expect(hasRecentInteraction()).toBe(true);
});

it("fora do Chat, o toque não conta", () => {
  openScreen("tasks");
  expect(shell().props.onStartShouldSetResponderCapture).toBeUndefined();
});

it("ao sair da conta, espera a sessão terminar antes de voltar à entrada", async () => {
  let finish;
  mockSignOut.mockReturnValue(new Promise((resolve) => { finish = resolve; }));
  openScreen("home");
  expect(header().user).toBe(mockUser);

  let logout;
  act(() => { logout = header().onLogout(); });
  expect(mockSignOut).toHaveBeenCalledTimes(1);
  expect(router.replace).not.toHaveBeenCalled();

  await act(async () => {
    finish();
    await logout;
  });
  expect(router.replace).toHaveBeenCalledWith("/");
});
