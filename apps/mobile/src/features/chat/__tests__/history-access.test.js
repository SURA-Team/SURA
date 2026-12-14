// Quem vê qual parte do histórico no aplicativo (SPEC-026, T039, só a
// lógica), sobre o mock de cliente do Chat e a pessoa fixa de teste
// (`gestor-setor@sura.test`, `MOCK_CHAT_HISTORY_FIXTURE`):
//
// - `history-access.js`: quem não participa mais (`viewer.leftAt`), o motivo
//   da saída (CHAT 26.08 saiu, 26.09 removido, 26.10 transferido), o destino
//   da transferência com e sem `toProperty` e o aviso `propertyInactivated`
//   (CHAT 22.19) (cenários 2.2, 2.3 e 2.6); o motivo `inactivated` e quando
//   aparece o aviso do CHAT 26.07 (decisões da Tech Lead de 2026-12-14);
// - quem não participa mais não chama `markConversationRead` nem envia
//   (cenário 2.2): no store de `useConversationMessages` e na tela da conversa;
// - a conversa 1 pra 1 com o colega inativado continua legível, com o nome
//   marcado "(inativo)" (cenário 2.4, CHAT 27.06).
//
// Os textos, a faixa no lugar do campo de escrever e os avisos dos CHAT 26.07
// a 26.10 e 22.19 esperam a conferência com o Figma (T048) e ficam fora.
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
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "uuid-1") }));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const Composer = require("@/features/chat/components/Composer").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { describeConversation, INACTIVE_SUFFIX } = require("@/features/chat/conversation-presentation");
const {
  departureOf,
  isFormerParticipant,
  propertyInactivationOf,
  showsJoinedAfterStartNotice,
  transferDestinationOf,
} = require("@/features/chat/history-access");
const {
  createConversationMessagesStore,
  LOAD_STATUS,
} = require("@/features/chat/useConversationMessages");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const {
  MOCK_CHAT_CONVERSATION_IDS: IDS,
  MOCK_CHAT_HISTORY_FIXTURE: FIXTURE,
  propertyChannelIdOf,
} = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const { HISTORY_ACTION, VIEWER_LEFT_REASON } = require("@/services/chat/chat-types");

function userOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return Object.freeze({ id: account.id, roles: [...account.roles] });
}

const ADMIN = userOf("admin@sura.test");
const PERSON = userOf("gestor-setor@sura.test");
const contextOf = (user) => ({ roles: user.roles, userId: user.id });
const OLD_CHANNEL = propertyChannelIdOf(FIXTURE.oldPropertyId);
const INACTIVE_CHANNEL = propertyChannelIdOf(FIXTURE.inactivePropertyId);

const conversationOf = (id, user = PERSON) => chatService.getConversation(id, contextOf(user));
const historyOf = async (id, user = PERSON) =>
  (await chatService.listConversationHistory(id, {}, contextOf(user))).items;

let renderer;

beforeEach(() => {
  resetChatMock();
  resetUserActivity();
  markUserInteraction();
});

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
});

