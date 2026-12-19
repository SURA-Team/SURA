// SPEC-025, T061 (decisão D10; CHAT 25.08 e 25.09): na conversa 1 pra 1 que o
// colega ainda não aceitou (`viewer.awaitingCounterpartAcceptance`), o aviso
// "A leitura aparece depois que <nome> aceitar a conversa" depois da última
// mensagem; no canal, nenhum indicador de entrega e leitura. Junção com a
// SPEC-026: quem não participa mais (`viewer.leftAt`) não abre "Informações da
// mensagem".
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "00000000-0000-4000-8000-000000000001") }));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { awaitingAcceptanceNoticeOf } = require("@/features/chat/message-info-model");
const chatMock = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const {
  MOCK_CHAT_ACCOUNT_IDS,
  MOCK_CHAT_CONVERSATION_IDS: IDS,
} = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const SECTOR_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.id === MOCK_CHAT_ACCOUNT_IDS.sectorManager);
const SECTOR_MANAGER = Object.freeze({ id: SECTOR_ACCOUNT.id, roles: [...SECTOR_ACCOUNT.roles] });
const MARIANA = Object.freeze({ id: "user-23", roles: ["employee"] });
const NOTICE = "A leitura aparece depois que Mariana aceitar a conversa.";

const contextOf = (user) => ({ roles: user.roles, userId: user.id });

let renderer;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const area = () => renderer.root.findByType(MessageArea);
const indicators = () => renderer.root.findAll((node) => node.type === Icon && node.props.testID === "delivery-indicator");

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("texto do aviso (função pura)", () => {
  const direct = (viewer, counterpart = { id: "user-23", name: "Mariana Dias" }) => ({
    id: "conv-1",
    type: "direct",
    counterpart,
    viewer,
  });

  it("com o campo verdadeiro na conversa 1 pra 1, o primeiro nome do colega e o ícone de informação", () => {
    expect(awaitingAcceptanceNoticeOf(direct({ awaitingCounterpartAcceptance: true }))).toEqual({
      icon: "info",
      text: NOTICE,
    });
  });

  it("sem o campo, com ele falso, fora da conversa 1 pra 1 ou sem o nome do colega: nada", () => {
    expect(awaitingAcceptanceNoticeOf(direct({}))).toBeNull();
    expect(awaitingAcceptanceNoticeOf(direct({ awaitingCounterpartAcceptance: false }))).toBeNull();
    expect(
      awaitingAcceptanceNoticeOf({ ...direct({ awaitingCounterpartAcceptance: true }), type: "group" }),
    ).toBeNull();
    expect(awaitingAcceptanceNoticeOf(direct({ awaitingCounterpartAcceptance: true }, {}))).toBeNull();
    expect(awaitingAcceptanceNoticeOf(null)).toBeNull();
  });
});

describe("área das mensagens", () => {
  const own = {
    id: "msg-1",
    conversationId: "conv-1",
    seq: 1,
    kind: "text",
    body: "Bom dia, equipe!",
    author: { id: "user-1", name: "Admin" },
    createdAt: "2026-12-16T13:20:00Z",
    deliveryStatus: "delivered",
  };

  async function renderArea(props) {
    await act(async () => {
      renderer = create(React.createElement(MessageArea, { viewerId: "user-1", messages: [own], ...props }));
    });
  }

  it("`endNotice` vem depois da última mensagem; sem mensagens, não aparece", async () => {
    await renderArea({ endNotice: { icon: "info", text: NOTICE } });
    const all = texts();
    expect(all).toContain(NOTICE);
    expect(all.indexOf(NOTICE)).toBeGreaterThan(all.indexOf("Bom dia, equipe!"));

    act(() => renderer.unmount());
    await renderArea({ messages: [], endNotice: { icon: "info", text: NOTICE } });
    expect(texts()).not.toContain(NOTICE);
  });

  it("com `showDeliveryStatus` falso (canal, CHAT 25.08), o balão fica sem indicador e sem resumo", async () => {
    const counted = { ...own, readCount: 1, recipientsCount: 3 };
    await renderArea({ messages: [counted], onOpenMessageInfo: jest.fn() });
    expect(indicators()).toHaveLength(1);
    expect(texts()).toContain("Lida por 1 de 3 · toque para ver");

    act(() => renderer.unmount());
    await renderArea({ messages: [counted], onOpenMessageInfo: jest.fn(), showDeliveryStatus: false });
    expect(indicators()).toHaveLength(0);
    expect(texts().some((text) => typeof text === "string" && text.startsWith("Lida por"))).toBe(false);
    expect(renderer.root.findByType(MessageBubble).props.showDelivery).toBe(false);
  });
});

