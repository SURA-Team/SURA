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

    expect(renderer.root.findAllByType(KeyboardAwareScrollView)).toHaveLength(1);
    expect(received.length).toBeGreaterThan(0);
    received.forEach((value) => expect(typeof value).toBe("function"));
  });
});
