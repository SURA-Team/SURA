// Filtros da busca (SPEC-033, T037): pessoa (cenário 3.1), período em UTC
// pelos limites do dia local, com `createdTo` exclusivo (cenário 3.2),
// conversa de qualquer tipo (cenário 3.3), categoria pessoal (cenário 3.4),
// filtros combinados sem resultado, com "Limpar filtros" (cenário 3.5, CHAT
// 33.04), as pessoas do filtro (cenário 3.6), a folha "Filtros" (CHAT 33.05)
// e os filtros ativos na barra (CHAT 33.06).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockRoute = { params: {}, canGoBack: false };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      setParams: jest.fn(),
      canGoBack: () => mockRoute.canGoBack,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockRoute.params,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/features/chat/useRealtimeStatus", () => () => ({
  isOffline: false,
  reconnectedNotice: null,
  hideReconnectedNotice: () => {},
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { router } = require("expo-router");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const searchService = require("@/services/chat/search-service");
const saved = require("@/services/chat/saved-messages-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const {
  EMPTY_SEARCH_FILTERS,
  SEARCH_TEXTS,
  findSearchPeriodErrors,
  hasActiveFilters,
  initialSearchFiltersOf,
  initialSearchTextOf,
  periodLabelOf,
  searchRouteOf,
  searchRouteWithText,
  toSearchParams,
} = require("@/features/chat/search-model");
const { pickDate } = require("@/components/ui/test-support/pick-date");
const SearchFilterSheet = require("@/features/chat/components/SearchFilterSheet").default;
const SearchResultRow = require("@/features/chat/components/SearchResultRow").default;
const MessageSearchScreen = require("../../../app/chat/search").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS_ID = "user-2";

async function flush() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

beforeEach(() => {
  resetChatMock();
  resetSavedMessagesMock();
});

afterEach(() => {
  jest.restoreAllMocks();
});

describe("modelo dos filtros", () => {
  it("manda o período em UTC pelos limites do dia local, com o fim exclusivo (cenário 3.2)", () => {
    const filters = {
      person: { id: CARLOS_ID, name: "Carlos Menezes" },
      from: "01/11/2026",
      to: "30/11/2026",
      conversation: { id: IDS.group, title: "Turno" },
      category: { id: "cat-1", name: "Plantão" },
    };

    expect(toSearchParams("  late   checkout ", filters)).toEqual({
      q: "late checkout",
      senderId: CARLOS_ID,
      createdFrom: new Date(2026, 10, 1).toISOString(),
      createdTo: new Date(2026, 11, 1).toISOString(),
      conversationId: IDS.group,
      categoryId: "cat-1",
    });
    expect(toSearchParams("", EMPTY_SEARCH_FILTERS)).toEqual({
      q: undefined,
      senderId: undefined,
      createdFrom: undefined,
      createdTo: undefined,
      conversationId: undefined,
      categoryId: undefined,
    });
    expect(periodLabelOf(filters)).toBe("01/11 – 30/11");
    expect(hasActiveFilters(filters)).toBe(true);
    expect(hasActiveFilters(EMPTY_SEARCH_FILTERS)).toBe(false);
  });

  it("acusa a data inexistente e o período invertido", () => {
    expect(findSearchPeriodErrors({ from: "31/02/2026", to: "" })).toHaveProperty("from");
    expect(findSearchPeriodErrors({ from: "30/11/2026", to: "01/11/2026" })).toHaveProperty("order");
    expect(findSearchPeriodErrors({ from: "01/11/2026", to: "30/11/2026" })).toEqual({});
  });
});

