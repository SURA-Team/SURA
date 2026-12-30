// Botão de ligar e desligar dos frames (ARQ 02.27, ARQ 02.28 e CHAT 22.09).
const React = require("react");
const { Platform, StyleSheet, Text, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const ToggleSwitch = require("@/components/ui/ToggleSwitch").default;

let renderer;

function render(props) {
  act(() => {
    renderer = create(
      React.createElement(ToggleSwitch, { accessibilityLabel: "Avisar por e-mail", ...props }),
    );
  });
}

const button = () =>
  renderer.root.findAll(
    (node) => node.props.accessibilityRole === "switch" && typeof node.props.onPress === "function",
  )[0];
// O botão e a bolinha, na ordem em que são desenhados.
const shapes = () =>
  button()
    .findAllByType(View)
    .map((node) => StyleSheet.flatten(node.props.style) ?? {})
    .filter((style) => style.backgroundColor);

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("ToggleSwitch", () => {
  it("ligado: roxo, com a bolinha branca dentro, à direita (ARQ 02.27)", () => {
    render({ value: true });
    const [track, thumb] = shapes();

    expect(track).toMatchObject({ width: 48, height: 28, padding: 3, backgroundColor: "#4A45C0" });
    expect(thumb).toMatchObject({
      width: 22,
      height: 22,
      backgroundColor: "#FFFFFF",
      alignSelf: "flex-end",
    });
  });

  it("desligado: cinza, com a bolinha branca dentro, à esquerda (ARQ 02.28)", () => {
    render({ value: false });
    const [track, thumb] = shapes();

    expect(track).toMatchObject({ width: 48, height: 28, padding: 3, backgroundColor: "#D2D5DB" });
    expect(thumb).toMatchObject({ width: 22, height: 22, backgroundColor: "#FFFFFF" });
    expect(thumb.alignSelf).toBeUndefined();
  });

  it.each([true, false])("o leitor de tela lê o estado (ligado: %s), também no navegador", (value) => {
    render({ value });

    expect(button().props).toMatchObject({
      accessibilityLabel: "Avisar por e-mail",
      accessibilityRole: "switch",
      accessibilityState: { checked: value, disabled: false },
      "aria-checked": value,
    });
  });

  it("o toque pede o valor contrário; desabilitado, fica esmaecido", () => {
    const onChange = jest.fn();
    render({ value: false, onChange });
    act(() => button().props.onPress());
    expect(onChange).toHaveBeenCalledWith(true);
    act(() => renderer.unmount());

    render({ value: true, onChange, disabled: true });
    expect(button().props.disabled).toBe(true);
    expect(button().props.accessibilityState).toEqual({ checked: true, disabled: true });
    expect(shapes()[0].opacity).toBe(0.45);
  });

  it("no Chat, tem 46 de largura e o texto embaixo (CHAT 22.09)", () => {
    render({ value: true, label: "Pode publicar", trackWidth: 46 });

    expect(shapes()[0]).toMatchObject({ width: 46, height: 28, borderRadius: 14 });
    const label = button().findByType(Text);
    expect(label.props.children).toBe("Pode publicar");
    expect(StyleSheet.flatten(label.props.style)).toMatchObject({ fontSize: 11, color: "#4D5461" });
  });

  it("no navegador, a barra de espaço também liga e desliga, menos com o botão desabilitado", () => {
    const replaced = jest.replaceProperty(Platform, "OS", "web");
    try {
      const onChange = jest.fn();
      render({ value: false, onChange });
      const preventDefault = jest.fn();

      act(() => button().props.onKeyDown({ key: "a", preventDefault }));
      act(() => button().props.onKeyUp({ key: "a" }));
      expect(preventDefault).not.toHaveBeenCalled();
      expect(onChange).not.toHaveBeenCalled();

      // Segurar a tecla repete o `onKeyDown`: nada muda até soltar, e a página não rola.
      act(() => button().props.onKeyDown({ key: " ", preventDefault }));
      act(() => button().props.onKeyDown({ key: " ", preventDefault }));
      expect(preventDefault).toHaveBeenCalledTimes(2);
      expect(onChange).not.toHaveBeenCalled();
      act(() => button().props.onKeyUp({ key: " " }));
      expect(onChange.mock.calls).toEqual([[true]]);
      act(() => renderer.unmount());

      render({ value: false, onChange, disabled: true });
      act(() => button().props.onKeyUp({ key: " " }));
      expect(onChange).toHaveBeenCalledTimes(1);
    } finally {
      replaced.restore();
    }
  });
});
