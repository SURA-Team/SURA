// Botão padrão conferido com os frames de todos os módulos (AJUSTE-004): nos botões de
// 48, Inter seminegrito 16/20, raio 12, contorno de 1,5 e vermelho #A9302D.
const React = require("react");
const { StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const {
  default: Button,
  BUTTON_SIZES,
  BUTTON_STYLES,
} = require("@/components/ui/Button");
const { colors, fontVariants } = require("@/theme");

let renderer;

function render(props) {
  act(() => {
    renderer = create(
      React.createElement(Button, { label: "Salvar", onPress: () => {}, ...props }),
    );
  });
}

const buttonStyle = () =>
  StyleSheet.flatten(
    renderer.root
      .find((node) => typeof node.props.style === "function")
      .props.style({ pressed: false }),
  );
const labelStyle = () => StyleSheet.flatten(renderer.root.findByType(Text).props.style);

afterEach(() => {
  act(() => renderer.unmount());
});

it.each(Object.values(BUTTON_SIZES))("o texto é Inter seminegrito no tamanho %s", (size) => {
  render({ size });

  expect(labelStyle()).toMatchObject(fontVariants.inter.semiBold);
});

it("o botão de 48 tem texto 16/20 e raio 12", () => {
  render({ size: BUTTON_SIZES.LARGE });

  expect(labelStyle()).toMatchObject({ fontSize: 16, lineHeight: 20 });
  expect(buttonStyle()).toMatchObject({ height: 48, borderRadius: 12 });
});

it("o texto do envio em andamento segue a mesma letra", () => {
  render({ size: BUTTON_SIZES.LARGE, loading: true, loadingLabel: "Salvando…" });

  expect(labelStyle()).toMatchObject({ ...fontVariants.inter.semiBold, lineHeight: 20 });
});

it.each([BUTTON_SIZES.LARGE, BUTTON_SIZES.MEDIUM, BUTTON_SIZES.SMALL])(
  "o contorno tem 1,5 no tamanho %s",
  (size) => {
    render({ size, buttonStyle: BUTTON_STYLES.OUTLINE });

    expect(buttonStyle()).toMatchObject({ borderWidth: 1.5, borderColor: colors.brand.primary });
  },
);

it("o botão destrutivo usa o vermelho dos frames (CHAT 22.17)", () => {
  render({ buttonStyle: BUTTON_STYLES.DANGER });

  expect(buttonStyle()).toMatchObject({ backgroundColor: "#A9302D", borderColor: "#A9302D" });
  expect(labelStyle().color).toBe(colors.text.onBrand);
});
