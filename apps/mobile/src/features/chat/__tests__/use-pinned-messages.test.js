// Fixadas da conversa aberta (SPEC-034, T033): a lista e `canPinMessages` vêm
// de `getConversation`; o evento `conversation.pinnedMessagesUpdated` troca a
// lista (cenários 1.1, 1.5 e 1.6); a fixada sai do topo em `expiresAt`
// (cenário 1.8); recarga ao reconectar; temporizador e assinaturas limpos ao
// sair. A primeira parte usa dependências falsas; a segunda, o mock de cliente
// e o mock da conexão em tempo real.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const usePinnedMessages = require("@/features/chat/usePinnedMessages").default;
const { createPinnedMessagesStore } = require("@/features/chat/usePinnedMessages");
const { LOAD_STATUS } = require("@/features/chat/useConversationMessages");
const saved = require("@/services/chat/saved-messages-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const { PIN_DURATION } = saved;
const CONVERSATION_ID = "conv-1";
const HOUR_MS = 60 * 60 * 1000;

const pinned = (id, expiresAt) => ({
  message: { id },
  duration: expiresAt ? PIN_DURATION.ONE_DAY : PIN_DURATION.ALWAYS,
  pinnedAt: "2026-12-06T12:00:00.000Z",
  ...(expiresAt ? { expiresAt } : {}),
});
const idsOf = (store) => store.getSnapshot().pinnedMessages.map((item) => item.message.id);

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((ok, fail) => {
    resolve = ok;
    reject = fail;
  });

  return { promise, resolve, reject };
}

