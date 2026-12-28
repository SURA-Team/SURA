jest.mock("expo-image", () => ({ Image: () => null }));

const { formatFileSize } = require("../PhotoField");
const { getInitials } = require("../Avatar");

describe("formatFileSize", () => {
  it("mostra MB com vírgula, como no PROP 02.5", () => {
    expect(formatFileSize(1.8 * 1024 * 1024)).toBe("1,8 MB");
  });

  it("mostra KB abaixo de 1 MB e nada sem tamanho", () => {
    expect(formatFileSize(820 * 1024)).toBe("820 KB");
    expect(formatFileSize(null)).toBe("");
  });
});

describe("PhotoField", () => {
  it("\"Adicionar foto\" segue o botão do frame da revisão (PROP 05.52)", () => {
    const React = require("react");
    const { StyleSheet, Text } = require("react-native");
    const { act, create } = require("react-test-renderer");
    const { default: PhotoField, PHOTO_FIELD_MODES } = require("../PhotoField");
    const { fontVariants } = require("@/theme");
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(PhotoField, { mode: PHOTO_FIELD_MODES.CREATE, onPick: () => {} }),
      );
    });

    const { style } = renderer.root.find((node) => typeof node.props.style === "function").props;
    expect(StyleSheet.flatten(style({ pressed: false }))).toMatchObject({
      borderRadius: 12,
      borderWidth: 1.5,
    });
    expect(StyleSheet.flatten(renderer.root.findByType(Text).props.style)).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 16,
      lineHeight: 20,
    });
  });
});

describe("getInitials", () => {
  it("usa o primeiro e o último nome", () => {
    expect(getInitials("Julio Souza")).toBe("JS");
    expect(getInitials("Marcos Vinícius Alencar")).toBe("MA");
    expect(getInitials("Ana")).toBe("A");
    expect(getInitials("")).toBe("");
  });
});

describe("avatarColor", () => {
  const { avatarColor } = require("../Avatar");
  const { colors } = require("@/theme");

  it("dá sempre a mesma cor da paleta dos frames PROP 09 e PROP 13 para o mesmo nome", () => {
    expect(colors.wireframe.avatarPalette).toContain(avatarColor("Fernanda Rocha"));
    expect(avatarColor("Fernanda Rocha")).toBe(avatarColor("Fernanda Rocha"));
    expect(colors.wireframe.avatarPalette).toContain(avatarColor(""));
  });
});

describe("letra do Avatar", () => {
  const React = require("react");
  const { StyleSheet, Text } = require("react-native");
  const { act, create } = require("react-test-renderer");
  const Avatar = require("../Avatar").default;

  function initialsOf(props) {
    let renderer;
    act(() => {
      renderer = create(React.createElement(Avatar, { name: "Ana Souza", ...props }));
    });
    return renderer.root.findByType(Text).props;
  }

  const fontSizeOf = (props) => StyleSheet.flatten(initialsOf(props).style).fontSize;

  it.each([
    [32, 16],
    [40, 18],
    [48, 24],
  ])("no colorido de %i, a letra é de %i, como nos frames", (size, fontSize) => {
    expect(fontSizeOf({ colored: true, size })).toBe(fontSize);
  });

  it("no lilás, a letra não muda", () => {
    expect(fontSizeOf({ size: 24 })).toBe(10);
    expect(fontSizeOf({ size: 48 })).toBe(12);
  });

  it("no colorido, as iniciais não quebram com a letra grande do sistema nem com letras largas", () => {
    const { allowFontScaling, style } = initialsOf({ colored: true, name: "Marcos Moura", size: 32 });

    expect(allowFontScaling).toBe(false);
    expect(StyleSheet.flatten(style)).toMatchObject({ width: 64, textAlign: "center" });
  });
});
