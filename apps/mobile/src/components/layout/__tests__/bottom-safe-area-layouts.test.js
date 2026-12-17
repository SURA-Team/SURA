const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");

// Barra de navegação de três botões do Android: 48 de área segura inferior.
const BOTTOM_INSET = 48;

jest.mock("expo-router", () => {
  function Stack({ children }) {
    return require("react").createElement("Stack", null, children);
  }
  Stack.Screen = function Screen() {
    return null;
  };
  return { Stack, router: { replace: jest.fn() } };
});
jest.mock("expo-status-bar", () => ({ StatusBar: () => null }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 24, right: 0, bottom: 48, left: 0 }),
}));
jest.mock("@/components/layout/AppHeader", () => () => null);
jest.mock("@/hooks/useAuth", () => () => ({ user: null, signOut: jest.fn() }));

const LAYOUTS = {
  properties: require("@/app/properties/_layout").default,
  sectors: require("@/app/sectors/_layout").default,
  "job-titles": require("@/app/job-titles/_layout").default,
  links: require("@/app/links/_layout").default,
  users: require("@/app/users/_layout").default,
  files: require("@/app/files/_layout").default,
  chat: require("@/app/chat/_layout").default,
};

// TASK-ORG-027: o conteúdo das telas termina acima da barra de navegação, e
// não por baixo dela, onde um toque aciona o sistema.
describe.each(Object.entries(LAYOUTS))("layout de %s", (_name, Layout) => {
  it("reserva a área segura inferior fora das telas", () => {
    let renderer;
    act(() => {
      renderer = create(React.createElement(Layout));
    });

    // O primeiro ancestral com estilo é a `View` que envolve a pilha.
    let container = renderer.root.findByType("Stack").parent;
    while (!container.props.style) container = container.parent;
    expect(StyleSheet.flatten(container.props.style).paddingBottom).toBe(BOTTOM_INSET);
  });
});
