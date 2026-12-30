// Sombra do cabeçalho do app no Chat (AJUSTE-003): na conversa, a barra branca dela
// cobre a sombra (CHAT 23.15, 24.01 e 30.12); nas outras telas, a sombra aparece (22.01).
let mockSegments = ["chat"];
jest.mock("expo-router", () => {
  function Stack() {
    return null;
  }
  Stack.Screen = function Screen() {
    return null;
  };
  return { Stack, router: { replace: jest.fn() }, useSegments: () => mockSegments };
});
jest.mock("expo-status-bar", () => ({ StatusBar: () => null }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 24, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/AppHeader", () => () => null);
jest.mock("@/hooks/useAuth", () => () => ({ user: null, signOut: jest.fn() }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const ChatLayout = require("@/app/chat/_layout").default;
const AppHeader = require("@/components/layout/AppHeader");

it.each([
  [["chat"], true],
  [["chat", "new"], true],
  [["chat", "[id]", "details"], true],
  [["chat", "[id]"], false],
  [["chat", "[id]", "messages", "[messageId]", "thread"], false],
  [["chat", "restricted"], false],
])("em %j, a sombra é %s", (segments, hasShadow) => {
  mockSegments = segments;
  let renderer;
  act(() => {
    renderer = create(React.createElement(ChatLayout));
  });
  expect(renderer.root.findByType(AppHeader).props.hasShadow).toBe(hasShadow);
  act(() => renderer.unmount());
});
