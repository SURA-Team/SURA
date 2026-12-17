// Favoritas (SPEC-034, T047 a T050): "Favoritar" ou
// "Desfavoritar" pelo `viewerMarks` (cenários 2.1 e 2.4); a marcação otimista
// na conversa, com volta atrás na recusa; a lista de favoritas carregando,
// vazia e preenchida, com `totalCount` e as categorias de cada item (CHAT 34.08
// a 34.10), paginada por cursor; sem conexão, a lista continua visível e
// marcar fica indisponível (CHAT 34.18). As telas (T049 e T050) ficam nos
// blocos do fim: "Favoritar" e "Desfavoritar" no menu de ações (CHAT 34.01 e
// 34.02) e "Mensagens salvas" carregando, vazia, preenchida e sem conexão
// (CHAT 34.08 a 34.10 e 34.18). Tocar numa favorita abre a conversa em volta
// da mensagem, pelo `aroundSeq` da SPEC-026 (T051; cenário 2.3).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
// Sem conexão nas telas: o estado que `useRealtimeStatus` devolve.
const mockRealtimeStatus = { isOffline: false, hide: () => {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      setParams: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/features/chat/useRealtimeStatus", () => () => ({
  isOffline: mockRealtimeStatus.isOffline,
  reconnectedNotice: null,
  hideReconnectedNotice: mockRealtimeStatus.hide,
}));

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
    // A excluída fica sem marcação: o servidor apaga a favorita e as categorias (T068).
    const deleted = { id: "m1", deletion: { by: "author", deletedAt: "2026-12-10T10:00:00Z" } };
    expect(keepViewerMarks(previous, deleted)).toBe(deleted);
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

// --- Telas (T049 e T050) ---------------------------------------------------------

const { Text } = require("react-native");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { savedOriginOf } = require("@/features/chat/components/SavedMessageRow");
const { SAVED_OFFLINE_NOTICE } = require("../../../app/chat/saved/index");
const SavedMessagesScreen = require("../../../app/chat/saved/index").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const ConversationListScreen = require("../../../app/chat/index").default;
const Icon = require("@/components/ui/Icon").default;
const { OFFLINE_ITEM_DESCRIPTION } = require("@/features/chat/components/MessageActions/saved-sections");
const { ApiRequestError } = require("@/services/http/errors");
const { colors } = require("@/theme");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");

const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

