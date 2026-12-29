// Busca na lista de conversas sobre o mock de cliente do Chat (AJUSTE-038; CHAT 22.01,
// 22.04 e 22.05): o campo entre a frase de apoio e as abas; as conversas com o nome
// buscado, também as que ainda não tinham sido carregadas; os colegas que não estão nelas,
// e o toque que abre a conversa ou a solicitação; o aviso de nenhum resultado; as falhas; a
// busca sem conexão, só no que já foi carregado; a linha que leva o texto à busca de
// mensagens; e a volta à lista.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockRealtimeStatus = { isOffline: false };
// O foco da tela, que ela perde quando a conversa entra por cima.
const mockFocus = { isFocused: true, listeners: new Set() };

jest.mock("expo-router", () => {
  const { useEffect, useSyncExternalStore } = require("react");
  const subscribe = (listener) => {
    mockFocus.listeners.add(listener);
    return () => mockFocus.listeners.delete(listener);
  };
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => {
      const isFocused = useSyncExternalStore(subscribe, () => mockFocus.isFocused);
      useEffect(() => (isFocused ? effect() : undefined), [effect, isFocused]);
    },
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("@/features/chat/useRealtimeStatus", () => () => ({
  isOffline: mockRealtimeStatus.isOffline,
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text, TextInput } = require("react-native");
const Button = require("@/components/ui/Button").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const ScreenHeader = require("@/components/ui/ScreenHeader").default;
const SearchField = require("@/components/ui/SearchField").default;
const { SEARCH_FIELD_APPEARANCES } = require("@/components/ui/SearchField");
const StateCard = require("@/components/ui/StateCard").default;
const { STATE_CARD_TONES } = require("@/components/ui/StateCard");
const { OfflineBanner, OptionRow } = require("@/features/chat/components/ChatParts");
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const { PillTabs, RequestSummaryCard } = require("@/features/chat/components/RequestParts");
const {
  colleaguesWithoutConversation,
  conversationsNamed,
} = require("@/features/chat/conversation-search-model");
const { RESTRICTED_CONTACT_TAG } = require("@/features/chat/request-model");
const {
  EMPTY_SEARCH_FILTERS,
  initialSearchFiltersOf,
  initialSearchTextOf,
} = require("@/features/chat/search-model");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Colegas das fixtures de Usuários. O `admin` tem conversa com Carlos e com Mariana, e uma
// solicitação de Marina; Carlos não tem conversa com Rafael, com João, inativo, nem com
// Camila, de perfil restrito.
const MARINA_ID = "user-1";
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const FERNANDA_ID = "user-3";
const RAFAEL_ID = "user-6";
const JOAO_ID = "user-4";
const CAMILA_ID = "user-11";
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

const networkError = () => new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" });
const serverError = () =>
  new ApiRequestError("Indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" });

let renderer;

async function wait(ms = 0) {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, ms));
  });
}

async function render(user = ADMIN) {
  mockSession.user = user;
  await act(async () => {
    renderer = create(React.createElement(ConversationListScreen));
  });
  await wait();
}

const field = () => renderer.root.findByType(SearchField);

// Digita e espera a busca sair do intervalo de digitação.
async function type(value) {
  await act(async () => {
    field().props.onChangeText(value);
  });
  await wait(350);
}

async function setFocused(isFocused) {
  await act(async () => {
    mockFocus.isFocused = isFocused;
    for (const listener of [...mockFocus.listeners]) listener();
  });
  await wait();
}

async function setOffline(isOffline) {
  mockRealtimeStatus.isOffline = isOffline;
  await act(async () => {
    renderer.update(React.createElement(ConversationListScreen));
  });
  await wait();
}

const rows = () => renderer.root.findAllByType(ConversationRow);
const rowIds = () => rows().map((row) => row.props.conversation.id);
const colleagues = () => renderer.root.findAllByType(ColleagueRow);
const colleagueIds = () => colleagues().map((row) => row.props.profile.id);
const colleague = (id) => colleagues().find((row) => row.props.profile.id === id);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const alerts = () => renderer.root.findAllByType(InlineAlert);
const buttonWithLabel = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);

