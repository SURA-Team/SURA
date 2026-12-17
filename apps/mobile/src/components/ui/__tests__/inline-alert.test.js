// Ação opcional no aviso (SPEC-015, research D9; USR 15.14 e 15.34).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const {
  default: InlineAlert,
  ALERT_APPEARANCES,
  ALERT_TONES,
} = require("@/components/ui/InlineAlert");
const { colors } = require("@/theme");

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(InlineAlert, props));
  });
  return renderer;
}

const buttons = (renderer) =>
  renderer.root.findAll(
    (node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function",
  );
const flat = (node) => StyleSheet.flatten(node.props.style);
const container = (renderer) => renderer.toJSON();
const textStyle = (renderer, text) =>
  flat(renderer.root.findAllByType(Text).find((node) => node.props.children === text));

describe("InlineAlert sem ação", () => {
  it("continua como antes, com borda, texto escuro e nenhum botão", () => {
    const renderer = render({
      tone: ALERT_TONES.DANGER,
      title: "Não foi possível",
      description: "Tente mais tarde.",
    });

    expect(buttons(renderer)).toHaveLength(0);
    expect(flat(container(renderer))).toEqual({
      flexDirection: "row",
      alignItems: "flex-start",
      gap: 10,
      padding: 12,
      borderWidth: 1,
      borderRadius: 8,
      backgroundColor: colors.status.dangerBackground,
      borderColor: colors.status.dangerBorder,
    });
    expect(textStyle(renderer, "Não foi possível")).toMatchObject({
      fontSize: 14,
      color: colors.text.input,
    });
    expect(textStyle(renderer, "Tente mais tarde.").color).toBe(colors.text.secondary);
    expect(renderer.root.findByType(Icon).props.color).toBe(colors.status.danger);
  });
});

describe("InlineAlert com ação, nos frames de Usuários", () => {
  it("mostra a ação como botão e chama onPress uma vez por toque", () => {
    const onPress = jest.fn();
    const renderer = render({
      tone: ALERT_TONES.DANGER,
      title: "Não foi possível enviar o convite",
      description: "O convite não foi enviado. O que você preencheu continua aqui.",
      action: { label: "Tentar novamente", onPress },
      appearance: ALERT_APPEARANCES.USERS,
    });

    const [button] = buttons(renderer);
    expect(button.findByType(Text).props.children).toBe("Tentar novamente");

    act(() => button.props.onPress());
    expect(onPress).toHaveBeenCalledTimes(1);
  });

  it("no erro, fica sem borda e com o texto em vermelho (USR 15.34)", () => {
    const renderer = render({
      tone: ALERT_TONES.DANGER,
      title: "Título",
      description: "Descrição",
      action: { label: "Tentar novamente", onPress: jest.fn() },
      appearance: ALERT_APPEARANCES.USERS,
    });

    expect(flat(container(renderer))).toMatchObject({
      borderWidth: 0,
      borderRadius: 12,
      backgroundColor: "#FDECEB",
    });
    expect(textStyle(renderer, "Título")).toMatchObject({ fontSize: 14, color: "#B3261E" });
    expect(textStyle(renderer, "Descrição")).toMatchObject({ fontSize: 13, color: "#B3261E" });
    expect(container(renderer).props.accessibilityRole).toBe("alert");
  });

  it("só com o título, usa a frase de 13 do USR 15.14", () => {
    const renderer = render({
      tone: ALERT_TONES.DANGER,
      title: "Não foi possível carregar mais itens.",
      action: { label: "Tentar novamente", onPress: jest.fn() },
      appearance: ALERT_APPEARANCES.USERS,
    });

    expect(textStyle(renderer, "Não foi possível carregar mais itens.").fontSize).toBe(13);
  });
});

describe("InlineAlert com ação, no desenho padrão", () => {
  it("mantém a borda e o texto escuro do PROP 09.27", () => {
    const renderer = render({
      tone: ALERT_TONES.DANGER,
      title: "Serviço indisponível",
      description: "O sistema não respondeu.",
      action: { label: "Tentar novamente", onPress: jest.fn() },
    });

    expect(flat(container(renderer))).toMatchObject({ borderWidth: 1, borderRadius: 8 });
    expect(textStyle(renderer, "Serviço indisponível").color).not.toBe("#B3261E");
    expect(buttons(renderer)).toHaveLength(1);
  });
});
