// Folha inferior com alça, título, "x", rolagem e rodapé (SPEC-015, research D9;
// USR 15.06 a 15.08 e 15.20).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Keyboard, Modal, ScrollView, StyleSheet, Text } = require("react-native");
const BottomSheet = require("@/components/ui/BottomSheet").default;

let renderer;

function render(props = {}) {
  const element = React.createElement(
    BottomSheet,
    { visible: true, title: "Filtrar usuários", onClose: jest.fn(), ...props },
    React.createElement(Text, null, "Conteúdo"),
  );
  act(() => {
    if (renderer) renderer.update(element);
    else renderer = create(element);
  });
}

const byTestId = (testID) => renderer.root.findAllByProps({ testID })[0];
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const flat = (node) => StyleSheet.flatten(node.props.style);

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = undefined;
  jest.restoreAllMocks();
});

describe("BottomSheet", () => {
  it("mostra o título como cabeçalho, o conteúdo na rolagem e o rodapé fora dela", () => {
    render({ footer: React.createElement(Text, null, "Ver 4 usuários") });

    const title = renderer.root.findByProps({ children: "Filtrar usuários" });
    expect(title.props.accessibilityRole).toBe("header");

    const scroll = renderer.root.findByType(ScrollView);
    const inScroll = scroll.findAllByType(Text).map((node) => node.props.children);
    expect(inScroll).toEqual(["Conteúdo"]);
    expect(texts()).toContain("Ver 4 usuários");
  });

  it("numa janela larga, para em 720 e fica no meio", () => {
    render();

    expect(flat(byTestId("bottom-sheet"))).toMatchObject({
      width: "100%",
      maxWidth: 720,
      alignSelf: "center",
    });
  });

  it("fechada, não mostra nada", () => {
    render({ visible: false });

    expect(renderer.root.findAllByType(Text)).toHaveLength(0);
  });

  it("fecha pelo \"x\", pelo toque fora e pelo voltar do aparelho", () => {
    const onClose = jest.fn();
    render({ onClose });

    const close = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Fechar" && node.props.onPress,
    )[0];
    expect(close.props.accessibilityRole).toBe("button");
    expect(flat({ props: { style: close.props.style({ pressed: false }) } })).toMatchObject({
      width: 44,
      height: 44,
    });

    act(() => close.props.onPress());
    act(() => byTestId("bottom-sheet-backdrop").props.onPress());
    act(() => renderer.root.findByType(Modal).props.onRequestClose());

    expect(onClose).toHaveBeenCalledTimes(3);
  });

  it("prende o leitor de tela na folha e deixa o fundo fora da leitura", () => {
    render();

    expect(byTestId("bottom-sheet").props.accessibilityViewIsModal).toBe(true);
    expect(byTestId("bottom-sheet-backdrop").props.accessible).toBe(false);
    // O conteúdo não fica dentro do fundo tocável.
    expect(byTestId("bottom-sheet-backdrop").findAllByType(Text)).toHaveLength(0);
  });

  it("sobe com o teclado, volta quando ele fecha e recomeça a cada abertura", () => {
    const handlers = {};
    jest.spyOn(Keyboard, "addListener").mockImplementation((name, handler) => {
      handlers[name] = handler;
      return { remove: jest.fn() };
    });
    render();

    act(() => {
      byTestId("bottom-sheet-overlay").props.onLayout({
        nativeEvent: { layout: { x: 0, y: 0, width: 390, height: 844 } },
      });
    });
    act(() => handlers.keyboardWillShow({ endCoordinates: { screenY: 508, height: 336 } }));
    expect(flat(byTestId("bottom-sheet-overlay")).paddingBottom).toBe(336);
    expect(flat(byTestId("bottom-sheet")).maxHeight).toBe(844 - 336 - 8);

    act(() => handlers.keyboardWillHide({ endCoordinates: { screenY: 844, height: 0 } }));
    expect(flat(byTestId("bottom-sheet-overlay")).paddingBottom).toBeUndefined();
    expect(flat(byTestId("bottom-sheet")).maxHeight).toBe("90%");

    act(() => handlers.keyboardWillShow({ endCoordinates: { screenY: 508, height: 336 } }));
    render({ visible: false });
    render({ visible: true });
    expect(flat(byTestId("bottom-sheet-overlay")).paddingBottom).toBeUndefined();
  });

  it("não sobe quando a janela já encolheu com o teclado", () => {
    const handlers = {};
    jest.spyOn(Keyboard, "addListener").mockImplementation((name, handler) => {
      handlers[name] = handler;
      return { remove: jest.fn() };
    });
    render();

    act(() => {
      byTestId("bottom-sheet-overlay").props.onLayout({
        nativeEvent: { layout: { x: 0, y: 0, width: 390, height: 508 } },
      });
    });
    act(() => handlers.keyboardWillShow({ endCoordinates: { screenY: 508, height: 336 } }));

    expect(flat(byTestId("bottom-sheet-overlay")).paddingBottom).toBeUndefined();
  });
});
