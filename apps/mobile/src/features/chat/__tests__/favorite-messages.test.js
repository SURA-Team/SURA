// Favoritas (SPEC-034, T047, só a lógica; T048 e T050): "Favoritar" ou
// "Desfavoritar" pelo `viewerMarks` (cenários 2.1 e 2.4); a marcação otimista
// na conversa, com volta atrás na recusa; a lista de favoritas carregando,
// vazia e preenchida, com `totalCount` e as categorias de cada item (CHAT 34.08
// a 34.10), paginada por cursor; sem conexão, a lista continua visível e
// marcar fica indisponível (CHAT 34.18). Os textos e a tela esperam a
// conferência com o Figma (T049 e T054).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const {
  FAVORITE_ACTION,
  favoriteActionOf,
  isFavoriteMessage,
  keepViewerMarks,
  mergeSavedPages,
  viewerMarksOf,
  withFavorite,
} = require("@/features/chat/saved-messages-model");
const {
  createConversationMessagesStore,
  LOAD_STATUS,
} = require("@/features/chat/useConversationMessages");
const { createFavoriteToggle } = require("@/features/chat/useFavoriteMessage");
const useSavedMessages = require("@/features/chat/useSavedMessages").default;
const { createSavedMessagesStore } = require("@/features/chat/useSavedMessages");
const saved = require("@/services/chat/saved-messages-service");
const chat = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const CARLOS = { roles: ["employee"], userId: "user-2" };

const savedItem = (id, marks = { favorite: true, categories: [] }) => ({
  message: { id, conversationId: "conv-1", viewerMarks: marks },
  conversation: { id: "conv-1", type: "group", name: "Turno da noite" },
});
const idsOf = (store) => store.getSnapshot().items.map((item) => item.message.id);

function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((ok, fail) => {
    resolve = ok;
    reject = fail;
  });

  return { promise, resolve, reject };
}

async function flush() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

describe("marcações pessoais no modelo", () => {
  it("oferece Favoritar sem viewerMarks ou fora das favoritas, e Desfavoritar na favorita", () => {
    expect(favoriteActionOf({ id: "m1" })).toBe(FAVORITE_ACTION.FAVORITE);
    expect(favoriteActionOf({ id: "m1", viewerMarks: { favorite: false, categories: [] } })).toBe(
      FAVORITE_ACTION.FAVORITE,
    );
    expect(favoriteActionOf({ id: "m1", viewerMarks: { favorite: true, categories: [] } })).toBe(
      FAVORITE_ACTION.UNFAVORITE,
    );
    expect(viewerMarksOf(null)).toEqual({ favorite: false, categories: [] });
  });

  it("troca a favorita mantendo as categorias, e devolve a mesma mensagem sem mudança", () => {
    const categories = [{ id: "cat-1", name: "Plantão" }];
    const message = { id: "m1", viewerMarks: { favorite: false, categories } };

    const favorited = withFavorite(message, true);
    expect(favorited).toEqual({ id: "m1", viewerMarks: { favorite: true, categories } });
    expect(isFavoriteMessage(favorited)).toBe(true);
    expect(withFavorite(favorited, true)).toBe(favorited);
    expect(withFavorite({ id: "m2" }, false)).toEqual({
      id: "m2",
      viewerMarks: { favorite: false, categories: [] },
    });
  });

  it("mantém o viewerMarks conhecido quando a versão nova vem sem ele (pesquisa, R7)", () => {
    const previous = { id: "m1", body: "a", viewerMarks: { favorite: true, categories: [] } };

    expect(keepViewerMarks(previous, { id: "m1", body: "b" })).toEqual({
      id: "m1",
      body: "b",
      viewerMarks: previous.viewerMarks,
    });
    const withMarks = { id: "m1", viewerMarks: { favorite: false, categories: [] } };
    expect(keepViewerMarks(previous, withMarks)).toBe(withMarks);
  });

  it("junta a página seguinte sem repetir a mensagem", () => {
    const items = [savedItem("m3"), savedItem("m2")];

    expect(mergeSavedPages(items, [savedItem("m2"), savedItem("m1")]).map((i) => i.message.id)).toEqual(
      ["m3", "m2", "m1"],
    );
    expect(mergeSavedPages(items, [])).toBe(items);
  });
});

