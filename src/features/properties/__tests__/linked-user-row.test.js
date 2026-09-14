require("react-native-gesture-handler/jestSetup");

// Mocks oficiais das duas bibliotecas: sem a thread de UI no Jest, os worklets
// rodam como funções comuns.
jest.mock("react-native-worklets", () =>
  require("react-native-worklets/lib/module/mock"),
);
let mockReduceMotion = false;

jest.mock("react-native-reanimated", () => ({
  ...require("react-native-reanimated/mock"),
  // O mock oficial ainda não traz este hook.
  useReducedMotion: () => mockReduceMotion,
}));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const LinkedUserRow =
  require("@/features/properties/components/LinkedUserRow").default;
const { SWIPE_ACTION } = require("@/features/properties/linked-user-swipe");

const USER = Object.freeze({
  id: "property-1-user-1",
  name: "Ana Lacerda",
  cpf: "123.456.789-09",
  email: "ana.lacerda.1@redeandrade.com.br",
  sector: "Recepção",
});

function render(props) {
  let renderer;
  act(() => {
    renderer = create(
      React.createElement(LinkedUserRow, {
        onToggle: jest.fn(),
        selected: false,
        user: USER,
        ...props,
      }),
    );
  });
  return renderer;
}

/** O card tocável, pelo papel de acessibilidade — o tipo muda entre versões. */
function cardOf(renderer) {
  return renderer.root.findAll(
    (node) =>
      node.props.accessibilityRole === "checkbox" &&
      typeof node.props.onPress === "function",
  )[0];
}

function textsOf(renderer) {
  return renderer.root
    .findAllByType(Text)
    .map((node) => [].concat(node.props.children).join(""));
}

describe("LinkedUserRow", () => {
  it("seleciona com um toque", () => {
    const onToggle = jest.fn();
    const renderer = render({ onToggle });

    act(() => cardOf(renderer).props.onPress());

    expect(onToggle).toHaveBeenCalledWith(USER.id);
  });

  // Quem usa leitor de tela não arrasta: as mesmas duas ações ficam disponíveis
  // como ações de acessibilidade.
  it("oferece inativar e mover como ações de acessibilidade", () => {
    const onSwipeAction = jest.fn(() => true);
    const renderer = render({ onSwipeAction });
    const pressable = cardOf(renderer);

    expect(pressable.props.accessibilityActions.map((a) => a.name)).toEqual([
      SWIPE_ACTION.INACTIVATE,
      SWIPE_ACTION.MOVE,
    ]);

    act(() =>
      pressable.props.onAccessibilityAction({
        nativeEvent: { actionName: SWIPE_ACTION.MOVE },
      }),
    );

    expect(onSwipeAction).toHaveBeenCalledWith(USER.id, SWIPE_ACTION.MOVE);
  });

  it("não oferece as ações quando a tela não as trata", () => {
    const renderer = render();

    expect(
      cardOf(renderer).props.accessibilityActions,
    ).toBeUndefined();
  });

  it("mostra CPF e e-mail quando eles vêm do serviço", () => {
    const texts = textsOf(render());

    expect(texts).toContain(`CPF ${USER.cpf}`);
    expect(texts).toContain(USER.email);
  });

  it("não mostra CPF nem e-mail quando o serviço os omitiu", () => {
    const { cpf, email, ...publicUser } = USER;
    const texts = textsOf(render({ user: publicUser }));

    expect(texts.some((text) => text.includes(cpf))).toBe(false);
    expect(texts).not.toContain(email);
  });

  describe("demonstração do arrasto", () => {
    afterEach(() => {
      mockReduceMotion = false;
    });

    it("não roda sem ser pedida", () => {
      const onSwipeHintEnd = jest.fn();

      render({ onSwipeHintEnd, showSwipeHint: false });

      expect(onSwipeHintEnd).not.toHaveBeenCalled();
    });

    // Com redução de movimento o card não se mexe sozinho, mas a tela precisa
    // saber que a demonstração não vai acontecer para não pedir de novo.
    it("com redução de movimento, não anima e encerra na hora", () => {
      mockReduceMotion = true;
      const onSwipeHintEnd = jest.fn();

      render({ onSwipeHintEnd, showSwipeHint: true });

      expect(onSwipeHintEnd).toHaveBeenCalledTimes(1);
    });

    it("roda sem quebrar quando pedida", () => {
      expect(() =>
        render({ onSwipeHintEnd: jest.fn(), showSwipeHint: true }),
      ).not.toThrow();
    });
  });

  it("aceita trocar a ação aberta por arrasto sem quebrar", () => {
    const renderer = render({ swipedAction: SWIPE_ACTION.INACTIVATE });

    expect(() =>
      act(() =>
        renderer.update(
          React.createElement(LinkedUserRow, {
            onToggle: jest.fn(),
            selected: false,
            swipedAction: null,
            user: USER,
          }),
        ),
      ),
    ).not.toThrow();
  });
});
