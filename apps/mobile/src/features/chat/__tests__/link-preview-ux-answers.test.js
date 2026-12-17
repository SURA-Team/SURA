// Respostas da UX/UI à SPEC-032 (tarefa do Suricato 7d5927e6, 2026-12-15):
// - 032-4: cores do código, do link e do cartão nos balões (CHAT 32.10);
// - 032-6: o balão com link tem a ação "Abrir link" do leitor de tela, que abre
//   pelo mesmo caminho do toque no link;
// - 032-7: a nota "Sem prévia. A mensagem foi enviada normalmente." abaixo da
//   mensagem enviada com a prévia indisponível (CHAT 32.08; N5, cenário 2.2);
// - 032-8: tocar no cartão da prévia no balão abre o link;
// - 032-9: título e descrição até 2 linhas, site 1, com reticências.
jest.mock("expo-web-browser", () => ({ openBrowserAsync: jest.fn(() => Promise.resolve()) }));
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const WebBrowser = require("expo-web-browser");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const {
  LINK_PREVIEW_UNAVAILABLE_NOTE,
  OPEN_LINK_ACTION,
} = require("@/features/chat/components/MessageBubble");
const MessageArea = require("@/features/chat/components/MessageArea").default;
const LinkPreviewCard = require("@/features/chat/components/LinkPreviewCard").default;
const { LINK_PREVIEW_CARD_VARIANTS, LINK_PREVIEW_LINES } = require("@/features/chat/components/LinkPreviewCard");
const chatService = require("@/services/chat/chat-service");
const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");
const { colors } = require("@/theme");

const CONTEXT = Object.freeze({ roles: ["employee"], userId: "user-1" });
const URL_A = "https://curitiba.pr.gov.br/natal";
const PREVIEW = Object.freeze({
  id: "00000000-0000-4000-8000-000000000001",
  url: URL_A,
  title: "Feira de Natal no Largo da Ordem",
  description: "Programação completa até 24/12.",
  siteName: "curitiba.pr.gov.br",
  hasImage: false,
});

let renderer;