describe("telas das favoritas", () => {
  let screen;

  async function renderScreen(Screen, user, conversationId) {
    mockSession.user = user;
    mockParams.id = conversationId;
    realtimeClient.start({ roles: user.roles, userId: user.id });
    await act(async () => {
      screen = create(React.createElement(Screen));
    });
    await flush();
  }

  const texts = () => screen.root.findAllByType(Text).map((node) => node.props.children);
  const pressableByLabel = (label) =>
    screen.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
  const pressablesStartingWith = (prefix) =>
    screen.root.findAll(
      (node) =>
        typeof node.props.accessibilityLabel === "string" &&
        node.props.accessibilityLabel.startsWith(prefix) &&
        typeof node.props.onPress === "function",
    );
  const bubbleOf = (messageId) =>
    screen.root
      .findAllByType(MessageBubble)
      .find((bubble) => bubble.props.message.id === messageId && bubble.props.onLongPress);

  async function openActions(messageId) {
    await act(async () => bubbleOf(messageId).props.onLongPress());
  }

  async function press(label) {
    await act(async () => {
      await pressableByLabel(label).props.onPress();
    });
    await flush();
  }

  beforeEach(() => {
    resetChatMock();
    resetSavedMessagesMock();
    resetUserActivity();
    markUserInteraction();
    mockRealtimeStatus.isOffline = false;
    router.push.mockClear();
  });

  afterEach(() => {
    act(() => screen?.unmount());
    screen = null;
    realtimeClient.stop();
    jest.restoreAllMocks();
  });

  describe("Favoritar no menu de ações (CHAT 34.01)", () => {
    it("favorita e desfavorita a mensagem pelo menu, e o balão guarda a marcação (cenários 2.1 e 2.4)", async () => {
      const favoriteSpy = jest.spyOn(saved, "favoriteMessage");
      const unfavoriteSpy = jest.spyOn(saved, "unfavoriteMessage");
      await renderScreen(ConversationScreen, ADMIN_USER, IDS.group);

      await openActions("msg-group-1");
      expect(texts()).toEqual(expect.arrayContaining(["Fixar no topo", "Favoritar", "Só você vê"]));
      await press("Favoritar");

      expect(favoriteSpy).toHaveBeenCalledWith(IDS.group, "msg-group-1", expect.objectContaining({ userId: ADMIN_USER.id }));
      expect(isFavoriteMessage(bubbleOf("msg-group-1").props.message)).toBe(true);
      await expect(saved.listFavoriteMessages({}, ADMIN)).resolves.toMatchObject({ totalCount: 1 });

      await openActions("msg-group-1");
      expect(pressableByLabel("Desfavoritar")).toBeTruthy();
      expect(texts()).not.toContain("Favoritar");
      await press("Desfavoritar");

      expect(unfavoriteSpy).toHaveBeenCalledWith(IDS.group, "msg-group-1", expect.anything());
      expect(isFavoriteMessage(bubbleOf("msg-group-1").props.message)).toBe(false);
      await expect(saved.listFavoriteMessages({}, ADMIN)).resolves.toMatchObject({ totalCount: 0 });
    });

    it("na recusa, a marcação volta atrás e o aviso aparece", async () => {
      jest.spyOn(saved, "favoriteMessage").mockRejectedValue(Object.assign(new Error("recusada"), { status: 404 }));
      await renderScreen(ConversationScreen, ADMIN_USER, IDS.group);

      await openActions("msg-group-2");
      await press("Favoritar");

      expect(isFavoriteMessage(bubbleOf("msg-group-2").props.message)).toBe(false);
      const failure = screen.root
        .findAllByType(AppModal)
        .find((modal) => modal.props.title === "Não foi possível favoritar a mensagem");
      expect(failure.props.visible).toBe(true);
    });

    it("na favorita, Desfavoritar com a estrela cheia e Sai das suas favoritas (CHAT 34.21, 034-7)", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);
      await renderScreen(ConversationScreen, ADMIN_USER, IDS.group);

      await openActions("msg-group-1");
      const item = pressableByLabel("Desfavoritar");
      expect(item.props.accessibilityHint).toBe("Sai das suas favoritas");
      expect(item.findByType(Icon).props.name).toBe("star-fill");
      expect(texts()).toEqual(expect.arrayContaining(["Desfavoritar", "Sai das suas favoritas"]));
    });

    it("sem conexão, Favoritar fica cinza com Indisponível sem internet, sem esmaecer (CHAT 31.11, 031-4)", async () => {
      mockRealtimeStatus.isOffline = true;
      await renderScreen(ConversationScreen, ADMIN_USER, IDS.group);

      await openActions("msg-group-1");
      const item = pressableByLabel("Favoritar");
      expect(item.props.accessibilityHint).toBe(OFFLINE_ITEM_DESCRIPTION);
      expect(item.findByType(Icon).props.color).toBe(colors.palette.grey[400]);
      const style = item.props.style({ pressed: false });
      expect(style.some((entry) => entry && entry.opacity === 0.45)).toBe(false);
      const categorize = pressableByLabel("Categorizar");
      expect(categorize.props.disabled).toBe(true);
      expect(categorize.props.accessibilityHint).toBe(OFFLINE_ITEM_DESCRIPTION);
    });

    it("sem conexão, Favoritar fica indisponível (CHAT 34.18)", async () => {
      const favoriteSpy = jest.spyOn(saved, "favoriteMessage");
      mockRealtimeStatus.isOffline = true;
      await renderScreen(ConversationScreen, ADMIN_USER, IDS.group);

      await openActions("msg-group-1");
      const item = pressableByLabel("Favoritar");
      expect(item.props.disabled).toBe(true);
      expect(item.props.accessibilityState).toEqual({ disabled: true });
      expect(screen.root.findByType(MessageActions).props.message.id).toBe("msg-group-1");
      expect(favoriteSpy).not.toHaveBeenCalled();
    });
  });

  describe("Mensagens salvas, aba Favoritas", () => {
    it("carregando: o cabeçalho, as abas e três linhas em esqueleto (CHAT 34.09)", async () => {
      jest.spyOn(saved, "listFavoriteMessages").mockReturnValue(new Promise(() => {}));
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Voltar",
          "Mensagens salvas",
          "Só você vê suas favoritas e categorias.",
          "Favoritas",
          "Categorias",
        ]),
      );
      expect(screen.root.findAll((node) => node.props.testID === "skeleton-row" && typeof node.type === "string")).toHaveLength(3);
      expect(texts()).not.toContain("Nenhuma mensagem favorita");
    });

    it("vazia: Nenhuma mensagem favorita (CHAT 34.10)", async () => {
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "Nenhuma mensagem favorita",
          "Toque e segure uma mensagem e escolha “Favoritar” para guardá-la aqui.",
        ]),
      );
      expect(texts().some((text) => typeof text === "string" && text.includes("favoritas ·"))).toBe(false);
    });

    it("preenchida: total, autor e conversa, texto, categorias e estrela; a estrela desfavorita (CHAT 34.08, cenários 2.1 e 2.4)", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);
      await saved.favoriteMessage(IDS.direct, "msg-direct-3", ADMIN);
      const category = await saved.createMessageCategory({ name: "Hóspedes VIP" }, ADMIN);
      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [category.id] }, ADMIN);
      const { items } = await saved.listFavoriteMessages({}, ADMIN);
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      expect(texts()).toEqual(
        expect.arrayContaining([
          "2 favoritas · de todas as conversas",
          "Pessoal, o hóspede do 304 pediu late checkout.",
          "Pode me mandar a escala de amanhã?",
          "Hóspedes VIP",
          "Hoje",
          ...items.map(savedOriginOf),
        ]),
      );
      expect(items.map(savedOriginOf).find((origin) => origin.includes("Turno da noite"))).toBeTruthy();
      const stars = pressablesStartingWith("Desfavoritar mensagem de");
      expect(stars).toHaveLength(2);
      expect(stars.every((star) => star.props.disabled === false)).toBe(true);

      await act(async () => {
        await stars[0].props.onPress();
      });
      await flush();

      expect(texts()).toContain("1 favorita · de todas as conversas");
      expect(pressablesStartingWith("Desfavoritar mensagem de")).toHaveLength(1);
      await expect(saved.listFavoriteMessages({}, ADMIN)).resolves.toMatchObject({ totalCount: 1 });
    });

    it("tocar numa favorita abre a conversa em volta da mensagem (cenário 2.3)", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);
      const [item] = (await saved.listFavoriteMessages({}, ADMIN)).items;
      expect(Number.isInteger(item.message.seq)).toBe(true);
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      await act(async () => {
        pressablesStartingWith(savedOriginOf(item))[0].props.onPress();
      });

      expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}?open=message&seq=${item.message.seq}`);
    });

    it("a conversa aberta pela favorita pede a janela em volta dela e se posiciona nela (cenário 2.3)", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);
      const [item] = (await saved.listFavoriteMessages({}, ADMIN)).items;
      const listSpy = jest.spyOn(chat, "listConversationMessages");
      mockParams.open = "message";
      mockParams.seq = String(item.message.seq);
      try {
        await renderScreen(ConversationScreen, ADMIN_USER, IDS.group);

        expect(listSpy).toHaveBeenCalledWith(IDS.group, { aroundSeq: item.message.seq }, expect.anything());
        expect(screen.root.findByType(MessageArea).props.anchorSeq).toBe(item.message.seq);
        expect(screen.root.findByType(MessageArea).props.messages.map((message) => message.id)).toContain(
          "msg-group-1",
        );
      } finally {
        delete mockParams.open;
        delete mockParams.seq;
      }
    });

    it("sem conexão: a faixa no topo, a lista visível e a estrela indisponível (CHAT 34.18)", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);
      mockRealtimeStatus.isOffline = true;
      const unfavoriteSpy = jest.spyOn(saved, "unfavoriteMessage");
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      expect(texts()).toEqual(
        expect.arrayContaining([SAVED_OFFLINE_NOTICE, "Pessoal, o hóspede do 304 pediu late checkout."]),
      );
      // O frame do sem conexão não traz o total.
      expect(texts()).not.toContain("1 favorita · de todas as conversas");
      const [star] = pressablesStartingWith("Desfavoritar mensagem de");
      expect(star.props.disabled).toBe(true);
      expect(unfavoriteSpy).not.toHaveBeenCalled();
    });

    it("Carregar mais sem conexão avisa como o CHAT 22 (034-10)", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);
      const firstPage = await saved.listFavoriteMessages({}, ADMIN);
      jest
        .spyOn(saved, "listFavoriteMessages")
        .mockResolvedValueOnce({ ...firstPage, totalCount: 2, nextCursor: "c2" })
        .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      await press("Carregar mais favoritas");

      expect(texts()).toEqual(expect.arrayContaining(["Sem conexão", "Verifique sua internet e tente novamente."]));
      expect(pressableByLabel("Tentar novamente")).toBeTruthy();
    });

    it("falha da primeira carga sem lista: o erro, sem a faixa", async () => {
      jest.spyOn(saved, "listFavoriteMessages").mockRejectedValue(Object.assign(new Error("erro"), { status: 500 }));
      await renderScreen(SavedMessagesScreen, ADMIN_USER);

      expect(texts()).toContain("Não foi possível carregar as favoritas");
      expect(texts()).not.toContain(SAVED_OFFLINE_NOTICE);
    });
  });
});

describe("entrada de Mensagens salvas na lista de conversas (T053; CHAT 22.01, DEC-102 q1)", () => {
  let screen;

  beforeEach(() => {
    resetChatMock();
    resetSavedMessagesMock();
    router.push.mockClear();
  });

  afterEach(() => {
    act(() => screen?.unmount());
    screen = null;
  });

  it("o botão de 44 com o bookmark, à direita do título, abre Mensagens salvas na aba Favoritas", async () => {
    mockSession.user = ADMIN_USER;
    await act(async () => {
      screen = create(React.createElement(ConversationListScreen));
    });
    await flush();

    const button = screen.root.find(
      (node) => node.props.accessibilityLabel === "Mensagens salvas" && typeof node.props.onPress === "function",
    );
    expect(button.props.accessibilityRole).toBe("button");
    expect(button.findByType(Icon).props).toMatchObject({ name: "bookmark", size: 24 });
    const [style] = button.props.style({ pressed: false });
    expect(style).toMatchObject({ width: 44, height: 44 });

    await act(async () => button.props.onPress());
    expect(router.push).toHaveBeenCalledWith("/chat/saved");

    act(() => screen.unmount());
    screen = null;
    realtimeClient.start({ roles: ADMIN_USER.roles, userId: ADMIN_USER.id });
    await act(async () => {
      screen = create(React.createElement(SavedMessagesScreen));
    });
    await flush();
    const favoritesTab = screen.root.find(
      (node) => node.props.accessibilityRole === "tab" && node.props.accessibilityLabel === "Favoritas",
    );
    expect(favoritesTab.props.accessibilityState).toEqual({ selected: true });
    realtimeClient.stop();
  });
});

// --- Marcas no balão (CHAT 34.23) --------------------------------------------------

describe("marcas no balão: fixada, favorita e categorizada", () => {
  const baseMessage = Object.freeze({
    id: "m-marcas",
    body: "Check-in às 15h",
    createdAt: "2026-12-15T12:00:00.000Z",
    author: { name: "Ana Souza" },
  });

  function iconNamesOf(props) {
    let tree;
    act(() => {
      tree = create(React.createElement(MessageBubble, { isOwn: false, ...props }));
    });
    const names = tree.root.findAllByType(Icon).map((icon) => icon.props.name);
    act(() => tree.unmount());
    return names;
  }

  it("sem marcas, nenhum ícone de marca", () => {
    expect(iconNamesOf({ message: baseMessage })).toEqual([]);
  });

  it("favorita mostra a estrela cheia", () => {
    const message = { ...baseMessage, viewerMarks: { favorite: true, categories: [] } };
    expect(iconNamesOf({ message })).toEqual(["star-fill"]);
  });

  it("categorizada mostra o marcador", () => {
    const message = { ...baseMessage, viewerMarks: { favorite: false, categories: [{ id: "c1", name: "Escala" }] } };
    expect(iconNamesOf({ message })).toEqual(["bookmark-fill"]);
  });

  it("fixada, favorita e categorizada mostram os três, nessa ordem", () => {
    const message = { ...baseMessage, viewerMarks: { favorite: true, categories: [{ id: "c1", name: "Escala" }] } };
    expect(iconNamesOf({ message, isPinned: true })).toEqual(["pin-fill", "star-fill", "bookmark-fill"]);
  });
});