describe("createPinnedMessagesStore", () => {
  let clock;
  let deps;
  let events;
  let resyncs;

  function conversation(pinnedMessages, canPinMessages = true) {
    return { id: CONVERSATION_ID, viewer: { canPinMessages }, pinnedMessages };
  }

  function makeStore(options = {}) {
    return createPinnedMessagesStore(CONVERSATION_ID, { userId: "user-1" }, { deps, ...options });
  }

  beforeEach(() => {
    jest.useFakeTimers();
    clock = Date.parse("2026-12-06T12:00:00.000Z");
    events = new Set();
    resyncs = new Set();
    deps = {
      getConversation: jest.fn(async () => conversation([pinned("m1")])),
      pinMessage: jest.fn(),
      unpinMessage: jest.fn(async () => undefined),
      subscribePinnedMessages: jest.fn((conversationId, listener) => {
        events.add(listener);
        return () => events.delete(listener);
      }),
      subscribeResync: jest.fn((listener) => {
        resyncs.add(listener);
        return () => resyncs.delete(listener);
      }),
      now: () => clock,
      setTimer: (callback, delay) => setTimeout(callback, delay),
      clearTimer: (timer) => clearTimeout(timer),
    };
  });

  afterEach(() => {
    jest.useRealTimers();
  });

  const emit = (list) => {
    for (const listener of [...events]) listener(list);
  };
  const resync = () => {
    for (const listener of [...resyncs]) listener();
  };
  /** Avança o relógio do aparelho e os temporizadores juntos. */
  const advance = (ms) => {
    clock += ms;
    jest.advanceTimersByTime(ms);
  };

  it("carrega a lista e canPinMessages de getConversation", async () => {
    const store = makeStore();
    store.start();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.LOADING);

    await Promise.resolve();
    await Promise.resolve();

    expect(deps.getConversation).toHaveBeenCalledWith(CONVERSATION_ID, { userId: "user-1" });
    expect(deps.subscribePinnedMessages).toHaveBeenCalledWith(CONVERSATION_ID, expect.any(Function));
    expect(store.getSnapshot()).toMatchObject({ status: LOAD_STATUS.READY, canPinMessages: true });
    expect(idsOf(store)).toEqual(["m1"]);
    store.dispose();
  });

  it("quem não participa mais (pinnedMessages ausente) fica com a lista vazia", async () => {
    deps.getConversation.mockResolvedValue({ id: CONVERSATION_ID, viewer: {} });
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();

    expect(store.getSnapshot()).toMatchObject({ pinnedMessages: [], canPinMessages: false });
    store.dispose();
  });

  it("guarda o erro da primeira carga e não apaga a lista na falha de uma recarga", async () => {
    deps.getConversation.mockRejectedValueOnce(new Error("rede"));
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.ERROR);

    resync();
    await Promise.resolve();
    await Promise.resolve();
    expect(idsOf(store)).toEqual(["m1"]);

    deps.getConversation.mockRejectedValueOnce(new Error("rede"));
    resync();
    await Promise.resolve();
    await Promise.resolve();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.READY);
    expect(idsOf(store)).toEqual(["m1"]);
    store.dispose();
  });

  it("o evento troca a lista inteira (cenários 1.1, 1.5 e 1.6)", async () => {
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();

    emit([pinned("m2"), pinned("m1")]);
    expect(idsOf(store)).toEqual(["m2", "m1"]);

    emit([]);
    expect(idsOf(store)).toEqual([]);
    store.dispose();
  });

  it("descarta a resposta de getConversation pedida antes de um evento", async () => {
    const pending = deferred();
    deps.getConversation.mockReturnValueOnce(pending.promise);
    const store = makeStore();
    store.start();

    emit([pinned("m2")]);
    pending.resolve(conversation([pinned("m1")], false));
    await Promise.resolve();
    await Promise.resolve();

    expect(idsOf(store)).toEqual(["m2"]);
    expect(store.getSnapshot()).toMatchObject({ status: LOAD_STATUS.READY, canPinMessages: false });
    store.dispose();
  });

  it("recarrega ao reconectar e ao voltar ao primeiro plano", async () => {
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();

    deps.getConversation.mockResolvedValueOnce(conversation([pinned("m3")]));
    resync();
    await Promise.resolve();
    await Promise.resolve();

    expect(deps.getConversation).toHaveBeenCalledTimes(2);
    expect(idsOf(store)).toEqual(["m3"]);
    store.dispose();
  });

  it("a fixada sai sozinha em expiresAt, uma por vez (cenário 1.8)", async () => {
    deps.getConversation.mockResolvedValue(
      conversation([
        pinned("m3", new Date(clock + 24 * HOUR_MS).toISOString()),
        pinned("m2", new Date(clock + HOUR_MS).toISOString()),
        pinned("m1"),
      ]),
    );
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();
    expect(idsOf(store)).toEqual(["m3", "m2", "m1"]);

    advance(HOUR_MS - 1);
    expect(idsOf(store)).toEqual(["m3", "m2", "m1"]);
    advance(1);
    expect(idsOf(store)).toEqual(["m3", "m1"]);

    advance(23 * HOUR_MS);
    expect(idsOf(store)).toEqual(["m1"]);
    expect(jest.getTimerCount()).toBe(0);
    store.dispose();
  });

  it("não mostra a fixada que já chegou vencida", async () => {
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();

    emit([pinned("m2", new Date(clock - 1).toISOString()), pinned("m1")]);
    expect(idsOf(store)).toEqual(["m1"]);
    store.dispose();
  });

  it("pin aplica a lista devolvida; unpin tira a mensagem", async () => {
    deps.pinMessage.mockResolvedValue({ items: [pinned("m2"), pinned("m1")] });
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();

    await store.pin("m2", PIN_DURATION.SEVEN_DAYS);
    expect(deps.pinMessage).toHaveBeenCalledWith(
      CONVERSATION_ID,
      "m2",
      { duration: PIN_DURATION.SEVEN_DAYS },
      { userId: "user-1" },
    );
    expect(idsOf(store)).toEqual(["m2", "m1"]);

    await store.unpin("m1");
    expect(deps.unpinMessage).toHaveBeenCalledWith(CONVERSATION_ID, "m1", { userId: "user-1" });
    expect(idsOf(store)).toEqual(["m2"]);
    store.dispose();
  });

  it("a recusa de pin volta a quem chamou, sem mudar a lista (cenário 1.7)", async () => {
    const refusal = Object.assign(new Error("limite"), { code: "PINNED_MESSAGES_LIMIT_REACHED" });
    deps.pinMessage.mockRejectedValue(refusal);
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();

    await expect(store.pin("m9", PIN_DURATION.ALWAYS)).rejects.toBe(refusal);
    expect(idsOf(store)).toEqual(["m1"]);
    store.dispose();
  });

  it("sem a primeira carga, usa a conversa entregue pela tela", () => {
    const store = makeStore({ initialLoad: false });
    store.start();
    store.applyConversation(conversation([pinned("m4")]));
    // Conversa de outro id não é aplicada.
    store.applyConversation({ id: "outra", pinnedMessages: [] });

    expect(deps.getConversation).not.toHaveBeenCalled();
    expect(idsOf(store)).toEqual(["m4"]);
    store.dispose();
  });

  it("a conversa da tela pedida antes de um evento não volta à lista velha", async () => {
    deps.getConversation.mockResolvedValue(conversation([pinned("m2")]));
    const store = makeStore({ initialLoad: false });
    store.start();
    store.applyConversation(conversation([pinned("m1")]));

    // A tela pede a conversa de novo; antes da resposta, um evento desafixa m1.
    emit([pinned("m2")]);
    store.applyConversation(conversation([pinned("m1")], false));

    expect(idsOf(store)).toEqual(["m2"]);
    expect(store.getSnapshot().canPinMessages).toBe(false);
    // A dúvida sobre a ordem se resolve com uma busca própria, que descarta as velhas.
    expect(deps.getConversation).toHaveBeenCalledTimes(1);
    await Promise.resolve();
    await Promise.resolve();
    expect(idsOf(store)).toEqual(["m2"]);

    // Depois da busca própria, a próxima conversa da tela volta a ser aplicada.
    store.applyConversation(conversation([pinned("m5")]));
    expect(idsOf(store)).toEqual(["m5"]);
    store.dispose();
  });

  it("a recarga pedida durante uma busca não se perde", async () => {
    const first = deferred();
    deps.getConversation.mockReturnValueOnce(first.promise);
    const store = makeStore();
    store.start();

    deps.getConversation.mockResolvedValueOnce(conversation([]));
    resync();
    first.resolve(conversation([pinned("m1")]));
    for (let i = 0; i < 4; i += 1) await Promise.resolve();

    expect(deps.getConversation).toHaveBeenCalledTimes(2);
    expect(idsOf(store)).toEqual([]);
    store.dispose();
  });

  it("ao sair, limpa o temporizador e as assinaturas", async () => {
    deps.getConversation.mockResolvedValue(
      conversation([pinned("m2", new Date(clock + HOUR_MS).toISOString())]),
    );
    const store = makeStore();
    store.start();
    await Promise.resolve();
    await Promise.resolve();
    expect(jest.getTimerCount()).toBe(1);

    store.dispose();

    expect(jest.getTimerCount()).toBe(0);
    expect(events.size).toBe(0);
    expect(resyncs.size).toBe(0);
  });
});