async function press(onPress) {
  await act(async () => {
    onPress();
  });
  await wait();
}

const tapColleague = (id) => {
  const row = colleague(id);
  return press(() => row.props.onPress(row.props.profile));
};
const tapConversation = (id) => {
  const row = rows().find((item) => item.props.conversation.id === id);
  return press(() => row.props.onPress(row.props.conversation));
};

/** Promessa que o teste resolve ou recusa quando quiser. */
function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((done, fail) => {
    resolve = done;
    reject = fail;
  });
  return { promise, reject, resolve };
}

/** `firstPage` na lista e o resto só com `limit: 100`, como a busca pede. */
async function withPagesToLoad(firstPageIds, fetchAll) {
  const { items } = await chatService.listConversations({ limit: 100 }, contextOf(ADMIN));
  const firstPage = items.filter(({ id }) => firstPageIds.includes(id));

  return {
    everything: items,
    list: jest
      .spyOn(chatService, "listConversations")
      .mockImplementation(async ({ limit, ...query }) =>
        limit ? fetchAll(items, { limit, ...query }) : { items: firstPage, nextCursor: "pagina-2" },
      ),
  };
}

beforeEach(() => {
  resetChatMock();
  resetUserActivity();
  markUserInteraction();
  mockRealtimeStatus.isOffline = false;
  mockFocus.isFocused = true;
});

afterEach(() => {
  jest.restoreAllMocks();
  router.push.mockClear();
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
  realtimeMock.resetMockRealtime();
});

describe("campo de busca (CHAT 22.01)", () => {
  it("fica entre a frase de apoio e as abas, com o texto do frame", async () => {
    await render();

    const order = renderer.root
      .findAll((node) => [ScreenHeader, SearchField, PillTabs].includes(node.type))
      .map((node) => node.type);
    expect(order).toEqual([ScreenHeader, SearchField, PillTabs]);
    expect(field().props).toMatchObject({
      accessibilityLabel: "Buscar conversa ou colega",
      appearance: SEARCH_FIELD_APPEARANCES.FRAME,
      placeholder: "Buscar conversa ou colega",
      value: "",
    });
  });

  it("com 1 letra, a lista continua, sem perguntar ao servidor", async () => {
    await render();
    const listed = rowIds();
    const directory = jest.spyOn(chatService, "searchChatDirectory");
    const list = jest.spyOn(chatService, "listConversations");

    await type(" t ");

    expect(rowIds()).toEqual(listed);
    expect(directory).not.toHaveBeenCalled();
    expect(list).not.toHaveBeenCalled();
  });
});

describe("saída da lista", () => {
  it("o campo perde o foco, para o teclado não cobrir a outra tela, e guarda o texto", async () => {
    await render();
    await type("Turno");
    // No Jest, `blur` é a mesma função em todos os componentes: esta é só a deste campo.
    const input = renderer.root.findByType(TextInput).instance;
    input.blur = jest.fn();

    await setFocused(false);
    expect(input.blur).toHaveBeenCalledTimes(1);

    await setFocused(true);
    expect(input.blur).toHaveBeenCalledTimes(1);
    expect(field().props.value).toBe("Turno");
    expect(rowIds()).toEqual([IDS.group]);
  });
});

