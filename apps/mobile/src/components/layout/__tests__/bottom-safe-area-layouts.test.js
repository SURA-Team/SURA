const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");

// Barra de navegação de três botões do Android: 48 de área segura inferior.
const BOTTOM_INSET = 48;

jest.mock("expo-router", () => {
  function Stack({ children, ...props }) {
    return require("react").createElement("Stack", props, children);
  }
  Stack.Screen = function Screen() {
    return null;
  };
  return { Stack, router: { replace: jest.fn() }, useSegments: () => ["chat"] };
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

// SPEC-038: em Tarefas, o espaço fica dentro de cada tela, para o branco da barra de
// botão chegar ao fim dela (TAR 38.11 a 38.15). O conteúdo continua acima da barra de
// navegação.
describe("layout de tarefas", () => {
  it("reserva a área segura inferior dentro das telas, uma vez só", () => {
    const TasksLayout = require("@/app/tasks/_layout").default;
    let renderer;
    act(() => {
      renderer = create(React.createElement(TasksLayout));
    });

    const stack = renderer.root.findByType("Stack");
    expect(StyleSheet.flatten(stack.props.screenOptions.contentStyle).paddingBottom).toBe(
      BOTTOM_INSET,
    );
    let container = stack.parent;
    while (!container.props.style) container = container.parent;
    expect(StyleSheet.flatten(container.props.style).paddingBottom).toBeUndefined();
  });

  it("a barra de botão pinta de branco o espaço abaixo dela, sem receber toque", () => {
    const { ActionBar } = require("@/features/chat/components/ChatParts");
    const { colors } = require("@/theme");
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(ActionBar, { action: { label: "Criar", onPress: () => {} } }),
      );
    });

    const [fill] = renderer.root.findAll((node) => node.props.testID === "action-bar-fill");
    const style = StyleSheet.flatten(fill.props.style);
    expect(style).toMatchObject({
      position: "absolute",
      backgroundColor: colors.surface.default,
    });
    // Começa onde a barra termina, sem cobrir o botão.
    expect(style.top).toBeUndefined();
    expect(style.bottom).toBe(-style.height);
    expect(style.height).toBeGreaterThanOrEqual(BOTTOM_INSET);
    expect(fill.props.pointerEvents).toBe("none");
  });
});
