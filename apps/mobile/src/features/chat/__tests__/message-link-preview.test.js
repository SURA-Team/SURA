// Prévia de link no balão (SPEC-032, T046, T067 e T069; CHAT 32.07):
// `Message.linkPreview` com título, descrição, nome do site e imagem (cenário
// 2.1); sem `hasImage`, o mesmo cartão sem a área da imagem; imagem com 404, o
// cartão continua sem a área da imagem (DEC-101 q2); a imagem de uma mensagem
// que chegou pelo tempo real só é pedida depois de interação do colaborador
// (N10, ADR-043, item 4), e a conversa marca a mensagem do `message.created`.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, View } = require("react-native");
const { Image } = require("expo-image");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const chatService = require("@/services/chat/chat-service");
const { ApiRequestError } = require("@/services/http/errors");
const { CHAT_ERROR_CODES, REALTIME_EVENT } = require("@/services/chat/chat-types");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { arrivedByRealtime, markArrivedByRealtime } = require("@/features/chat/realtime-arrivals");
const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");

const CONTEXT = Object.freeze({ roles: ["employee"], userId: "user-2" });
const URL_A = "https://curitiba.pr.gov.br/natal";
const PREVIEW_ID = "00000000-0000-4000-8000-000000000001";

function messageWith(linkPreview, overrides = {}) {
  return {
    id: "msg-1",
    conversationId: "conv-1",
    seq: 1,
    body: `Programação de Natal: ${URL_A}`,
    createdAt: "2026-12-14T13:02:00Z",
    author: { id: "user-2", name: "Ana" },
    ...(linkPreview ? { linkPreview } : {}),
    ...overrides,
  };
}

function previewWith(overrides = {}) {
  return {
    id: PREVIEW_ID,
    url: URL_A,
    title: "Prefeitura divulga programação de Natal",
    description: "Confira os eventos de dezembro no centro da cidade.",
    siteName: "curitiba.pr.gov.br",
    hasImage: true,
    ...overrides,
  };
}

let renderer;
let loadImage;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const imageAreas = () => renderer.root.findAll((node) => node.props.testID === "link-preview-image-area" && node.type === View);
const images = () => renderer.root.findAllByType(Image);

async function render(message, { isOwn = true } = {}) {
  await act(async () => {
    renderer = create(React.createElement(MessageBubble, { message, isOwn, context: CONTEXT }));
  });
}

beforeEach(() => {
  resetUserActivity();
  loadImage = jest
    .spyOn(chatService, "loadLinkPreviewImage")
    .mockImplementation(async () => ({ source: { uri: "blob:1" }, cachePolicy: "memory", release() {} }));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

describe("prévia de link no balão", () => {
  it("(cenário 2.1, CHAT 32.07) mostra imagem, título, descrição e site, e o texto com o link", async () => {
    await render(messageWith(previewWith()));

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Prefeitura divulga programação de Natal",
        "Confira os eventos de dezembro no centro da cidade.",
        "curitiba.pr.gov.br",
      ]),
    );
    expect(loadImage).toHaveBeenCalledWith(PREVIEW_ID, CONTEXT);
    expect(imageAreas()).toHaveLength(1);
    expect(images()).toHaveLength(1);
    expect(images()[0].props.source).toEqual({ uri: "blob:1" });
    expect(images()[0].props.cachePolicy).toBe("memory");
  });

  it("o leitor de tela ouve a prévia junto com a mensagem", async () => {
    await render(messageWith(previewWith()));
    const bubble = renderer.root.find(
      (node) => typeof node.props.accessibilityLabel === "string" && node.props.accessibilityLabel.startsWith("Você:"),
    );

    expect(bubble.props.accessibilityLabel).toContain("Prévia do link. Prefeitura divulga programação de Natal");
  });

  it("sem linkPreview, o balão não tem prévia nem pede imagem", async () => {
    await render(messageWith(null));

    expect(texts()).not.toContain("Prefeitura divulga programação de Natal");
    expect(loadImage).not.toHaveBeenCalled();
  });

  it("(DEC-101 q2) sem hasImage, o cartão fica sem a área da imagem e nada é pedido", async () => {
    await render(messageWith(previewWith({ hasImage: false })), { isOwn: false });

    expect(texts()).toEqual(
      expect.arrayContaining(["Prefeitura divulga programação de Natal", "curitiba.pr.gov.br"]),
    );
    expect(imageAreas()).toHaveLength(0);
    expect(loadImage).not.toHaveBeenCalled();
  });

  it("(DEC-101 q2) imagem com 404, o cartão continua sem a área da imagem", async () => {
    loadImage.mockRejectedValue(
      new ApiRequestError("Imagem da prévia não encontrada.", {
        status: 404,
        code: CHAT_ERROR_CODES.LINK_PREVIEW_NOT_FOUND,
      }),
    );
    await render(messageWith(previewWith()));

    expect(imageAreas()).toHaveLength(0);
    expect(texts()).toContain("Prefeitura divulga programação de Natal");
  });

  it("(DEC-101 q2) a imagem que o Image não mostra também tira a área", async () => {
    await render(messageWith(previewWith()));
    expect(images()).toHaveLength(1);

    await act(async () => {
      images()[0].props.onError();
    });

    expect(imageAreas()).toHaveLength(0);
  });

  it("(N10) a imagem da mensagem que chegou pelo tempo real espera a interação", async () => {
    const message = messageWith(previewWith());
    markArrivedByRealtime(message);
    await render(message, { isOwn: false });

    expect(loadImage).not.toHaveBeenCalled();
    expect(imageAreas()).toHaveLength(1);
    expect(images()).toHaveLength(0);

    await act(async () => {
      markUserInteraction();
    });

    expect(loadImage).toHaveBeenCalledWith(PREVIEW_ID, CONTEXT);
    expect(images()).toHaveLength(1);
  });

  it("(N10) com interação recente, a do tempo real é pedida na hora", async () => {
    markUserInteraction();
    const message = messageWith(previewWith());
    markArrivedByRealtime(message);
    await render(message, { isOwn: false });

    expect(loadImage).toHaveBeenCalledTimes(1);
  });
});

describe("marca do tempo real na conversa (N10)", () => {
  it("a mensagem do message.created fica marcada; a da carga, não", async () => {
    const loaded = messageWith(null, { id: "msg-0", seq: 1, author: { id: "user-9", name: "Bia" } });
    const incoming = messageWith(previewWith(), { id: "msg-1", seq: 2, author: { id: "user-9", name: "Bia" } });
    let emit;
    const store = createConversationMessagesStore("conv-1", CONTEXT, {
      deps: {
        listMessages: async () => ({ items: [loaded] }),
        markRead: async () => ({}),
        subscribeEvents: (listener) => {
          emit = listener;
          return () => {};
        },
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
    emit({ type: REALTIME_EVENT.MESSAGE_CREATED, data: { message: incoming } });

    const { messages } = store.getSnapshot();
    expect(messages.map((item) => item.id)).toEqual(["msg-0", "msg-1"]);
    expect(arrivedByRealtime(messages[1])).toBe(true);
    expect(arrivedByRealtime(messages[0])).toBe(false);
    store.dispose();
  });
});
