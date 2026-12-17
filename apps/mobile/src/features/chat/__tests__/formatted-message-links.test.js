// Link no balão (SPEC-032, T015; cenário 1.3, CHAT 32.01): endereço `https`,
// `www.` e `[texto](https://…)` aparecem como link, e o toque abre o endereço
// no navegador por `WebBrowser.openBrowserAsync`. O toque no texto que não é
// link não chama nada.
jest.mock("expo-web-browser", () => ({ openBrowserAsync: jest.fn(() => Promise.resolve()) }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const WebBrowser = require("expo-web-browser");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;

let renderer;

beforeEach(() => {
  WebBrowser.openBrowserAsync.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

function renderBubble(body, isOwn = false) {
  act(() => {
    renderer = create(
      React.createElement(MessageBubble, {
        isOwn,
        message: { body, createdAt: "2026-12-14T12:25:00Z", author: { name: "Gerência" } },
      }),
    );
  });
}

const links = () =>
  renderer.root.findAll((node) => node.type === Text && node.props.accessibilityRole === "link");
const textNode = (text) =>
  renderer.root.findAll((node) => node.type === Text && node.props.children === text)[0];

describe("links no balão (cenário 1.3)", () => {
  it.each([
    ["https", "Manual: https://sura.test/manual", "https://sura.test/manual", "https://sura.test/manual"],
    ["www.", "Manual em www.sura.test/manual.", "www.sura.test/manual", "https://www.sura.test/manual"],
    [
      "[texto](https://…)",
      "Manual atualizado: [sura.redeandrade.com.br/manual](https://sura.test/manual)",
      "sura.redeandrade.com.br/manual",
      "https://sura.test/manual",
    ],
  ])("%s aparece como link sublinhado e abre no navegador", (_name, body, label, href) => {
    renderBubble(body);

    expect(links()).toHaveLength(1);
    const link = links()[0];
    expect(link.props.children).toBe(label);
    expect(StyleSheet.flatten(link.props.style).textDecorationLine).toBe("underline");

    act(() => link.props.onPress());
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledTimes(1);
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledWith(href);
  });

  it("no balão enviado o link também abre (CHAT 32.01)", () => {
    renderBubble("Manual atualizado: https://sura.test/manual", true);

    act(() => links()[0].props.onPress());
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledWith("https://sura.test/manual");
  });

  it("o texto que não é link não é tocável e não chama o navegador", () => {
    renderBubble("Manual: https://sura.test/manual hoje");

    const plain = textNode("Manual: ");
    expect(plain.props.onPress).toBeUndefined();
    const tappable = renderer.root.findAll((node) => node.type === Text && node.props.onPress);
    expect(tappable).toHaveLength(1);
    expect(WebBrowser.openBrowserAsync).not.toHaveBeenCalled();
  });

  it("mensagem sem link não tem nada tocável", () => {
    renderBubble("**Atenção:** sem link aqui");

    expect(links()).toHaveLength(0);
    expect(renderer.root.findAll((node) => node.type === Text && node.props.onPress)).toHaveLength(0);
  });
});