describe("patchMessage em useConversationMessages", () => {
  it("troca a mensagem pelo id e avisa só quando algo muda", async () => {
    const store = createConversationMessagesStore("conv-1", { userId: "user-1" }, {
      deps: {
        listMessages: jest.fn(async () => ({
          items: [
            { id: "m1", seq: 1, conversationId: "conv-1" },
            { id: "m2", seq: 2, conversationId: "conv-1" },
          ],
        })),
        markRead: jest.fn(async () => undefined),
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeInteraction: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
        hasRecentInteraction: () => true,
      },
    });
    store.start();
    await flush();
    const listener = jest.fn();
    store.subscribe(listener);

    expect(store.patchMessage("m1", (message) => withFavorite(message, true))).toBe(true);
    expect(store.getSnapshot().messages[0].viewerMarks).toEqual({ favorite: true, categories: [] });
    expect(store.patchMessage("m2", { body: "novo" })).toBe(true);
    expect(store.getSnapshot().messages[1]).toMatchObject({ id: "m2", body: "novo" });
    expect(listener).toHaveBeenCalledTimes(2);

    expect(store.patchMessage("m1", (message) => withFavorite(message, true))).toBe(false);
    expect(store.patchMessage("outra", { body: "x" })).toBe(false);
    expect(listener).toHaveBeenCalledTimes(2);
    store.dispose();
  });
});

describe("createFavoriteToggle", () => {
  let deps;

  beforeEach(() => {
    deps = {
      favoriteMessage: jest.fn(async () => null),
      unfavoriteMessage: jest.fn(async () => null),
      isOffline: jest.fn(() => false),
    };
  });

  it("aplica antes da resposta e chama favoritar ou desfavoritar (cenários 2.1 e 2.4)", async () => {
    const toggle = createFavoriteToggle(ADMIN, { deps });
    const order = [];
    deps.favoriteMessage.mockImplementation(async () => order.push("servidor"));

    await expect(
      toggle({ conversationId: "conv-1", messageId: "m1", favorite: true, apply: () => order.push("tela") }),
    ).resolves.toBe(true);
    await toggle({ conversationId: "conv-1", messageId: "m1", favorite: false });

    expect(order).toEqual(["tela", "servidor"]);
    expect(deps.favoriteMessage).toHaveBeenCalledWith("conv-1", "m1", ADMIN);
    expect(deps.unfavoriteMessage).toHaveBeenCalledWith("conv-1", "m1", ADMIN);
  });

  it("volta atrás e rejeita com o erro na recusa", async () => {
    const refusal = Object.assign(new Error("recusada"), { status: 404, code: "MESSAGE_NOT_FOUND" });
    deps.favoriteMessage.mockRejectedValue(refusal);
    const apply = jest.fn();
    const revert = jest.fn();

    await expect(
      createFavoriteToggle(ADMIN, { deps })({ conversationId: "c", messageId: "m1", favorite: true, apply, revert }),
    ).rejects.toBe(refusal);
    expect(apply).toHaveBeenCalledTimes(1);
    expect(revert).toHaveBeenCalledTimes(1);
  });

  it("sem conexão, não faz nada (CHAT 34.18)", async () => {
    deps.isOffline.mockReturnValue(true);
    const apply = jest.fn();

    await expect(
      createFavoriteToggle(ADMIN, { deps })({ conversationId: "c", messageId: "m1", favorite: true, apply }),
    ).resolves.toBe(false);
    expect(apply).not.toHaveBeenCalled();
    expect(deps.favoriteMessage).not.toHaveBeenCalled();
  });

  it("ignora o segundo toque na mesma mensagem enquanto o primeiro está em curso", async () => {
    const pending = deferred();
    deps.favoriteMessage.mockReturnValueOnce(pending.promise);
    const toggle = createFavoriteToggle(ADMIN, { deps });

    const first = toggle({ conversationId: "c", messageId: "m1", favorite: true });
    await expect(toggle({ conversationId: "c", messageId: "m1", favorite: false })).resolves.toBe(false);
    await expect(toggle({ conversationId: "c", messageId: "m2", favorite: true })).resolves.toBe(true);
    pending.resolve(null);
    await expect(first).resolves.toBe(true);
    expect(deps.unfavoriteMessage).not.toHaveBeenCalled();
  });
});

