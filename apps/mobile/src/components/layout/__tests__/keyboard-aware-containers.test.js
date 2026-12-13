const React = require("react");
const { ScrollView, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const KeyboardAwareScrollView =
  require("@/components/layout/KeyboardAwareScrollView").default;
const KeyboardAwareFlatList =
  require("@/components/layout/KeyboardAwareFlatList").default;
const {
  useKeyboardFocus,
} = require("@/components/layout/KeyboardAwareScrollView/KeyboardFocusContext");

function render(element) {
  let renderer;
  act(() => {
    renderer = create(element);
  });
  return renderer;
}

/** Guarda o que um input receberia do contexto. */
function FocusProbe({ onRender }) {
  onRender(useKeyboardFocus());
  return React.createElement(Text, null, "campo");
}

describe("KeyboardAwareScrollView", () => {
  // Uma `FlatList` sempre manda estes três handlers. Se eles substituíssem os do
  // container, a lista funcionaria e a centralização pararia em silêncio.
  it("chama os handlers de quem usa sem perder os seus", () => {
    const onLayout = jest.fn();
    const onContentSizeChange = jest.fn();
    const onScroll = jest.fn();

    const renderer = render(
      React.createElement(KeyboardAwareScrollView, {
        onContentSizeChange,
        onLayout,
        onScroll,
      }),
    );
    const scrollView = renderer.root.findByType(ScrollView);

    // Se a rolagem recebesse a função de quem usa, a do container teria sido
    // descartada — era o que acontecia antes.
    expect(scrollView.props.onLayout).not.toBe(onLayout);
    expect(scrollView.props.onContentSizeChange).not.toBe(onContentSizeChange);
    expect(scrollView.props.onScroll).not.toBe(onScroll);

    const layoutEvent = { nativeEvent: { layout: { height: 300 } } };
    const scrollEvent = { nativeEvent: { contentOffset: { y: 40 } } };

    act(() => {
      scrollView.props.onLayout(layoutEvent);
      scrollView.props.onContentSizeChange(320, 900);
      scrollView.props.onScroll(scrollEvent);
    });

    expect(onLayout).toHaveBeenCalledWith(layoutEvent);
    expect(onContentSizeChange).toHaveBeenCalledWith(320, 900);
    expect(onScroll).toHaveBeenCalledWith(scrollEvent);
  });

  // Medidas reais do Pixel 8 na etapa Dados do autocadastro (SPEC-017): o
  // `onLayout` da rolagem ainda trazia a altura sem teclado (654) quando a
  // medição já via a rolagem encolhida (342). Limitar pela altura antiga parava
  // em 286 e deixava o Telefone atrás da barra fixa do rodapé.
  it("limita a rolagem pela altura medida, não pela do último layout", () => {
    const { Keyboard } = require("react-native");
    const listeners = {};
    const addListener = jest
      .spyOn(Keyboard, "addListener")
      .mockImplementation((name, handler) => {
        listeners[name] = handler;
        return { remove: jest.fn() };
      });
    const scrollTo = jest.fn();
    let registerFocus;

    try {
      let renderer;
      act(() => {
        renderer = create(
          React.createElement(
            KeyboardAwareScrollView,
            null,
            React.createElement(FocusProbe, {
              onRender: (value) => {
                registerFocus = value;
              },
            }),
          ),
        );
      });
      const scrollView = renderer.root.findByType(ScrollView);
      // A rolagem do Jest é um mock de classe: as medidas vão na instância.
      scrollView.instance.scrollTo = scrollTo;
      scrollView.instance.measureInWindow = (callback) =>
        callback(0, 112, 411, 342);
      const input = {
        measureInWindow: (callback) => callback(0, 624, 363, 46),
      };

      act(() => {
        scrollView.props.onLayout({ nativeEvent: { layout: { height: 654 } } });
        registerFocus(input);
        listeners.keyboardDidShow({
          endCoordinates: { screenY: 578, height: 312 },
        });
        scrollView.props.onContentSizeChange(411, 941);
      });

      // Centro do campo (647) menos o centro visível (112 + 342 / 2 = 283).
      expect(scrollTo).toHaveBeenCalledWith({ y: 364, animated: true });
    } finally {
      addListener.mockRestore();
    }
  });

  it("entrega o contexto de foco aos campos de dentro", () => {
    let registerFocus;

    render(
      React.createElement(
        KeyboardAwareScrollView,
        null,
        React.createElement(FocusProbe, {
          onRender: (value) => {
            registerFocus = value;
          },
        }),
      ),
    );

    expect(typeof registerFocus).toBe("function");
  });
});

describe("KeyboardAwareFlatList", () => {
  it("rola pelo container, então os campos da lista recebem o contexto", () => {
    const received = [];

    const renderer = render(
      React.createElement(KeyboardAwareFlatList, {
        ListHeaderComponent: React.createElement(FocusProbe, {
          onRender: (value) => received.push(value),
        }),
        data: [{ id: "1" }, { id: "2" }],
        keyExtractor: (item) => item.id,
        renderItem: () => React.createElement(Text, null, "item"),
      }),
    );

    expect(renderer.root.findAllByType(KeyboardAwareScrollView)).toHaveLength(
      1,
    );
    expect(received.length).toBeGreaterThan(0);
    received.forEach((value) => expect(typeof value).toBe("function"));
  });
});
