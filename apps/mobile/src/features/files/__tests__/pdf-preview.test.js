// Teste do visualizador de PDF (SPEC-001, T071; plano, M4; pesquisa R10), com a
// WebView e a página local simuladas. A página de verdade foi conferida num
// navegador sem cabeça; no aparelho, a verificação é manual (T072).
const mockInjected = [];

jest.mock("react-native-webview", () => {
  const React = require("react");
  return {
    WebView: React.forwardRef(function MockWebView(props, ref) {
      React.useImperativeHandle(ref, () => ({
        injectJavaScript: (code) => mockInjected.push(code),
      }));
      return React.createElement("WebView", props);
    }),
  };
});
jest.mock("@/features/files/components/PdfPreview/viewer-page", () => ({
  loadViewerPage: jest.fn(async () => "<html>visualizador</html>"),
}));
jest.mock("@/features/files/components/PdfPreview/viewer-page.web", () => ({
  loadViewerPage: jest.fn(async () => "<html>visualizador</html>"),
}));
jest.mock("@/services/files/files-service", () => ({
  downloadFileBytes: jest.fn(),
}));

const { Buffer } = require("node:buffer");
const { execFileSync } = require("node:child_process");
const { readFileSync } = require("node:fs");
const { join } = require("node:path");
const { pathToFileURL } = require("node:url");
const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { downloadFileBytes } = require("@/services/files/files-service");
const PdfPreview = require("@/features/files/components/PdfPreview/index").default;
const {
  CHUNK_BYTES,
  isViewerRequest,
} = require("@/features/files/components/PdfPreview/index");

const URL = "https://armazenamento.exemplo/arquivo.pdf?assinatura=abc";
// Raiz do aplicativo, onde ficam `scripts/` e `assets/`.
const APP_ROOT = join(require.resolve("../../../../package.json"), "..");

let renderer;
let onError;

async function flush() {
  for (let index = 0; index < 4; index += 1) {
    await act(async () => {});
  }
}

async function render(Component = PdfPreview, url = URL) {
  await act(async () => {
    renderer = create(
      React.createElement(Component, { url, label: "Pré-visualização de Manual", onError }),
    );
  });
  await flush();
}

function webView() {
  return renderer.root.findAllByType("WebView")[0];
}

async function message(data) {
  await act(async () => {
    webView().props.onMessage({ nativeEvent: { data: JSON.stringify(data) } });
  });
}

function texts() {
  return renderer.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));
}

/** Bytes que a página recebeu, juntando as partes em base64. */
function receivedBytes() {
  const parts = mockInjected
    .map((code) => /window\.suraPdf\.append\("([^"]*)"\)/.exec(code)?.[1])
    .filter(Boolean);
  return Buffer.concat(parts.map((part) => Buffer.from(part, "base64")));
}

function bytes(length) {
  const result = new Uint8Array(length);
  for (let index = 0; index < length; index += 1) result[index] = (index * 7) % 256;
  return result;
}