describe("quem não participa mais (history-access.js)", () => {
  it("quem participa não é ex-participante e não tem saída", async () => {
    const conversation = await conversationOf(IDS.general, ADMIN);

    expect(isFormerParticipant(conversation)).toBe(false);
    expect(departureOf(conversation)).toBeNull();
    expect(isFormerParticipant(undefined)).toBe(false);
  });

  it("(cenário 2.2, CHAT 26.08) saiu do grupo: motivo `left` e a data da saída", async () => {
    const conversation = await conversationOf(IDS.formerLeftGroup);

    expect(isFormerParticipant(conversation)).toBe(true);
    expect(departureOf(conversation)).toEqual({
      reason: VIEWER_LEFT_REASON.LEFT,
      leftAt: conversation.viewer.leftAt,
    });
    expect(conversation.viewer).toMatchObject({ canPublish: false, canLeave: false });
  });

  it("(cenário 2.2, CHAT 26.09) removido do grupo: motivo `removed`", async () => {
    const conversation = await conversationOf(IDS.formerRemovedGroup);

    expect(departureOf(conversation)?.reason).toBe(VIEWER_LEFT_REASON.REMOVED);
  });

  it("(cenário 2.3, CHAT 26.10) transferido: motivo `transferred` e o destino só para o próprio transferido", async () => {
    const conversation = await conversationOf(OLD_CHANNEL);
    const items = await historyOf(OLD_CHANNEL);

    expect(departureOf(conversation)?.reason).toBe(VIEWER_LEFT_REASON.TRANSFERRED);
    expect(transferDestinationOf(items, PERSON.id)).toMatchObject({ id: "property-1" });
    // Sem `toProperty` (outra pessoa, ou o servidor não mandou), sem destino.
    expect(transferDestinationOf(items, ADMIN.id)).toBeNull();
    expect(
      transferDestinationOf(
        items.map(({ toProperty, ...item }) => item),
        PERSON.id,
      ),
    ).toBeNull();
  });

  it("inativado (decisão da Tech Lead de 2026-12-14): motivo `inactivated`", async () => {
    const conversation = await conversationOf(IDS.formerRemovedGroup, { id: "user-4", roles: [] });

    expect(conversation.viewer.leftReason).toBe("inactivated");
    expect(departureOf(conversation)).toEqual({
      reason: VIEWER_LEFT_REASON.INACTIVATED,
      leftAt: conversation.viewer.leftAt,
    });
  });

  it("motivo fora do contrato vira `null`, sem perder a data da saída", () => {
    const conversation = { viewer: { leftAt: "2026-12-01T10:00:00Z", leftReason: "outro" } };

    expect(departureOf(conversation)).toEqual({ reason: null, leftAt: "2026-12-01T10:00:00Z" });
  });

  it("vale o destino da transferência mais recente", () => {
    const departed = (id, occurredAt, propertyId) => ({
      id,
      action: HISTORY_ACTION.PARTICIPANT_DEPARTED,
      occurredAt,
      reason: "transfer",
      subject: { id: PERSON.id },
      toProperty: { id: propertyId },
    });

    expect(
      transferDestinationOf(
        [departed("b", "2026-12-02T10:00:00Z", "p-2"), departed("a", "2026-11-01T10:00:00Z", "p-1")],
        PERSON.id,
      ),
    ).toEqual({ id: "p-2" });
  });

  it("(cenário 2.6, CHAT 22.19) o canal de propriedade inativada traz o aviso a quem participou", async () => {
    const conversation = await conversationOf(INACTIVE_CHANNEL);
    const items = await historyOf(INACTIVE_CHANNEL);

    expect(propertyInactivationOf(items)).toMatchObject({
      action: HISTORY_ACTION.PROPERTY_INACTIVATED,
    });
    expect(conversation.readOnly).toBe(true);
    expect(departureOf(conversation)?.reason).toBe(VIEWER_LEFT_REASON.TRANSFERRED);
    expect(propertyInactivationOf(await historyOf(OLD_CHANNEL))).toBeNull();
    expect(propertyInactivationOf(undefined)).toBeNull();
  });

  it("(cenário 2.4, CHAT 27.06) com o colega inativado, a conversa é legível e o nome leva (inativo)", async () => {
    const conversation = await conversationOf(IDS.directInactive, ADMIN);
    const page = await chatService.listConversationMessages(IDS.directInactive, {}, contextOf(ADMIN));

    expect(isFormerParticipant(conversation)).toBe(false);
    expect(conversation.readOnly).toBe(true);
    expect(describeConversation(conversation).title).toContain(INACTIVE_SUFFIX);
    expect(Array.isArray(page.items)).toBe(true);
  });
});

