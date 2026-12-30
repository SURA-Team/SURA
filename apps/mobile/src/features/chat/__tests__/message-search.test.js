// Busca no histórico (SPEC-033, T016): o mock da busca no formato do contrato
// (resultados com trecho, autor, conversa e data, das mais recentes para as
// mais antigas; sem diferença de caixa e acento; página por cursor), a espera
// de 400 ms sem digitar, o descarte da resposta de um texto antigo, o mínimo
// de 2 caracteres e a tela "Buscar mensagens": inicial, carregando, resultados,
// vazio (cenário 1.4, CHAT 33.04), erro com "Tentar novamente" (CHAT 33.08),
// sem conexão (CHAT 33.09), carregar mais ao rolar (cenário 1.5) e tocar no
// resultado, que abre a conversa na mensagem pelo `aroundSeq` (cenário 1.2,
// CHAT 33.07).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockRealtimeStatus = { isOffline: false };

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
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/features/chat/useRealtimeStatus", () => () => ({
  isOffline: mockRealtimeStatus.isOffline,
  reconnectedNotice: null,
  hideReconnectedNotice: () => {},
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Icon = require("@/components/ui/Icon").default;
const searchService = require("@/services/chat/search-service");
const chat = require("@/services/chat/chat-service");
const { buildMockExcerpt } = require("@/services/chat/search-service.mock");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const {
  EMPTY_SEARCH_FILTERS,
  SEARCH_TEXTS,
  canSearch,
  emptyDescriptionOf,
  mergeResultPages,
  resultDateLabelOf,
  resultOriginOf,
  resultRouteOf,
  resultsCountLabelOf,
} = require("@/features/chat/search-model");
const { SEARCH_STATUS, createMessageSearchStore } = require("@/features/chat/useMessageSearch");
const SearchResultRow = require("@/features/chat/components/SearchResultRow").default;
const MessageSearchScreen = require("../../../app/chat/search").default;
const { isNearEnd } = require("../../../app/chat/search");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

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

/** Relógio manual para a espera de 400 ms. */
function manualTimers() {
  const pending = new Map();
  let next = 0;

  return {
    deps: {
      setTimeout: (callback, ms) => {
        next += 1;
        pending.set(next, { callback, ms });
        return next;
      },
      clearTimeout: (id) => pending.delete(id),
    },
    pending,
    fire() {
      const entries = [...pending.entries()];
      pending.clear();
      for (const [, { callback }] of entries) callback();
    },
  };
}

const resultItem = (id, overrides = {}) => ({
  message: {
    id,
    conversationId: "conv-1",
    seq: 7,
    author: { id: "user-2", name: "Carlos Pereira", status: "active" },
    body: "Pessoal, o hóspede do 304 pediu late checkout.",
    createdAt: "2026-12-18T12:00:00.000Z",
  },
  conversation: { id: "conv-1", type: "group", name: "Recepção — Turno da noite" },
  excerpt: "Pessoal, o hóspede do 304 pediu late checkout.",
  ...overrides,
});

beforeEach(() => {
  resetChatMock();
  resetSavedMessagesMock();
  mockRealtimeStatus.isOffline = false;
  router.push.mockClear();
});

afterEach(() => {
  jest.restoreAllMocks();
});

