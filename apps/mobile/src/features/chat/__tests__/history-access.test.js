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
// - as telas (T046): o aviso do CHAT 26.07 no topo de quem entrou depois do
//   começo; a faixa no lugar do campo de escrever, a linha do cabeçalho e os
//   avisos do sistema dos CHAT 26.08 (saiu), 26.09 (removido) e 26.10
//   (transferido, com e sem `toProperty`); e o aviso e a faixa do CHAT 22.19.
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
const { Text } = require("react-native");
const { JoinedAfterStartNotice, ReadOnlyBar } = require("@/features/chat/components/HistoryAccess");
const HistoryStart = require("@/features/chat/components/HistoryStart").default;
const {
  conversationNoticesOf,
  departureSubtitleOf,
  JOINED_AFTER_START_NOTICE,
  joinedAfterStartNoticeOf,
  readOnlyBarOf,
} = require("@/features/chat/history-presentation");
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

// --- Telas (T046) ---------------------------------------------------------------

const DATE = new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" });
const dateOf = (iso) => DATE.format(new Date(iso));
const itemOf = (items, action) => items.find((item) => item.action === action);

describe("avisos do sistema e faixa (history-presentation.js)", () => {
  const VIEWER = "user-9";
  const group = { type: "group", name: "Recepção — Turno da noite" };
  const channel = { type: "channel", channelKind: "property", property: { id: "p-1", name: "Hotel Batel" } };
  const at = "2026-11-26T15:00:00Z";
  const textsOf = (items, conversation) =>
    conversationNoticesOf(items, conversation, new Date("2026-12-14T12:00:00Z"), VIEWER).map(
      (notice) => notice.text,
    );

  it("(CHAT 26.08) a própria saída: \"Você saiu do grupo em …\", sem repetir o aviso da SPEC-022", () => {
    const items = [{ id: "h1", action: HISTORY_ACTION.PARTICIPANT_LEFT, occurredAt: at, subject: { id: VIEWER, name: "Lúcia" } }];

    expect(textsOf(items, group)).toEqual([`Você saiu do grupo em ${dateOf(at)}`]);
    // A saída de outra pessoa segue o aviso da SPEC-022 (CHAT 22.28).
    expect(
      textsOf([{ ...items[0], subject: { id: "user-3", name: "Ana Souza" } }], group),
    ).toEqual(["Ana Souza saiu do grupo"]);
  });

  it("(CHAT 26.09) a própria remoção: \"Carlos Pereira removeu você do grupo em …\"", () => {
    const item = {
      id: "h2",
      action: HISTORY_ACTION.PARTICIPANT_REMOVED,
      occurredAt: at,
      actor: { id: "user-2", name: "Carlos Pereira" },
      subject: { id: VIEWER, name: "Lúcia" },
    };
    const [notice] = conversationNoticesOf([item], group, new Date(), VIEWER);

    expect(notice).toMatchObject({ id: "h2", icon: "user", occurredAt: at });
    expect(notice.text).toBe(`Carlos Pereira removeu você do grupo em ${dateOf(at)}`);
    expect(textsOf([{ ...item, subject: { id: "user-3" } }], group)).toEqual([]);
    // Sem quem removeu, a versão reserva, sem gênero (DEC-026 q7, DEC-105 q4).
    expect(textsOf([{ ...item, actor: undefined }], group)).toEqual([
      `Sua participação no grupo foi encerrada em ${dateOf(at)}`,
    ]);
  });

  it("(CHAT 26.10) a transferência com e sem `toProperty`", () => {
    const item = {
      id: "h3",
      action: HISTORY_ACTION.PARTICIPANT_DEPARTED,
      occurredAt: at,
      reason: "transfer",
      subject: { id: VIEWER },
      toProperty: { id: "p-9", name: "Hotel Centro" },
    };
    const { toProperty, ...withoutDestination } = item;

    // Sem gênero (DEC-026 q7, DEC-105 q4): CHAT 26.10 e, sem destino, 26.18.
    expect(textsOf([item], channel)).toEqual([`Sua transferência para o Hotel Centro foi em ${dateOf(at)}`]);
    expect(textsOf([withoutDestination], channel)).toEqual([`Sua transferência foi em ${dateOf(at)}`]);
    // A transferência de outra pessoa não vira aviso.
    expect(textsOf([{ ...item, subject: { id: "x" } }], channel)).toEqual([]);
  });

  it("(CHAT 22.19) a propriedade inativada, com e sem o nome", () => {
    const item = { id: "h4", action: HISTORY_ACTION.PROPERTY_INACTIVATED, occurredAt: at };

    expect(textsOf([item], { ...channel, property: { id: "p-1", name: "Hotel Centro" } })).toEqual([
      "A propriedade Hotel Centro foi inativada. O histórico continua disponível.",
    ]);
    expect(textsOf([item], { ...channel, property: { id: "p-1" } })).toEqual([
      "A propriedade foi inativada. O histórico continua disponível.",
    ]);
  });

  it("(CHAT 26.07) quem foi adicionado lê \"Carlos Pereira adicionou você ao grupo\"", () => {
    const item = {
      id: "h5",
      action: HISTORY_ACTION.PARTICIPANT_ADDED,
      occurredAt: at,
      actor: { id: "user-2", name: "Carlos Pereira" },
      subject: { id: VIEWER, name: "Lúcia" },
    };

    expect(textsOf([item], group)).toEqual(["Carlos Pereira adicionou você ao grupo"]);
  });

  it("faixa e cabeçalho pelo motivo da saída (CHAT 26.08 a 26.10)", () => {
    const former = (conversation, leftReason) => ({
      ...conversation,
      viewer: { leftAt: at, leftReason, canPublish: false },
    });
    const departed = (toProperty) => [
      {
        id: "h3",
        action: HISTORY_ACTION.PARTICIPANT_DEPARTED,
        occurredAt: at,
        reason: "transfer",
        subject: { id: VIEWER },
        ...(toProperty ? { toProperty } : {}),
      },
    ];

    expect(readOnlyBarOf(former(group, "left"), [], VIEWER)).toEqual({
      icon: "logout",
      text: "Você saiu deste grupo. Vê o histórico até a sua saída e não pode enviar mensagens.",
    });
    expect(readOnlyBarOf(former(group, "removed"), [], VIEWER)).toEqual({
      icon: "lock",
      text: "Sua participação neste grupo foi encerrada. Você vê o histórico até a remoção e não pode enviar mensagens.",
    });
    expect(
      readOnlyBarOf(former(channel, "transferred"), departed({ id: "p-9", name: "Hotel Centro" }), VIEWER),
    ).toEqual({
      icon: "lock",
      text: "Você vê o histórico deste canal até a sua transferência. O canal do Hotel Centro já está nas suas conversas.",
    });
    // CHAT 26.18: transferência sem destino.
    expect(readOnlyBarOf(former(channel, "transferred"), departed(null), VIEWER)?.text).toBe(
      "Você vê o histórico deste canal até a sua transferência. O canal da sua propriedade atual já está nas suas conversas.",
    );

    expect(departureSubtitleOf(former(group, "left"))).toBe("Grupo · você saiu");
    expect(departureSubtitleOf(former(group, "removed"))).toBe("Grupo · só leitura");
    expect(departureSubtitleOf(former(channel, "transferred"))).toBe("Canal · após a transferência");
  });

  it("(CHAT 22.19) o canal da propriedade inativada fica com a faixa do canal, mesmo para quem saiu", () => {
    const inactive = { ...channel, readOnly: true, viewer: { leftAt: at, leftReason: "transferred" } };

    expect(readOnlyBarOf(inactive, [], VIEWER)).toEqual({
      icon: "lock",
      text: "Canal só para leitura. Não há participantes nem mensagens novas.",
    });
    expect(departureSubtitleOf(inactive)).toBeNull();
  });

  it("sem frame (inativação, motivo fora do contrato) e para quem participa: sem faixa nova", () => {
    expect(readOnlyBarOf({ ...group, viewer: { leftAt: at, leftReason: "inactivated" } }, [], VIEWER)).toBeNull();
    expect(readOnlyBarOf({ ...group, viewer: { leftAt: at, leftReason: "outro" } }, [], VIEWER)).toBeNull();
    expect(readOnlyBarOf({ ...group, viewer: { canPublish: true } }, [], VIEWER)).toBeNull();
    expect(departureSubtitleOf({ ...group, viewer: { leftAt: at, leftReason: "inactivated" } })).toBeNull();
    expect(departureSubtitleOf({ ...group, viewer: { canPublish: true } })).toBeNull();
  });

  it("(CHAT 26.07) o texto do aviso segue a regra de `showsJoinedAfterStartNotice`", () => {
    const createdAt = "2026-11-01T10:00:00Z";

    expect(joinedAfterStartNoticeOf({ createdAt, viewer: { joinedAt: "2026-11-28T10:00:00Z" } })).toBe(
      "Você vê as mensagens a partir de quando entrou. As anteriores não aparecem.",
    );
    expect(joinedAfterStartNoticeOf({ createdAt, viewer: { joinedAt: createdAt } })).toBeNull();
  });

  it("os componentes não aparecem sem conteúdo", () => {
    let tree;
    act(() => {
      tree = create(
        React.createElement(React.Fragment, null, [
          React.createElement(JoinedAfterStartNotice, { key: "a", text: null }),
          React.createElement(ReadOnlyBar, { key: "b", bar: null }),
        ]),
      );
    });

    expect(tree.toJSON()).toBeNull();
    act(() => tree.unmount());
  });
});