describe("só leitura no store das mensagens (T046)", () => {
  const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

  function storeOf(options = {}) {
    const markRead = jest.fn(async () => undefined);
    const sendMessage = jest.fn(async () => {
      throw new Error("não deveria enviar");
    });
    const store = createConversationMessagesStore(
      "conv-1",
      { userId: PERSON.id, roles: [] },
      {
        ...options,
        deps: {
          listMessages: jest.fn(async () => ({
            items: [
              { id: "m-1", conversationId: "conv-1", seq: 1, body: "Oi", author: { id: "x" }, createdAt: "2026-12-01T10:00:00Z" },
            ],
            hasMoreBefore: false,
            hasMoreAfter: false,
          })),
          sendMessage,
          markRead,
          randomUUID: () => "uuid-1",
          hasRecentInteraction: () => true,
          markInteraction: () => {},
          subscribeInteraction: () => () => {},
          subscribeEvents: () => () => {},
          subscribeResync: () => () => {},
          subscribeRealtimeStatus: () => () => {},
          getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
        },
      },
    );

    return { store, markRead, sendMessage };
  }

  it("só leitura: carrega, mas não marca a leitura nem envia", async () => {
    const { store, markRead, sendMessage } = storeOf({ readOnly: true });
    store.start();
    await flush();

    expect(store.getSnapshot().status).toBe(LOAD_STATUS.READY);
    expect(store.send("Olá")).toBe(false);
    expect(store.getSnapshot().pending).toEqual([]);
    expect(markRead).not.toHaveBeenCalled();
    expect(sendMessage).not.toHaveBeenCalled();
    store.dispose();
  });

  it("sem saber ainda (`null`), segura a marca até `setReadOnly(false)`", async () => {
    const { store, markRead } = storeOf({ readOnly: null });
    store.start();
    await flush();
    expect(markRead).not.toHaveBeenCalled();

    store.setReadOnly(false);
    expect(markRead).toHaveBeenCalledWith("conv-1", { lastReadSeq: 1 }, expect.anything());
    store.dispose();
  });

  it("sem saber ainda, e depois só leitura: nunca marca", async () => {
    const { store, markRead } = storeOf({ readOnly: null });
    store.start();
    await flush();
    store.setReadOnly(true);

    expect(markRead).not.toHaveBeenCalled();
    store.dispose();
  });

  it("sem a opção, quem participa marca ao abrir, como na SPEC-024", async () => {
    const { store, markRead } = storeOf();
    store.start();
    await flush();

    expect(markRead).toHaveBeenCalledTimes(1);
    store.dispose();
  });
});

describe("tela da conversa de quem não participa mais (cenário 2.2)", () => {
  async function settle() {
    for (let round = 0; round < 3; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function render(user, conversationId) {
    mockSession.user = user;
    mockParams.id = conversationId;
    realtimeClient.start(contextOf(user));
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  it.each([
    ["saiu do grupo", IDS.formerLeftGroup],
    ["removido do grupo", IDS.formerRemovedGroup],
    ["transferido", OLD_CHANNEL],
  ])("%s: mostra as mensagens até a saída, sem `markConversationRead` e sem campo de escrever", async (_, id) => {
    const markRead = jest.spyOn(chatService, "markConversationRead");
    await render(PERSON, id);

    expect(renderer.root.findAllByType(MessageBubble).length).toBeGreaterThan(0);
    expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
    expect(markRead).not.toHaveBeenCalled();
  });

  it("quem participa continua com a marca de leitura ao abrir", async () => {
    const markRead = jest.spyOn(chatService, "markConversationRead");
    await render(ADMIN, IDS.direct);

    expect(markRead).toHaveBeenCalledWith(IDS.direct, expect.any(Object), contextOf(ADMIN));
  });
});

describe("aviso do CHAT 26.07: entrou depois do começo (history-access.js)", () => {
  const conversation = (joinedAt, createdAt = "2026-12-01T10:00:00Z") => ({
    createdAt,
    viewer: { joinedAt },
  });
  const AT_TOP = { hasMoreBefore: false };
  const LATE = "2026-12-02T08:00:00Z";

  it("aparece no topo quando a entrada é posterior à criação da conversa", () => {
    expect(showsJoinedAfterStartNotice(conversation(LATE), AT_TOP)).toBe(true);
  });

  it("não aparece enquanto há mensagens antes a carregar", () => {
    expect(showsJoinedAfterStartNotice(conversation(LATE), { hasMoreBefore: true })).toBe(false);
    expect(showsJoinedAfterStartNotice(conversation(LATE), {})).toBe(false);
    expect(showsJoinedAfterStartNotice(conversation(LATE))).toBe(false);
  });

  it("não aparece para quem entrou na criação, mesmo em outro fuso", () => {
    expect(showsJoinedAfterStartNotice(conversation("2026-12-01T10:00:00Z"), AT_TOP)).toBe(false);
    expect(showsJoinedAfterStartNotice(conversation("2026-12-01T07:00:00-03:00"), AT_TOP)).toBe(
      false,
    );
  });

  it("sem uma das datas, ou com data inválida, não aparece", () => {
    expect(showsJoinedAfterStartNotice(conversation(undefined), AT_TOP)).toBe(false);
    expect(showsJoinedAfterStartNotice(conversation(LATE, null), AT_TOP)).toBe(false);
    expect(showsJoinedAfterStartNotice(conversation("ontem"), AT_TOP)).toBe(false);
    expect(showsJoinedAfterStartNotice(undefined, AT_TOP)).toBe(false);
  });
});
