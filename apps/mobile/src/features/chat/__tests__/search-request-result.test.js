// Resultado de solicitação na busca (SPEC-033, T028; cenário 2.5, CHAT 33.03):
// a mensagem de uma conversa ainda em Solicitações (pendente ou arquivada)
// aparece com a marca "Solicitação", e tocar nela abre a solicitação no ponto
// da mensagem, sem aceitá-la (decisão da PO de 2026-11-26). A solicitação
// excluída por quem recebeu some da busca (cenário 2.6, DEC-015 q3).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };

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
  isOffline: false,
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
const searchService = require("@/services/chat/search-service");
const chat = require("@/services/chat/chat-service");
const { REQUEST_FOLDER, REQUEST_STATUS, SEARCH_REQUEST_STATUS } = require("@/services/chat/chat-types");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { SEARCH_TEXTS, isRequestResult, resultRouteOf } = require("@/features/chat/search-model");
const SearchResultRow = require("@/features/chat/components/SearchResultRow").default;
const MessageSearchScreen = require("../../../app/chat/search").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

async function flush() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

const findIn = (page, conversationId) => page.items.find((item) => item.conversation.id === conversationId);

beforeEach(() => {
  resetChatMock();
  resetSavedMessagesMock();
  router.push.mockClear();
});

afterEach(() => {
  jest.restoreAllMocks();
});

describe("solicitações nos resultados (cenários 2.5 e 2.6)", () => {
  it("traz a pendente e a arquivada com requestStatus, e a conversa aceita sem ele", async () => {
    const escala = await searchService.searchMessages({ q: "escala" }, ADMIN);
    const governanca = await searchService.searchMessages({ q: "governanca" }, ADMIN);

    expect(findIn(escala, IDS.requestHotel)).toMatchObject({ requestStatus: SEARCH_REQUEST_STATUS.PENDING });
    expect(findIn(escala, IDS.direct)).toBeDefined();
    expect(findIn(escala, IDS.direct).requestStatus).toBeUndefined();
    expect(findIn(governanca, IDS.requestArchived)).toMatchObject({ requestStatus: SEARCH_REQUEST_STATUS.ARCHIVED });
  });

  it("deixa de trazer a solicitação excluída por quem recebeu (DEC-015 q3)", async () => {
    await chat.deleteConversationRequest(IDS.requestHotel, ADMIN);

    const page = await searchService.searchMessages({ q: "escala" }, ADMIN);
    expect(findIn(page, IDS.requestHotel)).toBeUndefined();
  });

  it("marca a linha com 'Solicitação' só no resultado de solicitação (CHAT 33.03)", async () => {
    const page = await searchService.searchMessages({ q: "escala" }, ADMIN);
    const request = findIn(page, IDS.requestHotel);
    const accepted = findIn(page, IDS.direct);
    const textsOf = (item) => {
      let row;
      act(() => {
        row = create(React.createElement(SearchResultRow, { item, viewerId: ADMIN.userId }));
      });
      const result = row.root.findAllByType(Text).map((node) => node.props.children);
      act(() => row.unmount());
      return result;
    };

    expect(isRequestResult(request)).toBe(true);
    expect(textsOf(request)).toContain(SEARCH_TEXTS.requestBadge);
    expect(isRequestResult(accepted)).toBe(false);
    expect(textsOf(accepted)).not.toContain(SEARCH_TEXTS.requestBadge);
  });
});

describe("abrir o resultado de solicitação na tela (CHAT 33.03 e 33.07)", () => {
  let screen;

  afterEach(() => {
    if (screen) act(() => screen.unmount());
    screen = null;
  });

  it("abre a solicitação no ponto da mensagem sem aceitá-la", async () => {
    const acceptSpy = jest.spyOn(chat, "acceptConversationRequest");
    mockSession.user = ADMIN_USER;
    await act(async () => {
      screen = create(React.createElement(MessageSearchScreen));
    });
    await flush();

    const input = screen.root.find(
      (node) => node.props.accessibilityLabel === SEARCH_TEXTS.placeholder && typeof node.props.onChangeText === "function",
    );
    await act(async () => input.props.onChangeText("escala"));
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 450));
    });
    await flush();

    const row = screen.root
      .findAllByType(SearchResultRow)
      .find((node) => node.props.item.conversation.id === IDS.requestHotel);
    expect(row).toBeDefined();
    const pressable = row.find(
      (node) =>
        typeof node.props.onPress === "function" &&
        typeof node.props.accessibilityLabel === "string" &&
        node.props.accessibilityLabel.includes(SEARCH_TEXTS.requestBadge),
    );
    await act(async () => pressable.props.onPress());

    expect(router.push).toHaveBeenCalledWith(resultRouteOf(row.props.item));
    expect(router.push.mock.calls[0][0]).toBe(
      `/chat/${IDS.requestHotel}?open=message&seq=${row.props.item.message.seq}`,
    );
    expect(acceptSpy).not.toHaveBeenCalled();

    const conversation = await chat.getConversation(IDS.requestHotel, ADMIN);
    expect(conversation.viewer.requestStatus).toBe(REQUEST_STATUS.PENDING);
    const inbox = await chat.listConversationRequests({ folder: REQUEST_FOLDER.INBOX }, ADMIN);
    expect(inbox.items.map((item) => item.conversationId)).toContain(IDS.requestHotel);
  });
});
