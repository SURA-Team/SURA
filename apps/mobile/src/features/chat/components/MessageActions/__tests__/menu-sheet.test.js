// A folha do menu da mensagem (AJUSTE-007; CHAT 30.01): altura ao abrir, opções que
// rolam com a barrinha e as reações paradas, e o puxar da barrinha. O gesto e a
// animação são os substitutos de `__mocks__`; as contas estão em `menu-height`.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Keyboard, Modal, Platform, ScrollView, StyleSheet, Text, View } = require("react-native");
const { GestureDetector } = require("react-native-gesture-handler");
const { SafeAreaInsetsContext } = require("react-native-safe-area-context");
const MessageActions = require("@/features/chat/components/MessageActions").default;
const ReactionRow = require("@/features/chat/components/MessageActions/reaction-row").default;

const MESSAGE = Object.freeze({ id: "m1", body: "Check-in às 15h.", author: { id: "u1", name: "Carlos Pereira" } });
const LABELS = ["Responder citando", "Copiar texto", "Fixar no topo", "Remover mensagem"];
const INSETS = { top: 47, right: 0, bottom: 34, left: 0 };

let renderer;
let onClose;

function render(props = {}) {
  onClose = jest.fn();
  act(() => {
    renderer = create(
      React.createElement(
        SafeAreaInsetsContext.Provider,
        { value: INSETS },
        React.createElement(MessageActions, {
          header: React.createElement(ReactionRow, { mine: null, onChoose: jest.fn() }),
          message: MESSAGE,
          onClose,
          preview: React.createElement(Text, null, MESSAGE.body),
          sections: [
            { id: "acoes", items: LABELS.map((label) => ({ id: label, icon: "copy", label, onPress: jest.fn() })) },
          ],
          ...props,
        }),
      ),
    );
  });
}

const byTestId = (testID) => renderer.root.findAllByProps({ testID }).at(-1);
const flat = (node) => StyleSheet.flatten(node.props.style);
const heightOf = () => flat(byTestId("message-actions-sheet")).maxHeight;
const pull = () => renderer.root.findByType(GestureDetector).props.gesture;

/** O que o aparelho mede: a tela, o topo parado e as opções. */
function measure({ screen = 844, top = 78, options = 560 } = {}) {
  const layout = (height) => ({ nativeEvent: { layout: { x: 0, y: 0, width: 390, height } } });
  act(() => byTestId("message-actions-overlay").props.onLayout(layout(screen)));
  act(() => byTestId("message-actions-top").props.onLayout(layout(top)));
  act(() => renderer.root.findByType(ScrollView).props.onContentSizeChange(390, options));
}

function drag(translationY, velocityY = 0) {
  act(() => pull().handlers.onStart());
  act(() => pull().handlers.onUpdate({ translationY }));
  act(() => pull().handlers.onEnd({ translationY, velocityY }));
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

it("abre com a altura do frame, e não com todas as opções de uma vez", () => {
  render();
  measure();

  // 333 do frame, mais os 2 pontos da barra de baixo que passam da margem dele.
  expect(heightOf()).toBe(335);
});

it("com poucas opções, fica do tamanho delas, e a barrinha não puxa", () => {
  render();
  measure({ options: 120 });

  expect(heightOf()).toBe(198);
  expect(pull().config.enabled).toBe(false);
});

it("as opções ficam na rolagem; a barrinha e as reações, fora dela", () => {
  render();

  const scroll = renderer.root.findByType(ScrollView);
  const labels = scroll.findAllByType(Text).map((node) => node.props.children);
  expect(labels).toEqual(LABELS);
  expect(scroll.findAllByType(ReactionRow)).toHaveLength(0);
  const top = byTestId("message-actions-top");
  expect(top.findAllByType(ReactionRow)).toHaveLength(1);
  expect(top.findAllByProps({ testID: "message-actions-handle" }).length).toBeGreaterThan(0);
});

it("a última opção para acima da barra de baixo do celular", () => {
  render();

  const padding = StyleSheet.flatten(renderer.root.findByType(ScrollView).props.contentContainerStyle).paddingBottom;
  expect(padding).toBe(INSETS.bottom);
});

it("puxar para cima mostra tudo; para baixo, volta à altura inicial", () => {
  render();
  measure();
  expect(pull().config.enabled).toBe(true);

  drag(-120);
  expect(heightOf()).toBe(638);

  drag(120);
  expect(heightOf()).toBe(335);
  expect(onClose).not.toHaveBeenCalled();
});

it("com opções demais, para perto do topo, sem entrar embaixo da barra do celular", () => {
  render();
  measure({ options: 1400 });

  drag(-120);
  expect(heightOf()).toBe(844 - INSETS.top - 8);
});

it("puxado, acompanha as opções que mudam de tamanho com o menu aberto", () => {
  render();
  measure();
  drag(-120);

  act(() => renderer.root.findByType(ScrollView).props.onContentSizeChange(390, 500));
  expect(heightOf()).toBe(578);
});

it("no celular, as reações também puxam; na web, só a faixa da barrinha", () => {
  const pullArea = () => renderer.root.findByType(GestureDetector);
  render();
  expect(pullArea().findAllByType(ReactionRow)).toHaveLength(1);
  act(() => renderer.unmount());

  jest.replaceProperty(Platform, "OS", "web");
  render();
  expect(pullArea().findAllByType(ReactionRow)).toHaveLength(0);
  expect(pullArea().findAllByProps({ testID: "message-actions-handle" }).length).toBeGreaterThan(0);
  expect(renderer.root.findAllByType(ReactionRow)).toHaveLength(1);
});

it("o toque fora fecha; o fundo é irmão da folha, para o leitor de tela alcançar as opções", () => {
  render();

  const backdrop = renderer.root.find(
    (node) => node.props.accessibilityLabel === "Fechar ações da mensagem" && typeof node.props.onPress === "function",
  );
  expect(backdrop.findAllByType(Text)).toHaveLength(0);
  const sheet = byTestId("message-actions-sheet");
  expect(sheet.props.accessibilityRole).toBe("menu");
  // Sem `accessible`, que juntaria as opções numa coisa só.
  expect(sheet.props.accessible).toBeUndefined();
  expect(sheet.findAll((node) => node.props.accessibilityRole === "menuitem" && node.props.onPress).length).toBeGreaterThan(0);

  act(() => backdrop.props.onPress());
  expect(onClose).toHaveBeenCalledTimes(1);
});

it("a mensagem fica acima da folha e deixa o toque passar para o fundo", () => {
  render();

  const preview = renderer.root.findAllByType(View).find((node) => node.props.pointerEvents === "none");
  expect(preview.findAllByType(Text).map((node) => node.props.children)).toEqual([MESSAGE.body]);
  expect(flat(preview)).toMatchObject({ flexShrink: 1, overflow: "hidden", paddingBottom: 12 });
});

it("ao abrir, recolhe o teclado, que cobriria a folha", () => {
  const dismiss = jest.spyOn(Keyboard, "dismiss").mockImplementation(() => {});
  render();

  act(() => renderer.root.findByType(Modal).props.onShow());
  expect(dismiss).toHaveBeenCalledTimes(1);
});
