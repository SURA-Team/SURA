const React = require("react");
const { StyleSheet } = require("react-native");
const { SafeAreaInsetsContext } = require("react-native-safe-area-context");
const { act, create } = require("react-test-renderer");

// Barra de navegação de três botões do Android: 48 de área segura inferior.
const BOTTOM_INSET = 48;
const INSETS = { top: 24, right: 0, bottom: BOTTOM_INSET, left: 0 };

jest.mock("expo-router", () => {
  function Stack({ children, ...props }) {
    return require("react").createElement("Stack", props, children);
  }
  Stack.Screen = function Screen() {
    return null;
  };
  return { Stack };
});
jest.mock("@/features/chat/useRealtimeConnection", () => () => {});

const LAYOUTS = {
  properties: require("@/app/properties/_layout").default,
  sectors: require("@/app/sectors/_layout").default,
  "job-titles": require("@/app/job-titles/_layout").default,
  links: require("@/app/links/_layout").default,
  users: require("@/app/users/_layout").default,
  files: require("@/app/files/_layout").default,
  chat: require("@/app/chat/_layout").default,
};

const withInsets = (element, insets = INSETS) =>
  React.createElement(SafeAreaInsetsContext.Provider, { value: insets }, element);

function render(element) {
  let renderer;
  act(() => {
    renderer = create(withInsets(element));
  });

  return renderer;
}

/** O estilo da `View` que envolve a pilha: o primeiro ancestral com estilo. */
function frameStyleOf(renderer) {
  let container = renderer.root.findByType("Stack").parent;
  while (!container.props.style) container = container.parent;

  return StyleSheet.flatten(container.props.style);
}

// TASK-ORG-027: o conteúdo das telas termina acima da barra de navegação, e
// não por baixo dela, onde um toque aciona o sistema.
describe.each(Object.entries(LAYOUTS))("layout de %s", (_name, Layout) => {
  it("reserva a área segura inferior fora das telas", () => {
    expect(frameStyleOf(render(React.createElement(Layout))).paddingBottom).toBe(BOTTOM_INSET);
  });
});

// AJUSTE-039: no Expo Go de parte dos Androids, a área segura de baixo soma o teclado, e o
// campo de escrever, que já sobe com ele, daria um pulo.
it("no layout do Chat, o teclado aberto não aumenta o espaço reservado", () => {
  const layout = React.createElement(LAYOUTS.chat);
  const renderer = render(layout);
  act(() => renderer.update(withInsets(layout, { ...INSETS, bottom: BOTTOM_INSET + 294 })));

  expect(frameStyleOf(renderer).paddingBottom).toBe(BOTTOM_INSET);
});

// SPEC-038: em Tarefas, o espaço fica dentro de cada tela, para o branco da barra de
// botão chegar ao fim dela (TAR 38.11 a 38.15). O conteúdo continua acima da barra de
// navegação.
describe("layout de tarefas", () => {
  it("reserva a área segura inferior dentro das telas, uma vez só", () => {
    const TasksLayout = require("@/app/tasks/_layout").default;
    const renderer = render(React.createElement(TasksLayout));

    const stack = renderer.root.findByType("Stack");
    expect(StyleSheet.flatten(stack.props.screenOptions.contentStyle).paddingBottom).toBe(
      BOTTOM_INSET,
    );
    expect(frameStyleOf(renderer).paddingBottom).toBeUndefined();
  });

  it("a barra de botão pinta de branco o espaço abaixo dela, sem receber toque", () => {
    const { ActionBar } = require("@/features/chat/components/ChatParts");
    const { colors } = require("@/theme");
    const renderer = render(
      React.createElement(ActionBar, { action: { label: "Criar", onPress: () => {} } }),
    );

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