describe("mock da busca no formato do contrato (T003)", () => {
  it("devolve trecho, autor, conversa e data, das mais recentes para as mais antigas (cenário 1.1)", async () => {
    const page = await searchService.searchMessages({ q: "escala" }, ADMIN);

    expect(page.nextCursor).toBeNull();
    expect(page.items.length).toBeGreaterThanOrEqual(2);
    for (const item of page.items) {
      expect(item).toEqual(
        expect.objectContaining({
          message: expect.objectContaining({ id: expect.any(String), seq: expect.any(Number), author: expect.any(Object) }),
          conversation: expect.objectContaining({ id: expect.any(String), type: expect.any(String) }),
          excerpt: expect.any(String),
        }),
      );
      expect(item.message.clientMessageId).toBeUndefined();
      expect(item.excerpt.toLowerCase()).toContain("escala");
    }
    const dates = page.items.map((item) => item.message.createdAt);
    expect([...dates].sort().reverse()).toEqual(dates);
  });

  it("acha sem diferença de caixa e acento, e pelo texto sem formatação (cenário 1.3)", async () => {
    await chat.sendMessage(IDS.group, { clientMessageId: "3f0c1a52-8d4b-4c6e-9a1f-2b7d5e6c8a90", body: "A **chave do Depósito** fica na recepção." }, ADMIN);

    const plain = await searchService.searchMessages({ q: "deposito" }, ADMIN);
    const upper = await searchService.searchMessages({ q: "CHAVE DO DEPÓSITO" }, ADMIN);

    expect(plain.items).toHaveLength(1);
    expect(plain.items[0].excerpt).toBe("A chave do Depósito fica na recepção.");
    expect(upper.items.map((item) => item.message.id)).toEqual(plain.items.map((item) => item.message.id));
  });

  it("devolve página vazia quando nada tem a palavra (cenário 1.4)", async () => {
    await expect(searchService.searchMessages({ q: "reembolso" }, ADMIN)).resolves.toEqual({ items: [], nextCursor: null });
  });

  it("pagina por cursor sem repetir nem perder resultado (cenário 1.5)", async () => {
    const all = await searchService.searchMessages({ q: "e" + "s" }, ADMIN);
    const first = await searchService.searchMessages({ q: "es", limit: 2 }, ADMIN);
    expect(first.items).toHaveLength(2);
    expect(first.nextCursor).toEqual(expect.any(String));

    const second = await searchService.searchMessages({ q: "es", limit: 2, cursor: first.nextCursor }, ADMIN);
    const ids = [...first.items, ...second.items].map((item) => item.message.id);
    expect(ids).toEqual(all.items.slice(0, ids.length).map((item) => item.message.id));
    expect(new Set(ids).size).toBe(ids.length);

    await expect(
      searchService.searchMessages({ q: "es", limit: 3, cursor: first.nextCursor }, ADMIN),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR", details: { field: "cursor" } });
  });

  it.each(["e", "J.", "!!"])("recusa %j, com menos de 2 letras ou números, no campo q", async (q) => {
    await expect(searchService.searchMessages({ q }, ADMIN)).rejects.toMatchObject({
      status: 400,
      details: { field: "q" },
    });
  });

  it("recusa a busca sem texto e sem filtro, no campo q", async () => {
    await expect(searchService.searchMessages({}, ADMIN)).rejects.toMatchObject({ status: 400, details: { field: "q" } });
  });

  it("monta o trecho de até 160 caracteres em volta da palavra, com reticências", () => {
    const text = `${"a".repeat(200)} checkout ${"b".repeat(200)}`;
    const excerpt = buildMockExcerpt(text, "CHECKOUT");

    expect(Array.from(excerpt)).toHaveLength(160);
    expect(excerpt.startsWith("…")).toBe(true);
    expect(excerpt.endsWith("…")).toBe(true);
    expect(excerpt).toContain("checkout");
    expect(buildMockExcerpt("curto", "x")).toBe("curto");
  });
});

describe("modelo da busca", () => {
  it("só busca com 2 letras ou números, ou só com filtro", () => {
    expect(canSearch("", EMPTY_SEARCH_FILTERS)).toBe(false);
    expect(canSearch(" e ", EMPTY_SEARCH_FILTERS)).toBe(false);
    expect(canSearch("e", { ...EMPTY_SEARCH_FILTERS, person: { id: "u", name: "Ana" } })).toBe(false);
    expect(canSearch("es", EMPTY_SEARCH_FILTERS)).toBe(true);
    // O servidor não conta os símbolos.
    expect(["J.", "R$", "!!", "❤️"].filter((text) => canSearch(text, EMPTY_SEARCH_FILTERS))).toEqual([]);
    expect(["J. R", "R$ 5", "10", "é ó"].every((text) => canSearch(text, EMPTY_SEARCH_FILTERS))).toBe(true);
    expect(canSearch("", { ...EMPTY_SEARCH_FILTERS, person: { id: "u", name: "Ana" } })).toBe(true);
    expect(canSearch("x".repeat(101), EMPTY_SEARCH_FILTERS)).toBe(false);
  });

  it("monta a origem com 'Você', a data e a rota em volta da mensagem", () => {
    const item = resultItem("m1");
    expect(resultOriginOf(item, "user-9")).toBe("Carlos Pereira · Recepção — Turno da noite");
    expect(resultOriginOf(item, "user-2")).toBe("Você · Recepção — Turno da noite");
    expect(resultRouteOf(item)).toBe("/chat/conv-1?open=message&seq=7");

    const now = new Date(2026, 11, 18, 15, 0);
    expect(resultDateLabelOf(new Date(2026, 11, 18, 9, 0).toISOString(), now)).toBe("Hoje");
    expect(resultDateLabelOf(new Date(2026, 11, 17, 9, 0).toISOString(), now)).toBe("Ontem");
    expect(resultDateLabelOf(new Date(2026, 10, 28, 9, 0).toISOString(), now)).toBe("28/11");
    expect(resultsCountLabelOf(1)).toBe("1 mensagem");
    expect(resultsCountLabelOf(4)).toBe("4 mensagens");
  });

  it("escreve a frase do vazio com o texto e a pessoa (CHAT 33.04)", () => {
    const filters = { ...EMPTY_SEARCH_FILTERS, person: { id: "user-2", name: "Carlos Pereira" } };
    expect(emptyDescriptionOf("reembolso", filters)).toBe("Não há mensagens com “reembolso” de Carlos Pereira.");
    expect(emptyDescriptionOf("reembolso", EMPTY_SEARCH_FILTERS)).toBe("Não há mensagens com “reembolso”.");
    expect(emptyDescriptionOf("", EMPTY_SEARCH_FILTERS)).toBeNull();
  });

  it("junta as páginas sem repetir resultado", () => {
    expect(mergeResultPages([resultItem("m1")], [resultItem("m1"), resultItem("m2")]).map((item) => item.message.id)).toEqual([
      "m1",
      "m2",
    ]);
  });
});

describe("estado da busca (T021)", () => {
  it("espera 400 ms sem digitar e chama uma vez só com o último texto", async () => {
    const timers = manualTimers();
    const searchMessages = jest.fn(async () => ({ items: [resultItem("m1")], nextCursor: null }));
    const store = createMessageSearchStore(ADMIN, { deps: { searchMessages, ...timers.deps } });

    store.search("ch", EMPTY_SEARCH_FILTERS);
    store.search("che", EMPTY_SEARCH_FILTERS);
    store.search("checkout", EMPTY_SEARCH_FILTERS);
    expect(store.getSnapshot().status).toBe(SEARCH_STATUS.LOADING);
    expect([...timers.pending.values()].map((entry) => entry.ms)).toEqual([400]);
    expect(searchMessages).not.toHaveBeenCalled();

    timers.fire();
    await flush();

    expect(searchMessages).toHaveBeenCalledTimes(1);
    expect(searchMessages).toHaveBeenCalledWith(expect.objectContaining({ q: "checkout" }), ADMIN);
    expect(store.getSnapshot().status).toBe(SEARCH_STATUS.READY);
  });

  it("não chama com uma letra e volta ao estado inicial", () => {
    const timers = manualTimers();
    const searchMessages = jest.fn();
    const store = createMessageSearchStore(ADMIN, { deps: { searchMessages, ...timers.deps } });

    store.search("checkout", EMPTY_SEARCH_FILTERS);
    store.search("c", EMPTY_SEARCH_FILTERS);

    expect(timers.pending.size).toBe(0);
    expect(store.getSnapshot().status).toBe(SEARCH_STATUS.IDLE);
    expect(searchMessages).not.toHaveBeenCalled();
  });

  it("descarta a resposta de um texto que já mudou", async () => {
    const old = deferred();
    const recent = deferred();
    const searchMessages = jest.fn().mockReturnValueOnce(old.promise).mockReturnValueOnce(recent.promise);
    const store = createMessageSearchStore(ADMIN, { deps: { searchMessages }, debounceMs: 0 });

    store.search("checkout", EMPTY_SEARCH_FILTERS);
    store.search("escala", EMPTY_SEARCH_FILTERS);
    recent.resolve({ items: [resultItem("novo")], nextCursor: null });
    await flush();
    old.resolve({ items: [resultItem("antigo")], nextCursor: null });
    await flush();

    expect(store.getSnapshot().items.map((item) => item.message.id)).toEqual(["novo"]);
  });

  it("carrega a página seguinte pelo cursor e junta à lista (cenário 1.5)", async () => {
    const searchMessages = jest
      .fn()
      .mockResolvedValueOnce({ items: [resultItem("m1"), resultItem("m2")], nextCursor: "c1" })
      .mockResolvedValueOnce({ items: [resultItem("m2"), resultItem("m3")], nextCursor: null });
    const store = createMessageSearchStore(ADMIN, { deps: { searchMessages }, debounceMs: 0 });

    store.search("checkout", EMPTY_SEARCH_FILTERS);
    await flush();
    await store.loadMore();

    expect(searchMessages).toHaveBeenLastCalledWith(expect.objectContaining({ q: "checkout", cursor: "c1" }), ADMIN);
    expect(store.getSnapshot().items.map((item) => item.message.id)).toEqual(["m1", "m2", "m3"]);
    expect(store.getSnapshot().nextCursor).toBeNull();
  });

  it("guarda o erro e repete a busca no 'Tentar novamente'", async () => {
    const searchMessages = jest
      .fn()
      .mockRejectedValueOnce(new ApiRequestError("fora", { status: 503, code: "SERVICE_UNAVAILABLE" }))
      .mockResolvedValueOnce({ items: [], nextCursor: null });
    const store = createMessageSearchStore(ADMIN, { deps: { searchMessages }, debounceMs: 0 });

    store.search("checkout", EMPTY_SEARCH_FILTERS);
    await flush();
    expect(store.getSnapshot().status).toBe(SEARCH_STATUS.ERROR);

    store.retry();
    await flush();
    expect(searchMessages).toHaveBeenCalledTimes(2);
    expect(store.getSnapshot()).toMatchObject({ status: SEARCH_STATUS.READY, items: [] });
  });
});

describe("tela Buscar mensagens (T022)", () => {
  let screen;

  async function renderScreen(user = ADMIN_USER) {
    mockSession.user = user;
    await act(async () => {
      screen = create(React.createElement(MessageSearchScreen));
    });
    await flush();
  }

  afterEach(() => {
    if (screen) act(() => screen.unmount());
    screen = null;
  });

  const texts = () => screen.root.findAllByType(Text).map((node) => node.props.children);
  const byLabel = (label) =>
    screen.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
  const input = () =>
    screen.root.find(
      (node) => node.props.accessibilityLabel === SEARCH_TEXTS.placeholder && typeof node.props.onChangeText === "function",
    );

  async function type(text) {
    await act(async () => input().props.onChangeText(text));
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 450));
    });
    await flush();
  }

  it("a seta do Voltar é roxa, como nas outras telas do Chat (AJUSTE-033)", async () => {
    await renderScreen();
    const arrow = screen.root.findAllByType(Icon).find((node) => node.props.name === "arrow-left");

    expect(arrow.props.color).toBe("#4A45C0");
  });

  it("começa com a dica de 2 letras e continua nela com uma letra (CHAT 33.01)", async () => {
    const spy = jest.spyOn(searchService, "searchMessages");
    await renderScreen();

    expect(texts()).toEqual(expect.arrayContaining([SEARCH_TEXTS.title, SEARCH_TEXTS.hintTitle, "Pessoa", "Período", "Conversa", "Categoria"]));
    // Os ícones dos quatro filtros, na ordem do frame (AJUSTE-002).
    const icons = screen.root.findAllByType(Icon).map((icon) => icon.props.name);
    expect(icons.filter((name) => ["user", "calendar", "thread", "tag"].includes(name))).toEqual([
      "user",
      "calendar",
      "thread",
      "tag",
    ]);
    await type("c");
    expect(texts()).toContain(SEARCH_TEXTS.hintTitle);
    expect(spy).not.toHaveBeenCalled();
  });

  it("mostra o carregando e depois os resultados (CHAT 33.02 e 33.03)", async () => {
    const pending = deferred();
    jest.spyOn(searchService, "searchMessages").mockReturnValue(pending.promise);
    await renderScreen();

    await type("checkout");
    expect(texts()).toContain(SEARCH_TEXTS.loading);
    expect(screen.root.findAll((node) => node.props.testID === "skeleton-row" && typeof node.type === "string")).toHaveLength(4);

    await act(async () => pending.resolve({ items: [resultItem("m1"), resultItem("m2")], nextCursor: null }));
    await flush();
    expect(texts()).toEqual(expect.arrayContaining(["2 mensagens", SEARCH_TEXTS.newestFirst, SEARCH_TEXTS.footnote]));
    expect(screen.root.findAllByType(SearchResultRow)).toHaveLength(2);
  });

  it("tocar no resultado abre a conversa na mensagem pelo aroundSeq (cenário 1.2, CHAT 33.07)", async () => {
    await renderScreen();
    await type("checkout");

    const rows = screen.root.findAllByType(SearchResultRow);
    expect(rows).toHaveLength(1);
    const { item } = rows[0].props;
    expect(item.conversation.id).toBe(IDS.group);
    await act(async () => rows[0].props.onOpen(item));

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}?open=message&seq=${item.message.seq}`);
  });

  it("mostra o vazio quando nada tem a palavra, sem 'Limpar filtros' sem filtro (cenário 1.4, CHAT 33.04)", async () => {
    await renderScreen();
    await type("reembolso");

    expect(texts()).toEqual(expect.arrayContaining([SEARCH_TEXTS.emptyTitle, "Não há mensagens com “reembolso”."]));
    expect(texts()).not.toContain(SEARCH_TEXTS.clearFilters);
  });

  it("pede a página seguinte ao rolar perto do fim (cenário 1.5)", async () => {
    const spy = jest
      .spyOn(searchService, "searchMessages")
      .mockResolvedValueOnce({ items: [resultItem("m1")], nextCursor: "c1" })
      .mockResolvedValueOnce({ items: [resultItem("m2")], nextCursor: null });
    await renderScreen();
    await type("checkout");
    // Ainda há páginas: o total não aparece (o contrato não o traz).
    expect(texts()).not.toContain("1 mensagem");

    const scroll = screen.root.find((node) => typeof node.props.onScroll === "function");
    const nativeEvent = { layoutMeasurement: { height: 800 }, contentOffset: { y: 400 }, contentSize: { height: 1300 } };
    expect(isNearEnd(nativeEvent)).toBe(true);
    await act(async () => scroll.props.onScroll({ nativeEvent }));
    await flush();

    expect(spy).toHaveBeenLastCalledWith(expect.objectContaining({ cursor: "c1" }), expect.anything());
    expect(screen.root.findAllByType(SearchResultRow)).toHaveLength(2);
    expect(texts()).toContain("2 mensagens");
  });

  it("mostra o erro com 'Tentar novamente', que repete a busca (CHAT 33.08)", async () => {
    const spy = jest
      .spyOn(searchService, "searchMessages")
      .mockRejectedValueOnce(new ApiRequestError("fora", { status: 503, code: "SERVICE_UNAVAILABLE" }))
      .mockResolvedValueOnce({ items: [resultItem("m1")], nextCursor: null });
    await renderScreen();
    await type("checkout");

    expect(texts()).toEqual(expect.arrayContaining([SEARCH_TEXTS.errorTitle, SEARCH_TEXTS.errorText]));
    await act(async () => byLabel(SEARCH_TEXTS.retry).props.onPress());
    await flush();

    expect(spy).toHaveBeenCalledTimes(2);
    expect(screen.root.findAllByType(SearchResultRow)).toHaveLength(1);
  });

  it("sem conexão, mostra a faixa e não busca (CHAT 33.09)", async () => {
    mockRealtimeStatus.isOffline = true;
    const spy = jest.spyOn(searchService, "searchMessages");
    await renderScreen();

    expect(texts()).toContain(SEARCH_TEXTS.offline);
    expect(texts()).not.toContain(SEARCH_TEXTS.hintTitle);
    expect(input().props.editable).toBe(false);
    await type("checkout");
    expect(spy).not.toHaveBeenCalled();
  });
});