describe("createSavedMessagesStore", () => {
  let deps;
  let resyncs;

  function makeStore(options = {}) {
    return createSavedMessagesStore(ADMIN, { deps, ...options });
  }

  beforeEach(() => {
    resyncs = new Set();
    deps = {
      listFavoriteMessages: jest.fn(async () => ({
        items: [savedItem("m3"), savedItem("m2"), savedItem("m1")],
        nextCursor: null,
        totalCount: 3,
      })),
      listCategoryMessages: jest.fn(),
      favoriteMessage: jest.fn(async () => null),
      unfavoriteMessage: jest.fn(async () => null),
      isOffline: jest.fn(() => false),
      subscribeResync: jest.fn((listener) => {
        resyncs.add(listener);
        return () => resyncs.delete(listener);
      }),
    };
  });

  it("começa carregando e fica preenchida com o total do servidor (CHAT 34.09 e 34.08)", async () => {
    const page = deferred();
    deps.listFavoriteMessages.mockReturnValue(page.promise);
    const store = makeStore();
    store.start();

    expect(store.getSnapshot()).toMatchObject({ status: LOAD_STATUS.LOADING, items: [] });
    page.resolve({ items: [savedItem("m1")], nextCursor: null, totalCount: 1 });
    await flush();

    expect(store.getSnapshot()).toMatchObject({ status: LOAD_STATUS.READY, totalCount: 1 });
    expect(idsOf(store)).toEqual(["m1"]);
    expect(deps.listFavoriteMessages).toHaveBeenCalledWith({}, ADMIN);
    store.dispose();
  });

  it("pagina por cursor e, na recarga, descarta as páginas seguintes", async () => {
    deps.listFavoriteMessages
      .mockResolvedValueOnce({ items: [savedItem("m3"), savedItem("m2")], nextCursor: "c1", totalCount: 3 })
      .mockResolvedValueOnce({ items: [savedItem("m2"), savedItem("m1")], nextCursor: null, totalCount: 3 })
      .mockResolvedValueOnce({ items: [savedItem("m3"), savedItem("m2")], nextCursor: "c2", totalCount: 3 });
    const store = makeStore();
    store.start();
    await flush();

    await act(() => store.loadMore());
    expect(deps.listFavoriteMessages).toHaveBeenLastCalledWith({ cursor: "c1" }, ADMIN);
    expect(idsOf(store)).toEqual(["m3", "m2", "m1"]);
    expect(store.getSnapshot().nextCursor).toBeNull();

    await act(() => store.loadMore());
    expect(deps.listFavoriteMessages).toHaveBeenCalledTimes(2);

    for (const listener of resyncs) listener();
    await flush();
    expect(idsOf(store)).toEqual(["m3", "m2"]);
    expect(store.getSnapshot().nextCursor).toBe("c2");
    store.dispose();
  });

  it("guarda a falha da página seguinte sem perder a lista", async () => {
    deps.listFavoriteMessages
      .mockResolvedValueOnce({ items: [savedItem("m2")], nextCursor: "c1", totalCount: 2 })
      .mockRejectedValueOnce(new Error("rede"));
    const store = makeStore();
    store.start();
    await flush();

    await act(() => store.loadMore());

    expect(idsOf(store)).toEqual(["m2"]);
    expect(store.getSnapshot()).toMatchObject({ isLoadingMore: false, nextCursor: "c1" });
    expect(store.getSnapshot().loadMoreError).toBeInstanceOf(Error);
    store.dispose();
  });

  it("com a lista na tela, a recarga que falha a mantém; sem lista, fica em erro (CHAT 34.18)", async () => {
    const store = makeStore();
    store.start();
    await flush();

    deps.listFavoriteMessages.mockRejectedValue(new Error("sem internet"));
    store.load();
    await flush();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.READY);
    expect(idsOf(store)).toEqual(["m3", "m2", "m1"]);
    store.dispose();

    const empty = makeStore();
    empty.start();
    await flush();
    expect(empty.getSnapshot().status).toBe(LOAD_STATUS.ERROR);
    empty.dispose();
  });

  it("desfavoritar tira o item e desconta do total; na recusa, ele volta ao lugar (cenário 2.4)", async () => {
    const store = makeStore();
    store.start();
    await flush();

    await act(() => store.setFavorite("m2", false));
    expect(idsOf(store)).toEqual(["m3", "m1"]);
    expect(store.getSnapshot().totalCount).toBe(2);
    expect(deps.unfavoriteMessage).toHaveBeenCalledWith("conv-1", "m2", ADMIN);

    deps.unfavoriteMessage.mockRejectedValueOnce(new Error("rede"));
    await act(async () => {
      await expect(store.setFavorite("m3", false)).rejects.toThrow("rede");
    });
    expect(idsOf(store)).toEqual(["m3", "m1"]);
    expect(store.getSnapshot().totalCount).toBe(2);
    store.dispose();
  });

  it("sem conexão, a lista fica e marcar não faz nada (CHAT 34.18)", async () => {
    const store = makeStore();
    store.start();
    await flush();
    deps.isOffline.mockReturnValue(true);

    await expect(store.setFavorite("m2", false)).resolves.toBe(false);
    expect(idsOf(store)).toEqual(["m3", "m2", "m1"]);
    expect(deps.unfavoriteMessage).not.toHaveBeenCalled();
    store.dispose();
  });

  it("na lista da categoria, troca só a estrela e mantém as categorias", async () => {
    const categories = [{ id: "cat-1", name: "Plantão" }];
    deps.listCategoryMessages.mockResolvedValue({
      items: [savedItem("m1", { favorite: true, categories })],
      nextCursor: null,
      totalCount: 1,
    });
    const store = makeStore({ categoryId: "cat-1" });
    store.start();
    await flush();
    expect(deps.listCategoryMessages).toHaveBeenCalledWith("cat-1", {}, ADMIN);

    await act(() => store.setFavorite("m1", false));
    expect(store.getSnapshot()).toMatchObject({ totalCount: 1 });
    expect(store.getSnapshot().items[0].message.viewerMarks).toEqual({ favorite: false, categories });

    deps.favoriteMessage.mockRejectedValueOnce(new Error("rede"));
    await act(async () => {
      await expect(store.setFavorite("m1", true)).rejects.toThrow("rede");
    });
    expect(store.getSnapshot().items[0].message.viewerMarks.favorite).toBe(false);
    store.dispose();
  });

  it("descarta a resposta e as assinaturas ao sair", async () => {
    const page = deferred();
    deps.listFavoriteMessages.mockReturnValue(page.promise);
    const store = makeStore();
    store.start();
    store.dispose();
    page.resolve({ items: [savedItem("m1")], nextCursor: null, totalCount: 1 });
    await flush();

    expect(store.getSnapshot().status).toBe(LOAD_STATUS.LOADING);
    expect(resyncs.size).toBe(0);
  });
});