describe("filtros no mock da busca", () => {
  it("filtra por quem enviou, também sem texto (cenário 3.1)", async () => {
    const page = await searchService.searchMessages({ senderId: CARLOS_ID }, ADMIN);

    expect(page.items.length).toBeGreaterThan(0);
    expect(page.items.every((item) => item.message.author.id === CARLOS_ID)).toBe(true);
  });

  it("filtra pelo período, com o fim exclusivo (cenário 3.2)", async () => {
    const all = await searchService.searchMessages({ q: "checkout" }, ADMIN);
    const createdAt = all.items[0].message.createdAt;
    const instant = new Date(createdAt).getTime();

    const inside = await searchService.searchMessages(
      { q: "checkout", createdFrom: createdAt, createdTo: new Date(instant + 1).toISOString() },
      ADMIN,
    );
    const endsAtIt = await searchService.searchMessages(
      { q: "checkout", createdFrom: new Date(instant - 60000).toISOString(), createdTo: createdAt },
      ADMIN,
    );
    expect(inside.items).toHaveLength(1);
    expect(endsAtIt.items).toHaveLength(0);
    await expect(
      searchService.searchMessages({ q: "checkout", createdFrom: createdAt, createdTo: createdAt }, ADMIN),
    ).rejects.toMatchObject({ status: 400, details: { field: "createdTo" } });
  });

  it("filtra por uma conversa, e a conversa que a pessoa não lê dá página vazia (cenário 3.3)", async () => {
    const group = await searchService.searchMessages({ q: "es", conversationId: IDS.group }, ADMIN);
    const unknown = await searchService.searchMessages({ q: "es", conversationId: "conv-de-outros" }, ADMIN);

    expect(group.items.length).toBeGreaterThan(0);
    expect(group.items.every((item) => item.conversation.id === IDS.group)).toBe(true);
    expect(unknown).toEqual({ items: [], nextCursor: null });
  });

  it("filtra por uma categoria pessoal, e a de outra pessoa dá 404 (cenário 3.4)", async () => {
    const category = await saved.createMessageCategory({ name: "Plantão" }, ADMIN);
    await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [category.id] }, ADMIN);

    const page = await searchService.searchMessages({ categoryId: category.id }, ADMIN);
    expect(page.items.map((item) => item.message.id)).toEqual(["msg-group-1"]);

    await expect(
      searchService.searchMessages({ categoryId: category.id }, { roles: ["employee"], userId: CARLOS_ID }),
    ).rejects.toMatchObject({ status: 404, code: "MESSAGE_CATEGORY_NOT_FOUND" });
  });

  it("devolve página vazia com filtros combinados que nada atende (cenário 3.5)", async () => {
    await expect(
      searchService.searchMessages({ q: "checkout", senderId: ADMIN.userId }, ADMIN),
    ).resolves.toEqual({ items: [], nextCursor: null });
  });

  it("lista só as pessoas das conversas de quem busca, pelo nome (cenário 3.6)", async () => {
    const everyone = await searchService.listSearchPeople({}, ADMIN);
    const carlos = await searchService.listSearchPeople({ search: "carlos" }, ADMIN);
    const { items: found } = await searchService.searchMessages({ q: "es" }, ADMIN);
    const authors = new Set(found.map((item) => item.message.author.id));

    const names = everyone.items.map((person) => person.name);
    expect([...names].sort((a, b) => a.localeCompare(b, "pt-BR"))).toEqual(names);
    expect(carlos.items.map((person) => person.id)).toEqual([CARLOS_ID]);
    for (const id of authors) expect(everyone.items.map((person) => person.id)).toContain(id);
    await expect(searchService.listSearchPeople({ search: "c" }, ADMIN)).rejects.toMatchObject({
      status: 400,
      details: { field: "search" },
    });
  });
});

