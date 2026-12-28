// Avisos das telas de Vínculos (VINC 08.10, 08.21 e 08.22; D16 da SPEC-008).
const React = require("react");
const { act, create } = require("react-test-renderer");
const InlineAlert = require("@/components/ui/InlineAlert").default;
const LinkToast = require("../components/LinkToast").default;
const { LINK_TOAST_DURATION_MS } = require("../components/LinkToast");

function render(element) {
  let renderer;
  act(() => {
    renderer = create(element);
  });
  return renderer;
}

describe("LinkToast", () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it("mostra a mensagem e pede para sair depois do tempo", () => {
    const onHide = jest.fn();
    const renderer = render(React.createElement(LinkToast, { message: "Alterações salvas.", onHide }));

    expect(renderer.root.findAllByProps({ children: "Alterações salvas." }).length).toBeGreaterThan(0);
    act(() => jest.advanceTimersByTime(LINK_TOAST_DURATION_MS - 1));
    expect(onHide).not.toHaveBeenCalled();
    act(() => jest.advanceTimersByTime(1));
    expect(onHide).toHaveBeenCalledTimes(1);
    act(() => renderer.unmount());
  });

  it("sem mensagem, não mostra nada", () => {
    expect(render(React.createElement(LinkToast, { message: null, onHide: jest.fn() })).toJSON()).toBeNull();
  });
});

describe("InlineAlert com ação", () => {
  it("mostra o botão de texto só com `action`", () => {
    const onPress = jest.fn();
    const buttons = (renderer) =>
      renderer.root.findAll(
        (node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function",
      );
    const renderer = render(
      React.createElement(InlineAlert, { title: "x", action: { label: "Tentar novamente", onPress } }),
    );

    act(() => buttons(renderer)[0].props.onPress());
    expect(onPress).toHaveBeenCalledTimes(1);
    expect(buttons(render(React.createElement(InlineAlert, { title: "x" })))).toHaveLength(0);
  });
});