describe("usePinnedMessages sobre o mock de cliente", () => {
  const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
  const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
  const CARLOS = { roles: ["employee"], userId: "user-2" };
  let renderer;
  let result;

  function Probe({ conversationId, context }) {
    result = usePinnedMessages(conversationId, context);
    return null;
  }

  async function settle() {
    for (let round = 0; round < 3; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  beforeEach(() => {
    resetChatMock();
    resetSavedMessagesMock();
    resetUserActivity();
    markUserInteraction();
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
    realtimeClient.stop();
  });

  async function render(conversationId, context) {
    realtimeClient.start(context);
    await act(async () => {
      renderer = create(React.createElement(Probe, { conversationId, context }));
    });
    await settle();
  }

  it("na conversa 1 pra 1, a fixada pelo outro chega pelo evento (cenário 1.6)", async () => {
    await render(IDS.direct, ADMIN);
    expect(result).toMatchObject({ status: LOAD_STATUS.READY, canPinMessages: true, pinnedMessages: [] });

    const page = await require("@/services/chat/chat-service").listConversationMessages(IDS.direct, {}, CARLOS);
    const messageId = page.items[0].id;
    await act(async () => {
      await saved.pinMessage(IDS.direct, messageId, { duration: PIN_DURATION.ALWAYS }, CARLOS);
    });
    await settle();

    expect(result.pinnedMessages.map((item) => item.message.id)).toEqual([messageId]);

    await act(async () => {
      await result.unpin(messageId);
    });
    expect(result.pinnedMessages).toEqual([]);
  });

  it("no grupo, o participante comum não pode fixar (cenário 1.3)", async () => {
    await render(IDS.group, CARLOS);

    expect(result).toMatchObject({ status: LOAD_STATUS.READY, canPinMessages: false });
  });
});