describe("folha Filtros (CHAT 33.05)", () => {
  let sheet;

  afterEach(() => {
    if (sheet) act(() => sheet.unmount());
    sheet = null;
  });

  const byLabel = (label) =>
    sheet.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
  const startsWith = (prefix) =>
    sheet.root.find(
      (node) =>
        typeof node.props.accessibilityLabel === "string" &&
        node.props.accessibilityLabel.startsWith(prefix) &&
        typeof node.props.onPress === "function",
    );
  const dateField = (label) =>
    sheet.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onChangeText === "function");

  async function renderSheet(onApply) {
    await act(async () => {
      sheet = create(
        React.createElement(SearchFilterSheet, {
          context: ADMIN,
          filters: EMPTY_SEARCH_FILTERS,
          onApply,
          onClose: () => {},
        }),
      );
    });
    await flush();
  }

  it("escolhe pessoa, período, conversa e categoria e aplica (cenários 3.1 a 3.4)", async () => {
    const category = await saved.createMessageCategory({ name: "Plantão" }, ADMIN);
    const onApply = jest.fn();
    await renderSheet(onApply);

    const texts = sheet.root.findAllByType(Text).map((node) => node.props.children);
    expect(texts).toEqual(
      expect.arrayContaining(["Filtros", "PESSOA", "DE", "ATÉ", "CONVERSA", "CATEGORIA", "Todas as categorias"]),
    );

    await act(async () => startsWith("Pessoa:").props.onPress());
    await flush();
    await act(async () => startsWith("Carlos").props.onPress());

    await act(async () => dateField("De").props.onChangeText("01112026"));
    await act(async () => dateField("Até").props.onChangeText("30112026"));

    await act(async () => startsWith("Conversa:").props.onPress());
    await flush();
    const conversationOption = sheet.root.findAll(
      (node) =>
        node.props.accessibilityRole === "radio" &&
        typeof node.props.onPress === "function" &&
        node.props.accessibilityLabel !== "Todas as conversas",
    )[0];
    await act(async () => conversationOption.props.onPress());

    await act(async () => startsWith("Categoria:").props.onPress());
    await flush();
    await act(async () => byLabel("Plantão").props.onPress());

    await act(async () => byLabel("Aplicar filtros").props.onPress());

    expect(onApply).toHaveBeenCalledWith({
      person: { id: CARLOS_ID, name: expect.stringContaining("Carlos") },
      from: "01/11/2026",
      to: "30/11/2026",
      conversation: { id: expect.any(String), title: expect.any(String) },
      category: { id: category.id, name: "Plantão" },
    });
  });

  it("o período também vem do calendário (CHAT 33.05)", async () => {
    await renderSheet(jest.fn());

    await pickDate(sheet.root, "Abrir o calendário: De", new Date(2026, 10, 1));
    await pickDate(sheet.root, "Abrir o calendário: Até", new Date(2026, 10, 30));

    expect(dateField("De").props.value).toBe("01/11/2026");
    expect(dateField("Até").props.value).toBe("30/11/2026");
  });

  it("não aplica o período invertido e mostra o erro", async () => {
    const onApply = jest.fn();
    await renderSheet(onApply);

    await act(async () => dateField("De").props.onChangeText("30112026"));
    await act(async () => dateField("Até").props.onChangeText("01112026"));
    await act(async () => byLabel("Aplicar filtros").props.onPress());

    expect(onApply).not.toHaveBeenCalled();
    expect(sheet.root.findAllByType(Text).map((node) => node.props.children)).toContain(
      "A data final não pode ser antes da inicial.",
    );
  });
});

describe("filtros na tela (CHAT 33.04 e 33.06)", () => {
  let screen;

  afterEach(() => {
    if (screen) act(() => screen.unmount());
    screen = null;
  });

  const texts = () => screen.root.findAllByType(Text).map((node) => node.props.children);
  const byLabel = (label) =>
    screen.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");

  async function renderAndFilterByCarlos(text) {
    mockSession.user = ADMIN_USER;
    await act(async () => {
      screen = create(React.createElement(MessageSearchScreen));
    });
    await flush();
    if (text) {
      const input = screen.root.find(
        (node) => node.props.accessibilityLabel === SEARCH_TEXTS.placeholder && typeof node.props.onChangeText === "function",
      );
      await act(async () => input.props.onChangeText(text));
    }
    await act(async () => byLabel("Filtrar por pessoa").props.onPress());
    await flush();
    const sheet = screen.root.findByType(SearchFilterSheet);
    await act(async () => sheet.props.onApply({ ...EMPTY_SEARCH_FILTERS, person: { id: CARLOS_ID, name: "Carlos Menezes" } }));
    await flush();
  }

  it("mostra o filtro ativo, busca na hora e oferece 'Limpar filtros' no vazio (cenário 3.5)", async () => {
    const spy = jest.spyOn(searchService, "searchMessages");
    await renderAndFilterByCarlos("reembolso");

    expect(spy).toHaveBeenLastCalledWith(expect.objectContaining({ q: "reembolso", senderId: CARLOS_ID }), expect.anything());
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Carlos Menezes",
        SEARCH_TEXTS.emptyTitle,
        "Não há mensagens com “reembolso” de Carlos Menezes.",
        SEARCH_TEXTS.clearFilters,
      ]),
    );
    expect(byLabel("Retirar Carlos Menezes")).toBeTruthy();

    await act(async () => byLabel(SEARCH_TEXTS.clearFilters).props.onPress());
    await flush();
    expect(texts()).not.toContain("Carlos Menezes");
    expect(texts()).toContain("Pessoa");
  });

  it("com filtro e resultados, troca 'Mais recentes primeiro' por 'Limpar filtros' (CHAT 33.06)", async () => {
    await renderAndFilterByCarlos("");

    expect(screen.root.findAllByType(SearchResultRow).length).toBeGreaterThan(0);
    expect(texts()).toContain(SEARCH_TEXTS.clearFilters);
    expect(texts()).not.toContain(SEARCH_TEXTS.newestFirst);

    await act(async () => byLabel("Retirar Carlos Menezes").props.onPress());
    await flush();
    expect(texts()).toContain(SEARCH_TEXTS.hintTitle);
  });
});