describe("favoritas sobre o mock de cliente", () => {
  let renderer;
  let result;

  function Probe({ context }) {
    result = useSavedMessages(context);
    return null;
  }

  async function render(context) {
    await act(async () => {
      renderer = create(React.createElement(Probe, { context }));
    });
    await flush();
  }

  beforeEach(() => {
    resetChatMock();
    resetSavedMessagesMock();
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
    realtimeClient.stop();
  });

  it("fica vazia sem favoritas (CHAT 34.10)", async () => {
    await render(ADMIN);

    expect(result).toMatchObject({ isLoading: false, isEmpty: true, totalCount: 0, canMark: true });
  });

  it("favoritar na conversa marca a mensagem e a põe na lista, com as categorias (cenário 2.1)", async () => {
    const page = await chat.listConversationMessages(IDS.group, {}, ADMIN);
    const [first, second] = page.items;
    const store = createConversationMessagesStore(IDS.group, ADMIN, {
      deps: {
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeInteraction: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
        hasRecentInteraction: () => true,
      },
    });
    store.start();
    await flush();
    const toggle = createFavoriteToggle(ADMIN);
    const favorite = (message) =>
      toggle({
        conversationId: IDS.group,
        messageId: message.id,
        favorite: true,
        apply: () => store.patchMessage(message.id, (current) => withFavorite(current, true)),
        revert: () => store.patchMessage(message.id, (current) => withFavorite(current, false)),
      });

    await act(() => favorite(first));
    await act(() => favorite(second));
    const category = await saved.createMessageCategory({ name: "Plantão" }, ADMIN);
    await saved.setMessageCategories(IDS.group, first.id, { categoryIds: [category.id] }, ADMIN);
    const marked = store.getSnapshot().messages.find((message) => message.id === first.id);
    expect(favoriteActionOf(marked)).toBe(FAVORITE_ACTION.UNFAVORITE);
    store.dispose();

    await render(ADMIN);
    expect(result).toMatchObject({ isEmpty: false, totalCount: 2 });
    const item = result.items.find((entry) => entry.message.id === first.id);
    expect(item.conversation).toMatchObject({ id: IDS.group });
    expect(item.message.viewerMarks).toEqual({
      favorite: true,
      categories: [{ id: category.id, name: "Plantão" }],
    });
  });

  it("desfavoritar tira da lista, e outra pessoa não vê a marcação (cenários 2.2 e 2.4)", async () => {
    const page = await chat.listConversationMessages(IDS.direct, {}, ADMIN);
    const messageId = page.items[0].id;
    await saved.favoriteMessage(IDS.direct, messageId, ADMIN);
    await render(ADMIN);
    expect(result.totalCount).toBe(1);

    await act(() => result.setFavorite(messageId, false));
    expect(result).toMatchObject({ totalCount: 0, isEmpty: true });
    await expect(saved.listFavoriteMessages({}, ADMIN)).resolves.toMatchObject({ totalCount: 0 });

    await saved.favoriteMessage(IDS.direct, messageId, ADMIN);
    const seenByCarlos = await chat.listConversationMessages(IDS.direct, {}, CARLOS);
    const message = seenByCarlos.items.find((item) => item.id === messageId);
    expect(isFavoriteMessage(message)).toBe(false);
  });

  it("quem saiu não favorita mais (404), e a favorita feita continua na lista (cenário 2.5, D-034-3)", async () => {
    await saved.favoriteMessage(IDS.group, "msg-group-3", CARLOS);
    await chat.leaveConversation(IDS.group, {}, CARLOS);

    const refusal = await saved.favoriteMessage(IDS.group, "msg-group-2", CARLOS).catch((error) => error);
    expect(refusal).toMatchObject({ status: 404, code: "CONVERSATION_NOT_FOUND" });

    await render(CARLOS);
    expect(result.totalCount).toBe(1);
    expect(result.items[0]).toMatchObject({
      message: { id: "msg-group-3", viewerMarks: { favorite: true } },
      conversation: { id: IDS.group },
    });
  });
});
