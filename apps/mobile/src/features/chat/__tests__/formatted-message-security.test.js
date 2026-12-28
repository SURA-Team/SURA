// Segurança da exibição da mensagem formatada (SPEC-032, T016; cenário 1.6,
// FR-003, SC-002).
//
// Verificação estática: nenhum arquivo do Chat desenha a mensagem como HTML,
// nem por `WebView` nem por `dangerouslySetInnerHTML`. O leitor de marcação
// (`markdown/index.js`) devolve só texto e links `http` e `https`, conferido
// pelo arquivo de casos comum (T011). O balão desenhado com `<script>`,
// `javascript:`, `data:` e `<img onerror>` mostra tudo como texto, sem link e
// sem chamar o navegador (T024 e T025).
jest.mock("expo-web-browser", () => ({ openBrowserAsync: jest.fn(() => Promise.resolve()) }));

const fs = require("fs");
const path = require("path");
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const WebBrowser = require("expo-web-browser");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const FormattedText = require("@/features/chat/components/FormattedText").default;
const { isSafeHref, openLink } = require("@/features/chat/components/FormattedText");

// A pasta do Chat, a partir do leitor de marcação, que mora nela.
const CHAT_DIR = path.dirname(path.dirname(require.resolve("../markdown")));
const SOURCE = /\.(js|jsx|ts|tsx)$/;

function sourceFiles(dir) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((entry) => {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) return entry.name === "__tests__" ? [] : sourceFiles(full);
    return SOURCE.test(entry.name) ? [full] : [];
  });
}

const files = sourceFiles(CHAT_DIR);

describe("nenhum arquivo do Chat desenha HTML (FR-003, SC-002)", () => {
  it("encontra os arquivos do Chat", () => {
    expect(files.length).toBeGreaterThan(0);
    expect(files.some((file) => file.endsWith(path.join("markdown", "index.js")))).toBe(true);
  });

  it.each(files.map((file) => [path.relative(CHAT_DIR, file), file]))(
    "%s não importa react-native-webview nem usa dangerouslySetInnerHTML",
    (_name, file) => {
      const source = fs.readFileSync(file, "utf8");

      expect(source).not.toMatch(/react-native-webview/);
      expect(source).not.toMatch(/dangerouslySetInnerHTML/);
    },
  );
});

describe("conteúdo executável aparece como texto (cenário 1.6)", () => {
  let renderer;

  beforeEach(() => {
    WebBrowser.openBrowserAsync.mockClear();
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
  });

  function collect(node) {
    return node.children.map((child) => (typeof child === "string" ? child : collect(child))).join("");
  }

  it.each([
    ["<script>", "<script>alert(1)</script>"],
    ["javascript:", "[clique](javascript:alert(1))"],
    ["javascript: maiúsculo", "[clique](JavaScript:alert(1))"],
    ["data:", "data:text/html,<script>alert(1)</script>"],
    ["data: em link", "[abrir](data:text/html,<script>alert(1)</script>)"],
    ["<img onerror>", '<img src="x" onerror="alert(1)">'],
  ])("%s aparece como foi escrito, sem link", (_name, body) => {
    act(() => {
      renderer = create(
        React.createElement(MessageBubble, {
          isOwn: false,
          message: { body, createdAt: "2026-12-14T12:00:00Z", author: { name: "Gerência" } },
        }),
      );
    });

    const outer = renderer.root.findByType(FormattedText).findAllByType(Text)[0];
    expect(collect(outer)).toBe(body);
    const tappable = renderer.root.findAll(
      (node) => node.type === Text && (node.props.onPress || node.props.accessibilityRole === "link"),
    );
    expect(tappable).toHaveLength(0);
    expect(WebBrowser.openBrowserAsync).not.toHaveBeenCalled();
  });

  it("só http e https chegam ao navegador", () => {
    for (const href of ["javascript:alert(1)", "data:text/html,x", "file:///etc/passwd", "intent://x", "", null]) {
      expect(isSafeHref(href)).toBe(false);
      openLink(href);
    }
    expect(WebBrowser.openBrowserAsync).not.toHaveBeenCalled();

    openLink("https://sura.test");
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledWith("https://sura.test");
  });
});