describe("telas de quem só lê (T046, mock de cliente)", () => {
  async function settle() {
    for (let round = 0; round < 4; round += 1) {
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

  const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
  const barText = () => renderer.root.findByType(ReadOnlyBar).props.bar?.text;

  it("(CHAT 26.08) saiu do grupo: cabeçalho, aviso da saída e faixa", async () => {
    const items = await historyOf(IDS.formerLeftGroup);
    await render(PERSON, IDS.formerLeftGroup);

    expect(texts()).toContain("Grupo · você saiu");
    expect(texts()).toContain(
      `Você saiu do grupo em ${dateOf(itemOf(items, HISTORY_ACTION.PARTICIPANT_LEFT).occurredAt)}`,
    );
    expect(barText()).toBe(
      "Você saiu deste grupo. Vê o histórico até a sua saída e não pode enviar mensagens.",
    );
    expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
  });

  it("(CHAT 26.09) removido do grupo: cabeçalho, aviso da remoção e faixa", async () => {
    const items = await historyOf(IDS.formerRemovedGroup);
    const removal = itemOf(items, HISTORY_ACTION.PARTICIPANT_REMOVED);
    await render(PERSON, IDS.formerRemovedGroup);

    expect(texts()).toContain("Grupo · só leitura");
    expect(texts()).toContain(`${removal.actor.name} removeu você do grupo em ${dateOf(removal.occurredAt)}`);
    expect(barText()).toBe(
      "Sua participação neste grupo foi encerrada. Você vê o histórico até a remoção e não pode enviar mensagens.",
    );
  });

  it("(CHAT 26.10) transferido: o canal antigo carrega o histórico e mostra o destino", async () => {
    const departed = itemOf(await historyOf(OLD_CHANNEL), HISTORY_ACTION.PARTICIPANT_DEPARTED);
    const history = jest.spyOn(chatService, "listConversationHistory");
    await render(PERSON, OLD_CHANNEL);

    const destination = departed.toProperty.name;
    expect(history).toHaveBeenCalledWith(OLD_CHANNEL, {}, contextOf(PERSON));
    expect(texts()).toContain("Canal · após a transferência");
    expect(texts()).toContain(`Sua transferência para o ${destination} foi em ${dateOf(departed.occurredAt)}`);
    expect(barText()).toBe(
      `Você vê o histórico deste canal até a sua transferência. O canal do ${destination} já está nas suas conversas.`,
    );
  });

  it("(CHAT 26.10) sem o histórico, a faixa segue sem o destino", async () => {
    jest.spyOn(chatService, "listConversationHistory").mockRejectedValue(new Error("falhou"));
    await render(PERSON, OLD_CHANNEL);

    expect(barText()).toBe(
      "Você vê o histórico deste canal até a sua transferência. O canal da sua propriedade atual já está nas suas conversas.",
    );
    expect(renderer.root.findAllByType(MessageBubble).length).toBeGreaterThan(0);
  });

  it("(CHAT 22.19) canal da propriedade inativada: aviso do sistema e faixa do canal", async () => {
    const conversation = await conversationOf(INACTIVE_CHANNEL);
    await render(PERSON, INACTIVE_CHANNEL);

    expect(texts()).toContain(
      `A propriedade ${conversation.property.name} foi inativada. O histórico continua disponível.`,
    );
    expect(texts()).toContain("Canal · somente leitura");
    expect(barText()).toBe("Canal só para leitura. Não há participantes nem mensagens novas.");
    expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
  });

  it("quem participa não vê faixa nova e continua com o campo de escrever", async () => {
    await render(ADMIN, IDS.direct);

    expect(renderer.root.findByType(ReadOnlyBar).props.bar).toBeNull();
    expect(renderer.root.findAllByType(Composer)).toHaveLength(1);
  });

  it("(CHAT 26.07) no topo do histórico, o aviso no lugar do início da conversa", async () => {
    const base = await conversationOf(IDS.direct, ADMIN);
    jest.spyOn(chatService, "getConversation").mockResolvedValue({
      ...base,
      createdAt: "2026-11-01T10:00:00Z",
      viewer: { ...base.viewer, joinedAt: "2026-11-28T10:00:00Z" },
    });
    jest.spyOn(chatService, "listConversationMessages").mockResolvedValue({
      items: [
        {
          id: "m-1",
          conversationId: IDS.direct,
          seq: 1,
          body: "Bem-vinda!",
          author: { id: "user-x", name: "Carlos Pereira" },
          createdAt: "2026-11-28T19:02:00Z",
        },
      ],
      hasMoreBefore: false,
      hasMoreAfter: false,
    });
    await render(ADMIN, IDS.direct);

    expect(texts()).toContain(JOINED_AFTER_START_NOTICE);
    expect(renderer.root.findAllByType(HistoryStart)).toHaveLength(0);
  });
});

// --- Respostas da UX/UI (tarefa 72b88682, 2026-12-15) ----------------------------

describe("inativação no grupo e no canal (CHAT 26.17 e 26.21)", () => {
  const VIEWER = "user-9";
  const group = { type: "group", name: "Recepção — Turno da noite" };
  const channel = { type: "channel", channelKind: "manual", name: "Gerentes regionais" };
  const at = "2026-11-25T10:00:00Z";
  const departed = {
    id: "h-10",
    action: HISTORY_ACTION.PARTICIPANT_DEPARTED,
    occurredAt: at,
    reason: "inactivation",
    subject: { id: "user-4", name: "Carlos Pereira", status: "inactive" },
  };
  const ownerChanged = {
    id: "h-11",
    action: HISTORY_ACTION.OWNER_CHANGED,
    occurredAt: at,
    reason: "ownerInactivated",
    subject: { id: "user-3", name: "Ana Souza", status: "active" },
  };
  const noticesOf = (items, conversation) =>
    conversationNoticesOf(items, conversation, new Date("2026-12-14T12:00:00Z"), VIEWER);

  it("(26.17) \"{nome} saiu do grupo: conta inativada\", com o ícone de saída; no canal, \"saiu do canal\"", () => {
    const [notice] = noticesOf([departed], group);

    expect(notice).toMatchObject({ id: "h-10", icon: "logout", occurredAt: at });
    expect(notice.text).toBe("Carlos Pereira saiu do grupo: conta inativada");
    expect(noticesOf([departed], channel)[0].text).toBe("Carlos Pereira saiu do canal: conta inativada");
  });

  it("(26.21) dono inativado: a saída e, depois, \"{novo dono} agora cuida do grupo\"", () => {
    // O histórico chega do mais recente ao mais antigo.
    const notices = noticesOf([ownerChanged, departed], group);

    expect(notices.map((notice) => notice.text)).toEqual([
      "Carlos Pereira saiu do grupo: conta inativada",
      "Ana Souza agora cuida do grupo",
    ]);
    expect(notices[1].icon).toBe("users");
    expect(noticesOf([{ ...ownerChanged, subject: { id: VIEWER, name: "Lúcia" } }], group)[0].text).toBe(
      "Você agora cuida do grupo",
    );
    // A troca de dono por saída comum não é deste aviso.
    expect(noticesOf([{ ...ownerChanged, reason: "ownerLeft" }], group)).toEqual([]);
  });

  it("autor inativado: \"{nome} (inativo)\" e a foto a 50%", () => {
    let tree;
    act(() => {
      tree = create(
        React.createElement(MessageBubble, {
          message: { body: "Fecho a recepção hoje às 23h.", createdAt: at, author: departed.subject },
          isOwn: false,
          showAuthor: true,
        }),
      );
    });

    const names = tree.root.findAllByType(Text).map((node) => node.props.children);
    expect(names).toContain(`Carlos Pereira ${INACTIVE_SUFFIX}`);
    const avatar = tree.root.findByProps({ testID: "inactive-author-avatar" });
    expect(avatar.props.style).toEqual({ opacity: 0.5 });
    act(() => tree.unmount());

    act(() => {
      tree = create(
        React.createElement(MessageBubble, {
          message: { body: "Combinado", createdAt: at, author: ownerChanged.subject },
          isOwn: false,
          showAuthor: true,
        }),
      );
    });
    expect(tree.root.findAllByProps({ testID: "inactive-author-avatar" })).toHaveLength(0);
    act(() => tree.unmount());
  });

  it("quem saiu pela inativação não vê o cadeado de quem não publica", async () => {
    const base = await conversationOf(IDS.formerRemovedGroup);
    jest.spyOn(chatService, "getConversation").mockResolvedValue({
      ...base,
      viewer: { ...base.viewer, leftReason: VIEWER_LEFT_REASON.INACTIVATED },
    });
    mockSession.user = PERSON;
    mockParams.id = IDS.formerRemovedGroup;
    realtimeClient.start(contextOf(PERSON));
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    for (let round = 0; round < 4; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }

    const texts = renderer.root.findAllByType(Text).map((node) => node.props.children);
    expect(texts.some((text) => typeof text === "string" && text.includes("Você pode ler as mensagens"))).toBe(false);
    expect(renderer.root.findByType(ReadOnlyBar).props.bar).toBeNull();
    expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
  });
});

describe("linha só leitura na lista de conversas (CHAT 26.14, DEC-086 q1)", () => {
  const ConversationRow = require("@/features/chat/components/ConversationRow").default;
  const { readOnlyPreviewOf } = require("@/features/chat/history-presentation");
  const Icon = require("@/components/ui/Icon").default;
  const { colors } = require("@/theme");
  const leftAt = "2026-11-26T15:00:00Z";
  const group = {
    id: "conv-9",
    type: "group",
    name: "Recepção — Turno da noite",
    readOnly: false,
    lastActivityAt: leftAt,
    hasUnread: true,
    lastMessage: { body: "Quem cobre o sábado?", author: { id: "user-2", name: "Carlos" } },
  };
  const former = (conversation, leftReason) => ({
    ...conversation,
    viewer: { leftAt, leftReason, canPublish: false },
  });

  it("prévia por motivo, sem gênero", () => {
    expect(readOnlyPreviewOf(former(group, "left"))).toBe("Você saiu deste grupo");
    expect(readOnlyPreviewOf(former({ ...group, type: "channel", channelKind: "manual" }, "left"))).toBe(
      "Você saiu deste canal",
    );
    expect(readOnlyPreviewOf(former(group, "removed"))).toBe("Participação encerrada");
    expect(readOnlyPreviewOf(former(group, "transferred"))).toBe("Transferência para outra propriedade");
    // Sem texto no frame: a linha fica com a prévia da última mensagem.
    expect(readOnlyPreviewOf(former(group, "inactivated"))).toBeNull();
    expect(readOnlyPreviewOf(group)).toBeNull();
  });

  function renderRow(conversation) {
    let tree;
    act(() => {
      tree = create(React.createElement(ConversationRow, { conversation, viewerId: "user-9" }));
    });
    return tree;
  }

  it("nome e prévia em cinza, cadeado antes da prévia e sem não lida", () => {
    const tree = renderRow(former(group, "left"));
    const byText = (value) => tree.root.findAllByType(Text).find((node) => node.props.children === value);
    const title = byText("Recepção — Turno da noite");
    const preview = byText("Você saiu deste grupo");
    const flat = (node) => Object.assign({}, ...[node.props.style].flat(3).filter(Boolean));

    expect(title.props.children).toBe("Recepção — Turno da noite");
    expect(preview.props.children).toBe("Você saiu deste grupo");
    expect(flat(title).color).toBe(colors.text.muted);
    expect(flat(preview).color).toBe(colors.text.muted);
    expect(tree.root.findAllByType(Icon).map((node) => node.props.name)).toContain("lock");
    expect(tree.root.findAllByProps({ accessibilityLabel: "Mensagem não lida" })).toHaveLength(0);
    expect(tree.root.findByProps({ accessibilityRole: "button" }).props.accessibilityLabel).toContain("só leitura");
    act(() => tree.unmount());
  });

  it("quem participa continua com a linha de sempre", () => {
    const tree = renderRow(group);

    expect(tree.root.findAllByType(Icon).map((node) => node.props.name)).not.toContain("lock");
    expect(tree.root.findAllByProps({ accessibilityLabel: "Mensagem não lida" }).length).toBeGreaterThan(0);
    act(() => tree.unmount());
  });
});
