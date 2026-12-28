// Reações em tempo real na conversa aberta (SPEC-030, T026; pesquisa, R2):
// `message.reactionsUpdated` troca as reações da mensagem pelo `id`, sem
// buscar no servidor, e o `message.updated` da edição mantém as reações.
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: () => {} })),
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "00000000-0000-4000-8000-000000000001") }));

const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");
const { subscribeReactionsUpdated } = require("@/services/chat/realtime/reaction-events");

const MESSAGE = Object.freeze({
  id: "m1",
  conversationId: "c1",
  seq: 1,
  body: "Aviso",
  createdAt: "2026-12-18T12:00:00.000Z",
  author: { id: "u-1", name: "Carlos" },
  reactions: [{ emoji: "👍", count: 1, reactedByMe: true }],
});

function setup() {
  const listeners = {};
  const capture = (name) => (listener) => {
    listeners[name] = listener;
    return () => {};
  };
  const store = createConversationMessagesStore("c1", { userId: "u-me" }, {
    deps: {
      listMessages: jest.fn(async () => ({ items: [MESSAGE], hasMore: false, hasMoreBefore: false, hasMoreAfter: false })),
      markRead: jest.fn(async () => null),
      hasRecentInteraction: () => false,
      markInteraction: () => {},
      subscribeInteraction: capture("interaction"),
      subscribeEvents: capture("events"),
      subscribeResync: capture("resync"),
      subscribeRealtimeStatus: capture("status"),
      getRealtimeSnapshot: () => ({ active: true, status: "open", isOffline: false }),
      subscribeMessageUpdated: capture("updated"),
      subscribeReceiptUpdated: capture("receipt"),
      subscribeReactionsUpdated: capture("reactions"),
    },
  });

  return { store, listeners };
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

describe("reações na conversa aberta", () => {
  it("o evento de outra pessoa troca a contagem e mantém a marca própria", async () => {
    const { store, listeners } = setup();
    store.start();
    await flush();

    listeners.reactions({
      conversationId: "c1",
      messageId: "m1",
      reactions: [{ emoji: "👍", count: 2 }],
      actor: { userId: "u-2", emoji: "👍" },
    });
    // Evento de outra conversa: ignorado.
    listeners.reactions({ conversationId: "c9", messageId: "m1", reactions: [], actor: { userId: "u-2", emoji: null } });

    expect(store.getSnapshot().messages[0].reactions).toEqual([{ emoji: "👍", count: 2, reactedByMe: true }]);
    store.dispose();
  });

  it("a edição pelo message.updated mantém as reações", async () => {
    const { store, listeners } = setup();
    store.start();
    await flush();

    listeners.updated({ ...MESSAGE, body: "Aviso corrigido", editedAt: "2026-12-18T12:05:00.000Z", reactions: undefined });

    const [message] = store.getSnapshot().messages;
    expect(message.body).toBe("Aviso corrigido");
    expect(message.reactions).toEqual(MESSAGE.reactions);
    store.dispose();
  });

  it("o despacho só entrega message.reactionsUpdated completo", () => {
    const eventListeners = new Set();
    const listener = jest.fn();
    const cancel = subscribeReactionsUpdated(eventListeners, listener);
    const data = { conversationId: "c1", messageId: "m1", reactions: [], actor: { userId: "u-2", emoji: null } };

    for (const handler of eventListeners) {
      handler({ type: "message.reactionsUpdated", data });
      handler({ type: "message.updated", data });
      handler({ type: "message.reactionsUpdated", data: { conversationId: "c1" } });
    }
    cancel();

    expect(listener.mock.calls).toEqual([[data]]);
    expect(eventListeners.size).toBe(0);
  });
});