describe("conversas com o nome buscado", () => {
  it("com 2 letras ou mais, mostra só elas, e o toque abre a conversa como na lista", async () => {
    await render();
    await tapConversation(IDS.group);
    const [routeFromList] = router.push.mock.calls[0];

    await type("Tu");

    expect(rowIds()).toEqual([IDS.group]);
    expect(texts()).toContain("CONVERSAS · 1");

    await tapConversation(IDS.group);
    expect(router.push).toHaveBeenLastCalledWith(routeFromList);
  });

  it("não diferencia acento, maiúscula nem pontuação, e o \"(inativo)\" não faz parte do nome", () => {
    const conversations = [
      { id: "grupo", type: "group", name: "Recepção — Turno da noite" },
      { id: "colega", type: "direct", counterpart: { id: "a", name: "José Álvares", status: "active" } },
      { id: "inativo", type: "direct", counterpart: { id: "b", name: "João Pereira", status: "inactive" } },
      { id: "eszett", type: "direct", counterpart: { id: "c", name: "Otto Weiß", status: "active" } },
      { id: "sem-nome", type: "direct", counterpart: null },
    ];
    const found = (term) => conversationsNamed(conversations, term).map(({ id }) => id);

    expect(found("recepcao turno")).toEqual(["grupo"]);
    expect(found("RECEPÇÃO")).toEqual(["grupo"]);
    expect(found("alvares")).toEqual(["colega"]);
    expect(found("Álvares")).toEqual(["colega"]);
    expect(found("Jo")).toEqual(["colega", "inativo"]);
    expect(found("weiss")).toEqual(["eszett"]);
    expect(found("WEIß")).toEqual(["eszett"]);
    expect(found("inativo")).toEqual([]);
    expect(found("--")).toEqual([]);
  });

  it("acha também a conversa que ainda não tinha sido carregada", async () => {
    const { list } = await withPagesToLoad([IDS.general], (items, { cursor }) =>
      cursor
        ? { items: items.slice(2), nextCursor: null }
        : { items: items.slice(0, 2), nextCursor: "todas-2" },
    );
    await render();
    expect(rowIds()).toEqual([IDS.general]);

    await type("turno");

    expect(rowIds()).toEqual([IDS.group]);
    expect(texts()).toContain("CONVERSAS · 1");
    expect(list.mock.calls.map(([query]) => query)).toEqual([
      {},
      { limit: 100 },
      { cursor: "todas-2", limit: 100 },
    ]);
  });

  it("enquanto faltam conversas, mostra as já achadas, sem o total, e \"Buscando…\"", async () => {
    const everyConversation = deferred();
    const { everything } = await withPagesToLoad([IDS.direct], () => everyConversation.promise);
    await render();

    await type("Ca");

    expect(rowIds()).toEqual([IDS.direct]);
    expect(texts()).toContain("CONVERSAS");
    expect(texts()).toContain("Buscando…");
    // Os colegas esperam: algum deles pode estar numa conversa que ainda não chegou.
    expect(colleagues()).toHaveLength(0);

    await act(async () => everyConversation.resolve({ items: everything, nextCursor: null }));
    await wait();

    expect(texts()).toContain("CONVERSAS · 1");
    expect(texts()).not.toContain("Buscando…");
    expect(colleagues().length).toBeGreaterThan(0);
  });

  it("na volta, o que foi achado continua na tela enquanto a lista recomeça", async () => {
    const { items } = await chatService.listConversations({ limit: 100 }, contextOf(ADMIN));
    const again = deferred();
    // A pessoa já tinha carregado todas as páginas da lista.
    const list = jest
      .spyOn(chatService, "listConversations")
      .mockResolvedValueOnce({ items, nextCursor: null });
    await render();
    await type("Ca");
    const foundColleagues = colleagueIds();
    expect(rowIds()).toEqual([IDS.direct]);
    expect(foundColleagues.length).toBeGreaterThan(0);

    // No foco, a lista volta à primeira página, em que a conversa achada não está.
    list.mockImplementation(async ({ limit }) =>
      limit
        ? again.promise
        : { items: items.filter(({ id }) => id === IDS.general), nextCursor: "pagina-2" },
    );
    await setFocused(false);
    await setFocused(true);

    expect(list.mock.calls.at(-1)[0]).toEqual({ limit: 100 });
    const expectSameResult = () => {
      expect(rowIds()).toEqual([IDS.direct]);
      expect(colleagueIds()).toEqual(foundColleagues);
      expect(texts()).not.toContain("Buscando…");
      expect(alerts()).toHaveLength(0);
    };
    expectSameResult();

    // Se a nova carga falhar, também.
    await act(async () => again.reject(serverError()));
    expectSameResult();
  });

  it("quem está online aparece assim na lista, no resultado e de novo na lista", async () => {
    const presence = () =>
      rows().find((row) => row.props.conversation.id === IDS.direct).props.presence;
    realtimeClient.start(contextOf(ADMIN));
    await render();
    act(() => realtimeMock.setMockPresence(CARLOS.id, "online"));
    await wait();
    expect(presence()).toBe("online");

    await type("Carlos");
    expect(presence()).toBe("online");

    await press(field().props.onClear);
    expect(presence()).toBe("online");
  });
});

