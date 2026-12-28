// Faixa de "Sem internet" com "Tentar novamente" (USR 15.35 e 15.55).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const OfflineRetryBanner = require("../components/OfflineRetryBanner").default;

const MESSAGE = "Sem internet. O convite não foi enviado. O que você preencheu continua aqui.";

describe("OfflineRetryBanner", () => {
  it("mostra o texto da tela e repete pelo botão", () => {
    const onRetry = jest.fn();
    let renderer;
    act(() => {
      renderer = create(React.createElement(OfflineRetryBanner, { message: MESSAGE, onRetry }));
    });

    expect(renderer.root.findAllByType(Text).map((node) => node.props.children)).toEqual([
      MESSAGE,
      "Tentar novamente",
    ]);
    expect(renderer.root.findByType(Icon).props.name).toBe("wifi-off");

    const banner = renderer.toJSON();
    expect(banner.props.accessibilityRole).toBe("alert");
    expect(banner.props.accessibilityLiveRegion).toBe("polite");
    expect(StyleSheet.flatten(banner.props.style).backgroundColor).toBe("#4D5461");

    const button = renderer.root.findAll(
      (node) =>
        node.props.accessibilityRole === "button" && typeof node.props.onPress === "function",
    )[0];
    act(() => button.props.onPress());
    expect(onRetry).toHaveBeenCalledTimes(1);
  });
});