beforeEach(() => {
  mockInjected.length = 0;
  onError = jest.fn();
  downloadFileBytes.mockReset();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("visualizador de PDF no aparelho (US4-c1, ARQ 01.24)", () => {
  it("baixa pela URL assinada e abre a página local sem cache nem acesso a arquivos", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    await render();

    expect(downloadFileBytes).toHaveBeenCalledWith(URL, { signal: expect.any(Object) });
    const props = webView().props;
    expect(props.source).toEqual({ html: "<html>visualizador</html>" });
    expect(props.accessibilityLabel).toBe("Pré-visualização de Manual");
    expect(props.cacheEnabled).toBe(false);
    expect(props.cacheMode).toBe("LOAD_NO_CACHE");
    expect(props.incognito).toBe(true);
    expect(props.domStorageEnabled).toBe(false);
    expect(props.allowFileAccess).toBe(false);
    expect(props.allowFileAccessFromFileURLs).toBe(false);
    expect(props.allowUniversalAccessFromFileURLs).toBe(false);
    expect(props.setSupportMultipleWindows).toBe(false);
    expect(props.allowsLinkPreview).toBe(false);
  });

  it("não navega para fora da página local, nem pelo navegador do aparelho", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    await render();

    expect(webView().props.onShouldStartLoadWithRequest).toBe(isViewerRequest);
    expect(isViewerRequest({ url: "about:blank" })).toBe(true);
    expect(isViewerRequest({ url: URL })).toBe(false);
    expect(isViewerRequest({ url: "https://site.exemplo" })).toBe(false);
    expect(isViewerRequest({ url: "file:///data/arquivo.pdf" })).toBe(false);
  });

  it("entrega os bytes em partes, a pedido da página, e os descarta depois", async () => {
    const document = bytes(CHUNK_BYTES + 1000);
    downloadFileBytes.mockResolvedValue(document);
    await render();

    await message({ type: "next" });
    await message({ type: "next" });
    expect(mockInjected.filter((code) => code.includes("append"))).toHaveLength(2);
    expect(mockInjected.some((code) => code.includes("open"))).toBe(false);

    await message({ type: "next" });
    expect(mockInjected[mockInjected.length - 1]).toContain("window.suraPdf.open()");
    expect(Buffer.compare(receivedBytes(), Buffer.from(document))).toBe(0);

    // Entregue, o documento não fica na memória do aplicativo: outro pedido não
    // envia nada.
    const sent = mockInjected.length;
    await message({ type: "next" });
    expect(mockInjected).toHaveLength(sent);
  });

  it("mostra o carregamento e depois \"Página X de N\"", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    await render();

    expect(
      renderer.root.findAll((node) => node.props.accessibilityLabel === "Carregando arquivo").length,
    ).toBeGreaterThan(0);
    await message({ type: "page", page: 2, pages: 3 });

    expect(texts()).toContain("Página 2 de 3");
    expect(
      renderer.root.findAll((node) => node.props.accessibilityLabel === "Carregando arquivo"),
    ).toHaveLength(0);
  });

  it("ignora mensagem que não é da página e posição inválida", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    await render();

    await act(async () => {
      webView().props.onMessage({ nativeEvent: { data: "texto solto" } });
    });
    await message({ type: "page", page: 4, pages: 3 });

    expect(texts().some((text) => text.startsWith("Página"))).toBe(false);
    expect(onError).not.toHaveBeenCalled();
  });

  it("avisa a falha quando o documento não abre, o download falha ou a WebView cai", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    await render();
    await message({ type: "failed", reason: "InvalidPDFException" });
    expect(onError).toHaveBeenCalledTimes(1);

    await act(async () => {
      webView().props.onError({ nativeEvent: {} });
      webView().props.onRenderProcessGone({ nativeEvent: {} });
      webView().props.onContentProcessDidTerminate({ nativeEvent: {} });
    });
    expect(onError).toHaveBeenCalledTimes(4);
    act(() => renderer.unmount());

    onError = jest.fn();
    downloadFileBytes.mockRejectedValue(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));
    await render();
    expect(onError).toHaveBeenCalledTimes(1);
    expect(webView()).toBeUndefined();
  });

  it("interrompe o download e descarta os bytes ao sair da tela, como ao expirar o acesso", async () => {
    let signal;
    downloadFileBytes.mockImplementation((url, options) => {
      signal = options.signal;
      return new Promise(() => {});
    });
    await render();
    expect(signal.aborted).toBe(false);

    act(() => renderer.unmount());
    renderer = null;
    expect(signal.aborted).toBe(true);
    expect(onError).not.toHaveBeenCalled();
  });

  it("não tem barra de ferramentas nem \"baixar\" (FR-019)", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    await render();
    await message({ type: "page", page: 1, pages: 1 });

    expect(texts().some((text) => /baixar|download|imprimir/i.test(text))).toBe(false);
    expect(renderer.root.findAll((node) => typeof node.props.onPress === "function")).toHaveLength(0);
  });
});