// Conversa → busca → voltar, e detalhe → busca → voltar (AJUSTE-006).
describe("busca aberta de dentro de uma conversa", () => {
  const GROUP = { id: IDS.group, type: "group", name: "Turno da noite" };
  let screen;

  beforeEach(() => {
    mockRoute.params = searchRouteOf(GROUP).params;
    router.back.mockClear();
    router.replace.mockClear();
  });

  afterEach(() => {
    if (screen) act(() => screen.unmount());
    screen = null;
    mockRoute.params = {};
    mockRoute.canGoBack = false;
  });

  const texts = () => screen.root.findAllByType(Text).map((node) => node.props.children);
  const byLabel = (label, action = "onPress") =>
    screen.root.find((node) => node.props.accessibilityLabel === label && typeof node.props[action] === "function");

  async function open() {
    mockSession.user = ADMIN_USER;
    await act(async () => {
      screen = create(React.createElement(MessageSearchScreen));
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 450));
    });
    await flush();
  }

  it("abre com o filtro da conversa e só mostra mensagens dela", async () => {
    const spy = jest.spyOn(searchService, "searchMessages");
    await open();

    expect(spy).toHaveBeenLastCalledWith(expect.objectContaining({ conversationId: IDS.group }), expect.anything());
    expect(texts()).toContain("Turno da noite");
    const rows = screen.root.findAllByType(SearchResultRow);
    expect(rows.length).toBeGreaterThan(0);
    expect(rows.every((row) => row.props.item.conversation.id === IDS.group)).toBe(true);
  });

  it("retirar o filtro volta à busca em todas as conversas", async () => {
    await open();
    await act(async () => byLabel("Retirar Turno da noite").props.onPress());
    await flush();

    expect(texts()).not.toContain("Turno da noite");
    expect(texts()).toContain(SEARCH_TEXTS.hintTitle);
  });

  it("voltar retorna para a tela de onde a pessoa veio", async () => {
    mockRoute.canGoBack = true;
    await open();
    await act(async () => byLabel("Voltar").props.onPress());

    expect(router.back).toHaveBeenCalledTimes(1);
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("sem histórico, voltar abre a conversa filtrada", async () => {
    await open();
    await act(async () => byLabel("Voltar").props.onPress());

    expect(router.replace).toHaveBeenCalledWith(`/chat/${IDS.group}`);
  });

  it("aberta pela busca da lista, já traz o texto e procura em todas as conversas (AJUSTE-038)", async () => {
    mockRoute.params = searchRouteWithText("  es ").params;
    const spy = jest.spyOn(searchService, "searchMessages");
    await open();

    expect(byLabel("Buscar palavra ou frase", "onChangeText").props.value).toBe("es");
    expect(spy).toHaveBeenCalledTimes(1);
    expect(spy.mock.calls[0][0]).toMatchObject({ q: "es", conversationId: undefined });
    expect(screen.root.findAllByType(SearchResultRow).length).toBeGreaterThan(0);
  });

  it("ao fechar, esquece o texto e o nome da conversa: outra pessoa pode entrar na mesma aba", async () => {
    const fromList = searchRouteWithText("es").params;
    await open();
    expect(initialSearchFiltersOf(mockRoute.params).conversation.title).toBe("Turno da noite");

    act(() => screen.unmount());
    screen = null;

    expect(initialSearchTextOf(fromList)).toBe("");
    expect(initialSearchFiltersOf(mockRoute.params).conversation.title).toBe("Conversa");
  });

  it("aberta depois pela conversa, não traz o texto que ficou da lista", () => {
    searchRouteWithText("es");

    expect(initialSearchTextOf(searchRouteOf(GROUP).params)).toBe("");
  });

  it("sem conversa na rota, abre sem filtro; sem o título, o filtro continua valendo", () => {
    expect(initialSearchFiltersOf({})).toBe(EMPTY_SEARCH_FILTERS);
    expect(initialSearchFiltersOf({ conversationId: "c1" }).conversation).toEqual({ id: "c1", title: "Conversa" });
  });
});