describe("colegas (CHAT 22.04)", () => {
  it("vêm abaixo das conversas, sem quem já está nelas", async () => {
    await render();

    await type("Mari");

    // Mariana Dias está em "Conversas"; Marina Souza, não.
    expect(rowIds()).toEqual([IDS.directAwaitingAcceptance]);
    expect(colleagueIds()).toEqual([MARINA_ID]);
    expect(texts()).toContain("COLEGAS · 1");

    const order = renderer.root
      .findAll((node) => [ConversationRow, ColleagueRow].includes(node.type))
      .map((node) => node.type);
    expect(order.lastIndexOf(ConversationRow)).toBeLessThan(order.indexOf(ColleagueRow));
  });

  it("quem mandou uma solicitação aparece aqui, e o toque abre a solicitação", async () => {
    await render();
    await type("Marina");
    expect(rows()).toHaveLength(0);
    expect(colleagueIds()).toEqual([MARINA_ID]);

    await tapColleague(MARINA_ID);

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.requestHeadquarters}`);
  });

  it("quem está online aparece assim, mesmo sem estar na lista", async () => {
    realtimeClient.start(contextOf(ADMIN));
    await render();
    act(() => realtimeMock.setMockPresence(MARINA_ID, "online"));
    await wait();

    await type("Marina");

    expect(colleague(MARINA_ID).props.presence).toBe("online");
  });

  it("a conversa de grupo não tira o colega do resultado", () => {
    const conversations = [
      { id: "1", type: "group", name: "Turno" },
      { id: "2", type: "direct", counterpart: { id: "a" } },
      { id: "3", type: "direct", counterpart: null },
    ];

    expect(colleaguesWithoutConversation([{ id: "a" }, { id: "b" }], conversations)).toEqual([{ id: "b" }]);
  });

  it("tocar no colega cria e abre a conversa, que está em \"Conversas\" na volta", async () => {
    const open = jest.spyOn(chatService, "openDirectConversation");
    await render(CARLOS);
    await type("Rafael");
    expect(colleagueIds()).toContain(RAFAEL_ID);

    await tapColleague(RAFAEL_ID);

    expect(open).toHaveBeenCalledWith({ userId: RAFAEL_ID }, contextOf(CARLOS));
    const created = await open.mock.results[0].value;
    expect(router.push).toHaveBeenCalledWith(`/chat/${encodeURIComponent(created.id)}`);

    // A conversa entra por cima da lista, e a pessoa volta: o texto continua lá.
    await setFocused(false);
    await setFocused(true);

    expect(field().props.value).toBe("Rafael");
    expect(rowIds()).toContain(created.id);
    expect(colleagueIds()).not.toContain(RAFAEL_ID);
  });

  it("quem saiu da tela não é levado para a conversa, e o colega não fica marcado", async () => {
    const opening = deferred();
    jest.spyOn(chatService, "openDirectConversation").mockReturnValue(opening.promise);
    await render(CARLOS);
    await type("Rafael");

    await tapColleague(RAFAEL_ID);
    expect(colleague(RAFAEL_ID).props).toMatchObject({ busy: true, disabled: true });

    await setFocused(false);
    await act(async () => opening.resolve({ id: "conversa-nova" }));
    await setFocused(true);

    expect(router.push).not.toHaveBeenCalled();
    expect(colleague(RAFAEL_ID).props).toMatchObject({ busy: false, disabled: false });
  });

  it.each([
    ["a conversa não abre", (opening) => opening.resolve({ id: "conversa-antiga" })],
    ["a recusa não aparece", (opening) => opening.reject(serverError())],
  ])("quem sai desiste de abrir, mesmo que volte antes da resposta: %s", async (_name, answer) => {
    const [abandoned, current] = [deferred(), deferred()];
    jest
      .spyOn(chatService, "openDirectConversation")
      .mockReturnValueOnce(abandoned.promise)
      .mockReturnValueOnce(current.promise);
    await render(ADMIN);
    await type("Ma");
    await tapColleague(MARINA_ID);
    await setFocused(false);
    await setFocused(true);
    await tapColleague(FERNANDA_ID);

    await act(async () => answer(abandoned));

    expect(router.push).not.toHaveBeenCalled();
    expect(alerts()).toHaveLength(0);
    // O segundo toque continua valendo.
    expect(colleague(FERNANDA_ID).props.busy).toBe(true);
    await act(async () => current.resolve({ id: "conversa-nova" }));
    expect(router.push.mock.calls).toEqual([["/chat/conversa-nova"]]);
  });

  it("a pessoa de perfil restrito leva à orientação, sem criar conversa (CHAT 23.15)", async () => {
    const open = jest.spyOn(chatService, "openDirectConversation");
    await render(CARLOS);
    await type("Camila");
    expect(colleague(CAMILA_ID).props.tag).toBe(RESTRICTED_CONTACT_TAG);

    await tapColleague(CAMILA_ID);

    // O servidor recusaria e registraria um acesso negado (RN-AUTH-28).
    expect(open).not.toHaveBeenCalled();
    expect(router.push.mock.calls).toEqual([[expect.stringMatching(/^\/chat\/restricted\?profile=/)]]);
    // Só a nota sobre a presença, que não tem título: nenhum aviso de falha.
    expect(alerts().map((alert) => alert.props.title)).toEqual([undefined]);
    expect(colleague(CAMILA_ID).props.busy).toBe(false);
  });

  /** Camila, de perfil restrito, abre a conversa com Carlos; `text`, se já escreveu. */
  async function openedByCamila(text) {
    const camila = contextOf({ id: CAMILA_ID, roles: [] });
    const { id } = await chatService.openDirectConversation({ userId: CARLOS.id }, camila);
    if (text) simulateIncomingMessage(id, CAMILA_ID, text);
    return id;
  }

  it.each([
    ["nova", async () => {}],
    ["arquivada", (id) => chatService.archiveConversationRequest(id, contextOf(CARLOS))],
  ])("a solicitação %s de quem tem perfil restrito abre", async (_name, prepare) => {
    const id = await openedByCamila("Oi, Carlos. Pode me mandar o comprovante?");
    await prepare(id);
    await render(CARLOS);
    await type("Camila");
    expect(colleague(CAMILA_ID).props.tag).toBe(RESTRICTED_CONTACT_TAG);

    await tapColleague(CAMILA_ID);

    expect(router.push.mock.calls).toEqual([[`/chat/${id}`]]);
  });

  it("se quem tem perfil restrito abriu a conversa e não escreveu, o toque leva à orientação", async () => {
    await openedByCamila();
    await render(CARLOS);
    await type("Camila");

    await tapColleague(CAMILA_ID);

    expect(router.push.mock.calls).toEqual([[expect.stringMatching(/^\/chat\/restricted\?profile=/)]]);
  });

  it("a falha ao procurar a conversa com quem tem perfil restrito vira aviso, sem a orientação", async () => {
    jest.spyOn(chatService, "listConversationRequests").mockRejectedValue(serverError());
    await render(CARLOS);
    await type("Camila");

    await tapColleague(CAMILA_ID);

    expect(alerts().map((alert) => alert.props.title)).toContain("Não foi possível abrir a conversa");
    expect(router.push).not.toHaveBeenCalled();
    expect(colleague(CAMILA_ID).props).toMatchObject({ busy: false, disabled: false });
  });

  it("o motivo de a conversa não abrir some na próxima busca", async () => {
    // Inativado depois da busca: o servidor recusa com 409.
    jest.spyOn(chatService, "searchChatDirectory").mockResolvedValue({
      items: [{ id: JOAO_ID, name: "João Pereira", status: "active" }],
      pagination: { page: 1, pageSize: 20, totalItems: 1, totalPages: 1 },
    });
    await render(CARLOS);
    await type("João");
    await tapColleague(JOAO_ID);

    expect(alerts()[0].props.title).toBe("Não é possível iniciar esta conversa");
    expect(router.push).not.toHaveBeenCalled();
    // A busca é refeita, sem bloquear os colegas.
    expect(chatService.searchChatDirectory).toHaveBeenCalledTimes(2);
    expect(colleague(JOAO_ID).props.disabled).toBe(false);

    await type("João P");
    expect(alerts()).toHaveLength(0);
  });

  it("sem conexão ao abrir, os colegas ficam bloqueados até \"Tentar novamente\"", async () => {
    const open = jest
      .spyOn(chatService, "openDirectConversation")
      .mockRejectedValueOnce(networkError());
    await render(CARLOS);
    await type("Rafael");
    await tapColleague(RAFAEL_ID);

    expect(alerts()[0].props.title).toBe("Sem conexão");
    expect(colleagues().every((row) => row.props.disabled)).toBe(true);
    await tapColleague(RAFAEL_ID);
    expect(open).toHaveBeenCalledTimes(1);

    await press(buttonWithLabel("Tentar novamente").props.onPress);

    expect(alerts()).toHaveLength(0);
    expect(colleagues().every((row) => !row.props.disabled)).toBe(true);
  });

  it("com mais páginas, fica sem o total e oferece \"Carregar mais colegas\"", async () => {
    const page = (number, items) => ({
      items,
      pagination: { page: number, pageSize: 1, totalItems: 2, totalPages: 2 },
    });
    // A primeira página só tem quem já conversa com a pessoa.
    const directory = jest
      .spyOn(chatService, "searchChatDirectory")
      .mockResolvedValueOnce(page(1, [{ id: CARLOS.id, name: "Carlos Menezes", status: "active" }]))
      .mockResolvedValueOnce(page(2, [{ id: "novo", name: "Carlos Novo", status: "active" }]));
    await render();
    await type("Carlos");

    expect(rowIds()).toEqual([IDS.direct]);
    expect(colleagues()).toHaveLength(0);
    expect(texts()).toContain("COLEGAS");

    await press(buttonWithLabel("Carregar mais colegas").props.onPress);

    expect(directory).toHaveBeenLastCalledWith({ search: "Carlos", page: 2 }, contextOf(ADMIN));
    expect(colleagueIds()).toEqual(["novo"]);
    expect(texts()).toContain("COLEGAS · 1");
    expect(buttonWithLabel("Carregar mais colegas")).toBeUndefined();
  });
});

describe("sem resultado (CHAT 22.05)", () => {
  it("mostra o aviso, e \"Limpar busca\" volta à lista", async () => {
    await render();
    const listed = rowIds();
    await type("Zzzz inexistente");

    expect(rows()).toHaveLength(0);
    expect(colleagues()).toHaveLength(0);
    expect(renderer.root.findByType(StateCard).props).toMatchObject({
      description: "Confira o nome digitado ou busque por parte dele.",
      icon: "search",
      title: "Nenhuma conversa ou colega encontrado",
      tone: STATE_CARD_TONES.NEUTRAL,
      variant: "frame",
    });

    await press(buttonWithLabel("Limpar busca").props.onPress);

    expect(field().props.value).toBe("");
    expect(rowIds()).toEqual(listed);
  });
});

describe("busca nas mensagens (SPEC-033)", () => {
  const option = () => renderer.root.findAllByType(OptionRow)[0];
  // Só o título: se o teste falhar com o elemento inteiro, o Jest trava ao imprimi-lo.
  const title = () => option()?.props.title;
  // O que está na tela, de cima para baixo.
  const order = (...types) =>
    renderer.root.findAll((node) => types.includes(node.type)).map((node) => types.indexOf(node.type));

  it("a linha vem depois dos colegas e leva o texto à busca em todas as conversas", async () => {
    await render();
    await type("  Mari ");

    expect(title()).toBe("Buscar “Mari” nas mensagens");
    const shown = order(ConversationRow, ColleagueRow, OptionRow);
    expect(new Set(shown)).toEqual(new Set([0, 1, 2]));
    expect(shown).toEqual([...shown].sort());

    await press(option().props.onPress);

    const [[route]] = router.push.mock.calls;
    expect(route.pathname).toBe("/chat/search");
    expect(initialSearchTextOf(route.params)).toBe("Mari");
    expect(initialSearchFiltersOf(route.params)).toBe(EMPTY_SEARCH_FILTERS);
    // Pode ser o nome de um colega: não vai no endereço.
    expect(JSON.stringify(route.params)).not.toContain("Mari");
  });

  it("sem conversa nem colega, vem antes do aviso, para o teclado não a cobrir", async () => {
    await render();
    await type("Zzzz inexistente");

    expect(order(OptionRow, StateCard)).toEqual([0, 1]);
  });

  it("espera o resultado chegar e não aparece sem conexão", async () => {
    const answer = deferred();
    jest.spyOn(chatService, "searchChatDirectory").mockReturnValue(answer.promise);
    await render();
    await type("Mari");
    expect(texts()).toContain("Buscando…");
    expect(title()).toBeUndefined();

    answer.resolve({ items: [], pagination: { page: 1, pageSize: 20, totalItems: 0, totalPages: 0 } });
    await wait();
    expect(title()).toBeDefined();

    await setOffline(true);
    expect(title()).toBeUndefined();
  });

  it("some se a internet cair no meio da busca, e continua se a falha for do servidor", async () => {
    const directory = jest.spyOn(chatService, "searchChatDirectory").mockRejectedValue(networkError());
    await render();
    await type("Mari");
    expect(alerts()[0].props.title).toBe("Sem conexão");
    expect(title()).toBeUndefined();

    directory.mockRejectedValue(serverError());
    await press(alerts()[0].props.action.onPress);
    expect(alerts()[0].props.title).toBe("Não foi possível completar a busca");
    expect(title()).toBeDefined();
  });

  it("some também se a internet cair ao carregar mais colegas", async () => {
    jest
      .spyOn(chatService, "searchChatDirectory")
      .mockResolvedValueOnce({
        items: [{ id: RAFAEL_ID, name: "Rafael Costa", status: "active" }],
        pagination: { page: 1, pageSize: 1, totalItems: 2, totalPages: 2 },
      })
      .mockRejectedValueOnce(networkError());
    await render(CARLOS);
    await type("Rafael");
    expect(title()).toBeDefined();

    await press(buttonWithLabel("Carregar mais colegas").props.onPress);

    expect(alerts()[0].props.title).toBe("Sem conexão");
    expect(title()).toBeUndefined();
  });

  it("some também se a internet cair ao abrir um colega, até \"Tentar novamente\"", async () => {
    jest.spyOn(chatService, "openDirectConversation").mockRejectedValueOnce(networkError());
    await render(CARLOS);
    await type("Rafael");
    await tapColleague(RAFAEL_ID);
    expect(alerts()[0].props.title).toBe("Sem conexão");
    expect(title()).toBeUndefined();

    await press(buttonWithLabel("Tentar novamente").props.onPress);

    expect(title()).toBeDefined();
  });

  it("não aparece com menos de 2 letras ou números, que o servidor recusa", async () => {
    await render();
    await type("J.");
    expect(texts()).not.toContain("Buscando…");
    expect(title()).toBeUndefined();

    await type("J. R");
    expect(title()).toBeDefined();
  });
});

describe("falhas", () => {
  it("sem os colegas, mantém as conversas achadas, e \"Tentar novamente\" pede só os colegas", async () => {
    await render();
    const list = jest.spyOn(chatService, "listConversations");
    const directory = jest
      .spyOn(chatService, "searchChatDirectory")
      .mockRejectedValueOnce(serverError());
    await type("Carlos");

    expect(rowIds()).toEqual([IDS.direct]);
    expect(alerts()[0].props.title).toBe("Não foi possível completar a busca");
    expect(renderer.root.findAllByType(StateCard)).toHaveLength(0);

    await press(alerts()[0].props.action.onPress);

    expect(alerts()).toHaveLength(0);
    expect(directory).toHaveBeenCalledTimes(2);
    expect(list).not.toHaveBeenCalled();
  });

  it("sem todas as conversas, avisa e fica sem o total e os colegas até \"Tentar novamente\"", async () => {
    const fetchAll = jest
      .fn((items) => ({ items, nextCursor: null }))
      .mockImplementationOnce(() => Promise.reject(networkError()));
    await withPagesToLoad([IDS.direct], fetchAll);
    await render();
    await type("Ca");

    expect(rowIds()).toEqual([IDS.direct]);
    expect(texts()).toContain("CONVERSAS");
    expect(alerts()[0].props.title).toBe("Sem conexão");
    // Algum deles pode estar numa conversa que não chegou.
    expect(colleagues()).toHaveLength(0);

    await press(alerts()[0].props.action.onPress);

    expect(alerts()).toHaveLength(0);
    expect(texts()).toContain("CONVERSAS · 1");
    expect(colleagues().length).toBeGreaterThan(0);
  });

  it("a falha que ficou da última carga da lista não impede a busca", async () => {
    const banners = () => renderer.root.findAllByType(OfflineBanner);
    await render();
    jest.spyOn(chatService, "listConversations").mockRejectedValueOnce(networkError());
    await setFocused(false);
    await setFocused(true);
    expect(banners()).toHaveLength(1);
    expect(buttonWithLabel("Nova conversa").props.disabled).toBe(true);

    await type("Marina");

    expect(colleagueIds()).toEqual([MARINA_ID]);
    expect(banners()).toHaveLength(0);
    expect(buttonWithLabel("Nova conversa").props.disabled).toBe(false);
  });
});

describe("sem conexão (CHAT 22.21)", () => {
  it("olha só as conversas já carregadas, sem pedir nada ao servidor, e a faixa diz isso", async () => {
    const { list } = await withPagesToLoad([IDS.direct], (items) => ({ items, nextCursor: null }));
    const directory = jest.spyOn(chatService, "searchChatDirectory");
    await render();
    await setOffline(true);
    list.mockClear();

    await type("Carlos");

    expect(renderer.root.findByType(OfflineBanner).props.message).toBe(
      "Sem internet. A busca mostra só as conversas já carregadas.",
    );
    expect(rowIds()).toEqual([IDS.direct]);
    expect(texts()).not.toContain("Buscando…");

    await type("Turno");
    expect(renderer.root.findByType(StateCard).props.title).toBe("Nenhuma conversa encontrada");
    expect(list).not.toHaveBeenCalled();
    expect(directory).not.toHaveBeenCalled();

    // A conexão voltou: a mesma busca se completa.
    await setOffline(false);
    expect(rowIds()).toEqual([IDS.group]);
    expect(directory).toHaveBeenCalledWith({ search: "Turno", page: 1 }, contextOf(ADMIN));
  });
});

describe("volta à lista", () => {
  it("apagar o texto mostra a lista na hora, com o cartão de solicitações", async () => {
    const summary = () => renderer.root.findAllByType(RequestSummaryCard);
    await render();
    const listed = rowIds();
    expect(summary()).toHaveLength(1);

    await type("Turno");
    expect(summary()).toHaveLength(0);

    act(() => field().props.onChangeText(""));

    expect(rowIds()).toEqual(listed);
    expect(summary()).toHaveLength(1);
    expect(colleagues()).toHaveLength(0);
  });
});