describe("tela da conversa com o mock", () => {
  async function settle() {
    for (let round = 0; round < 3; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function renderScreen(user, id) {
    mockSession.user = user;
    Object.keys(mockParams).forEach((key) => delete mockParams[key]);
    Object.assign(mockParams, { id });
    realtimeClient.start(contextOf(user));
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  beforeEach(() => {
    chatMock.resetChatMock();
    resetUserActivity();
    markUserInteraction();
  });

  afterEach(() => {
    act(() => realtimeClient.stop());
  });

  it("o mock manda o campo só a quem enviou, e as mensagens ficam em 'entregue' (D4 e D10)", async () => {
    const forAdmin = await chatMock.getConversation(IDS.directAwaitingAcceptance, contextOf(ADMIN));
    expect(forAdmin.viewer.awaitingCounterpartAcceptance).toBe(true);
    const forMariana = await chatMock.getConversation(IDS.directAwaitingAcceptance, contextOf(MARIANA));
    expect(forMariana.viewer).not.toHaveProperty("awaitingCounterpartAcceptance");
    expect(forMariana.viewer.requestStatus).toBe("pending");

    const { items } = await chatMock.listConversationMessages(IDS.directAwaitingAcceptance, {}, contextOf(ADMIN));
    expect(items.map((item) => item.deliveryStatus)).toEqual(["delivered", "delivered"]);

    // O aceite tira o campo e grava a leitura do que ela já tinha lido.
    await chatMock.acceptConversationRequest(IDS.directAwaitingAcceptance, contextOf(MARIANA));
    const after = await chatMock.getConversation(IDS.directAwaitingAcceptance, contextOf(ADMIN));
    expect(after.viewer).not.toHaveProperty("awaitingCounterpartAcceptance");
    const read = await chatMock.listConversationMessages(IDS.directAwaitingAcceptance, {}, contextOf(ADMIN));
    expect(read.items.map((item) => item.deliveryStatus)).toEqual(["read", "read"]);
  });

  it("CHAT 25.09: quem enviou vê o aviso depois das mensagens", async () => {
    await renderScreen(ADMIN, IDS.directAwaitingAcceptance);

    expect(texts()).toContain(NOTICE);
    expect(area().props.showDeliveryStatus).toBe(true);
  });

  it("a conversa 1 pra 1 já aceita não tem o aviso", async () => {
    await renderScreen(ADMIN, IDS.direct);

    expect(area().props.endNotice).toBeNull();
    expect(texts().some((text) => typeof text === "string" && text.startsWith("A leitura aparece"))).toBe(false);
  });

  it("CHAT 25.08: no canal, a área esconde o indicador", async () => {
    await renderScreen(ADMIN, IDS.manualChannel);

    expect(area().props.showDeliveryStatus).toBe(false);
    expect(indicators()).toHaveLength(0);
  });

  it("no grupo, quem participa abre as informações; quem não participa mais (SPEC-026), não", async () => {
    await renderScreen(ADMIN, IDS.group);
    expect(typeof area().props.onOpenMessageInfo).toBe("function");
    act(() => renderer.unmount());
    act(() => realtimeClient.stop());

    await renderScreen(SECTOR_MANAGER, IDS.formerLeftGroup);
    expect(area().props.onOpenMessageInfo).toBeUndefined();
    expect(area().props.onLongPressMessage).toBeUndefined();
    expect(texts().some((text) => typeof text === "string" && text.startsWith("Lida por"))).toBe(false);
  });
});