describe("visualizador de PDF na web (US4-c1)", () => {
  const PdfPreviewWeb = require("@/features/files/components/PdfPreview/index.web").default;
  let listeners;
  let originalAdd;
  let originalRemove;

  beforeEach(() => {
    listeners = new Set();
    originalAdd = window.addEventListener;
    originalRemove = window.removeEventListener;
    window.addEventListener = (type, listener) => type === "message" && listeners.add(listener);
    window.removeEventListener = (type, listener) => listeners.delete(listener);
  });

  afterEach(() => {
    // Desmonta antes de devolver o `window`: a limpeza remove o ouvinte.
    act(() => renderer?.unmount());
    renderer = null;
    window.addEventListener = originalAdd;
    window.removeEventListener = originalRemove;
  });

  it("abre a página num iframe isolado e transfere os bytes só para ele", async () => {
    downloadFileBytes.mockResolvedValue(bytes(10));
    const page = { postMessage: jest.fn() };
    await act(async () => {
      renderer = create(
        React.createElement(PdfPreviewWeb, { url: URL, label: "Pré-visualização de Manual", onError }),
        { createNodeMock: (element) => (element.type === "iframe" ? { contentWindow: page } : null) },
      );
    });
    await flush();

    const frame = renderer.root.findAllByType("iframe")[0];
    expect(frame.props.sandbox).toBe("allow-scripts");
    expect(frame.props.srcDoc).toBe("<html>visualizador</html>");
    expect(frame.props.referrerPolicy).toBe("no-referrer");
    expect(frame.props.title).toBe("Pré-visualização de Manual");

    const send = async (source, data) => {
      await act(async () => {
        listeners.forEach((listener) => listener({ source, data: JSON.stringify(data) }));
      });
    };

    // Mensagem de outra janela não recebe nada.
    await send({}, { type: "next" });
    expect(page.postMessage).not.toHaveBeenCalled();

    await send(page, { type: "next" });
    expect(page.postMessage).toHaveBeenCalledTimes(1);
    const [buffer, target, transfer] = page.postMessage.mock.calls[0];
    expect(buffer.byteLength).toBe(10);
    expect(target).toBe("*");
    expect(transfer).toEqual([buffer]);

    // Entregues, os bytes não ficam no aplicativo.
    await send(page, { type: "next" });
    expect(page.postMessage).toHaveBeenCalledTimes(1);

    await send(page, { type: "page", page: 1, pages: 2 });
    expect(texts()).toContain("Página 1 de 2");
  });
});

describe("página local do visualizador", () => {
  it("está em dia com scripts/build-pdf-viewer.mjs", () => {
    const root = APP_ROOT;
    const builder = pathToFileURL(join(root, "scripts", "build-pdf-viewer.mjs")).href;
    const generated = execFileSync(
      process.execPath,
      [
        "--input-type=module",
        "-e",
        `const { buildViewer } = await import(${JSON.stringify(builder)}); process.stdout.write(await buildViewer());`,
      ],
      { encoding: "utf8", maxBuffer: 64 * 1024 * 1024 },
    );
    const committed = readFileSync(join(root, "assets", "pdf-viewer", "viewer.html"), "utf8");

    // Se falhar, rode `npm run build:pdf-viewer`.
    expect(generated === committed).toBe(true);
  });

  it("não carrega nada da rede", () => {
    const root = APP_ROOT;
    const html = readFileSync(join(root, "assets", "pdf-viewer", "viewer.html"), "utf8");

    expect(html).toContain("default-src 'none'");
    expect(html).not.toMatch(/<script[^>]+src=/i);
    expect(html).not.toMatch(/<link[^>]+href=/i);
  });
});