beforeEach(() => {
  WebBrowser.openBrowserAsync.mockClear();
  jest.spyOn(chatService, "loadLinkPreviewImage").mockRejectedValue(new Error("sem imagem"));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

function message(overrides = {}) {
  return {
    id: "msg-1",
    conversationId: "conv-1",
    seq: 1,
    body: `Wi-Fi: \`BATEL2027\`\nVeja: ${URL_A}`,
    createdAt: "2026-12-15T13:01:00Z",
    author: { id: "user-2", name: "Gerência" },
    ...overrides,
  };
}

async function renderElement(element) {
  await act(async () => {
    renderer = create(element);
  });
}

const bubbleView = () =>
  renderer.root.find(
    (node) => typeof node.props.accessibilityLabel === "string" && node.props.accessibilityLabel.includes(": ") &&
      node.props.accessible === true && typeof node.type !== "string" && node.props.accessibilityActions !== undefined,
  );
const textNode = (text) => renderer.root.findAll((node) => node.type === Text && node.props.children === text)[0];
const flat = (node) => StyleSheet.flatten(node.props.style);

describe("ação 'Abrir link' do leitor de tela (032-6)", () => {
  it("o balão com link oferece a ação e abre o primeiro link pelo mesmo caminho do toque", async () => {
    await renderElement(React.createElement(MessageBubble, { message: message(), isOwn: false, context: CONTEXT }));

    const bubble = bubbleView();
    expect(bubble.props.accessibilityActions).toEqual([{ name: "openLink", label: "Abrir link" }]);
    expect(OPEN_LINK_ACTION.label).toBe("Abrir link");

    act(() => bubble.props.onAccessibilityAction({ nativeEvent: { actionName: "openLink" } }));
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledWith(URL_A);

    // O toque no link do texto chama o mesmo `openBrowserAsync` com o mesmo endereço.
    WebBrowser.openBrowserAsync.mockClear();
    act(() => textNode(URL_A).props.onPress());
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledWith(URL_A);
  });

  it("outra ação não abre nada", async () => {
    await renderElement(React.createElement(MessageBubble, { message: message(), isOwn: true }));

    act(() => bubbleView().props.onAccessibilityAction({ nativeEvent: { actionName: "activate" } }));
    expect(WebBrowser.openBrowserAsync).not.toHaveBeenCalled();
  });

  it("o balão sem link não tem a ação", async () => {
    await renderElement(React.createElement(MessageBubble, { message: message({ body: "Bom dia" }), isOwn: true }));

    const bubble = renderer.root.find(
      (node) => node.props.accessibilityLabel?.startsWith?.("Você:") && typeof node.type !== "string",
    );
    expect(bubble.props.accessibilityActions).toBeUndefined();
    expect(bubble.props.onAccessibilityAction).toBeUndefined();
  });
});

describe("cartão da prévia no balão (032-8 e 032-9)", () => {
  const card = () =>
    renderer.root.find((node) => node.props.testID === "link-preview-card" && typeof node.type !== "string");

  it.each([true, false])("tocar no cartão abre o link (enviado: %s)", async (isOwn) => {
    await renderElement(
      React.createElement(MessageBubble, { message: message({ linkPreview: PREVIEW }), isOwn, context: CONTEXT }),
    );

    act(() => card().props.onPress());
    expect(WebBrowser.openBrowserAsync).toHaveBeenCalledWith(URL_A);
  });

  it("título e descrição até 2 linhas, site até 1, no balão", async () => {
    await renderElement(
      React.createElement(MessageBubble, { message: message({ linkPreview: PREVIEW }), isOwn: false, context: CONTEXT }),
    );

    expect(LINK_PREVIEW_LINES).toEqual({ title: 2, description: 2, site: 1 });
    expect(textNode(PREVIEW.title).props.numberOfLines).toBe(2);
    expect(textNode(PREVIEW.description).props.numberOfLines).toBe(2);
    expect(textNode(PREVIEW.siteName).props.numberOfLines).toBe(1);
  });

  it("título e descrição até 2 linhas, site até 1, antes do envio", async () => {
    await renderElement(
      React.createElement(LinkPreviewCard, {
        variant: LINK_PREVIEW_CARD_VARIANTS.COMPOSER,
        preview: PREVIEW,
        onRemove: () => {},
        context: CONTEXT,
      }),
    );

    expect(textNode(PREVIEW.title).props.numberOfLines).toBe(2);
    expect(textNode(PREVIEW.description).props.numberOfLines).toBe(2);
    expect(textNode(PREVIEW.siteName).props.numberOfLines).toBe(1);
  });

  it("no campo de escrever, o cartão não é um link", async () => {
    await renderElement(
      React.createElement(LinkPreviewCard, { variant: LINK_PREVIEW_CARD_VARIANTS.COMPOSER, preview: PREVIEW }),
    );

    expect(renderer.root.findAll((node) => node.props.accessibilityRole === "link")).toHaveLength(0);
  });
});

describe("cores dos balões (032-4, CHAT 32.10)", () => {
  const palette = colors.palette;

  it("recebido: código vermelho 700, link primário 600 sublinhado, cartão marrom 100 com borda cinza 200", async () => {
    await renderElement(
      React.createElement(MessageBubble, { message: message({ linkPreview: PREVIEW }), isOwn: false, context: CONTEXT }),
    );

    expect(flat(textNode("BATEL2027")).color).toBe(palette.red[700]);
    expect(flat(textNode(URL_A))).toEqual(
      expect.objectContaining({ color: palette.primary[600], textDecorationLine: "underline" }),
    );
    const card = renderer.root.find((node) => node.props.testID === "link-preview-card" && typeof node.type !== "string");
    expect(flat(card)).toEqual(
      expect.objectContaining({ backgroundColor: palette.brown[100], borderColor: palette.grey[200] }),
    );
    expect(flat(textNode(PREVIEW.title)).color).toBe(palette.grey[900]);
    expect(flat(textNode(PREVIEW.description)).color).toBe(palette.grey[600]);
    expect(flat(textNode(PREVIEW.siteName)).color).toBe(palette.grey[600]);
  });

  it("enviado: código branco na fonte monoespaçada, cartão primário 700", async () => {
    await renderElement(
      React.createElement(MessageBubble, { message: message({ linkPreview: PREVIEW }), isOwn: true, context: CONTEXT }),
    );

    const code = flat(textNode("BATEL2027"));
    expect(code.color).toBe("#FFFFFF");
    expect(code.fontFamily).toMatch(/mono|Menlo/i);
    // O link do balão enviado fica na cor do texto do balão, sublinhado.
    expect(flat(textNode(URL_A)).color).toBeUndefined();
    const card = renderer.root.find((node) => node.props.testID === "link-preview-card" && typeof node.type !== "string");
    expect(flat(card).backgroundColor).toBe(palette.primary[700]);
  });
});

describe("nota da prévia que falhou (032-7, CHAT 32.08)", () => {
  it("o texto é o do frame, sem o motivo (N5)", () => {
    expect(LINK_PREVIEW_UNAVAILABLE_NOTE).toBe("Sem prévia. A mensagem foi enviada normalmente.");
  });

  it("o balão marcado mostra a nota abaixo dele; o não marcado, não", async () => {
    await renderElement(
      React.createElement(MessageBubble, { message: message(), isOwn: true, linkPreviewUnavailable: true }),
    );
    expect(textNode(LINK_PREVIEW_UNAVAILABLE_NOTE)).toBeDefined();
    expect(flat(textNode(LINK_PREVIEW_UNAVAILABLE_NOTE)).color).toBe(colors.palette.grey[500]);

    act(() => renderer.update(React.createElement(MessageBubble, { message: message(), isOwn: true })));
    expect(textNode(LINK_PREVIEW_UNAVAILABLE_NOTE)).toBeUndefined();
  });

  it("a conversa guarda o envio com a prévia indisponível e mostra a nota depois da confirmação", async () => {
    let resolveSend;
    const sendMessage = jest.fn(
      (conversationId, input) =>
        new Promise((resolve) => {
          resolveSend = () =>
            resolve({
              ...message({ body: input.body, author: { id: "user-1", name: "Eu" } }),
              id: "msg-2",
              seq: 1,
              clientMessageId: input.clientMessageId,
            });
        }),
    );
    const store = createConversationMessagesStore("conv-1", CONTEXT, {
      deps: {
        listMessages: async () => ({ items: [] }),
        sendMessage,
        markRead: async () => ({}),
        randomUUID: () => "11111111-1111-4111-8111-111111111111",
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeInteraction: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ isOffline: false }),
      },
    });
    store.start();
    await act(async () => {
      await Promise.resolve();
    });

    store.send(URL_A, { linkPreviewUnavailable: true });
    expect(sendMessage.mock.calls[0][1]).not.toHaveProperty("linkPreviewUnavailable");
    expect(store.getSnapshot().linkPreviewUnavailable).toEqual(["11111111-1111-4111-8111-111111111111"]);

    const area = () =>
      React.createElement(MessageArea, {
        messages: store.getSnapshot().messages,
        pending: store.getSnapshot().pending,
        linkPreviewUnavailable: store.getSnapshot().linkPreviewUnavailable,
        viewerId: "user-1",
        context: CONTEXT,
      });

    // Enquanto envia, ainda não há nota.
    await renderElement(area());
    expect(textNode(LINK_PREVIEW_UNAVAILABLE_NOTE)).toBeUndefined();

    await act(async () => {
      resolveSend();
      await Promise.resolve();
    });
    await act(async () => {
      renderer.update(area());
    });
    expect(textNode(LINK_PREVIEW_UNAVAILABLE_NOTE)).toBeDefined();
    store.dispose();
  });

  it("o envio sem o aviso não marca a mensagem", async () => {
    const store = createConversationMessagesStore("conv-1", CONTEXT, {
      deps: {
        listMessages: async () => ({ items: [] }),
        sendMessage: () => new Promise(() => {}),
        markRead: async () => ({}),
        randomUUID: () => "22222222-2222-4222-8222-222222222222",
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeInteraction: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ isOffline: false }),
      },
    });
    store.start();
    await act(async () => {
      await Promise.resolve();
    });

    store.send(URL_A);
    store.send(URL_A, { linkPreviewId: PREVIEW.id, linkPreviewUnavailable: true });
    expect(store.getSnapshot().linkPreviewUnavailable).toEqual([]);
    store.dispose();
  });
});
