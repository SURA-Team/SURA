// Contadores de não lidas (SPEC-028, T010; cenários 1.1 a 1.4; CHAT 28.01 e
// 28.09). Três partes:
// - o mock de cliente (T002): `unreadCount` e `mute` na lista e no detalhe,
//   `getChatUnreadSummary` sem as silenciadas e sem Solicitações, e
//   `notificationState.updated` só às conexões de quem leu;
// - o modelo: o contador da linha a partir do servidor, das mensagens que
//   chegaram e do evento;
// - o hook `useUnreadCounters`, com dependências falsas: soma local,
//   `notificationState.updated`, reconexão e sem conexão (último valor);
// - as telas (T014): o número na linha, cinza e com o sino cortado na
//   silenciada, e o total na aba "Conversas" (CHAT 28.01).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const chatService = require("@/services/chat/chat-service");
const chatMock = require("@/services/chat/chat-service.mock");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { MUTE_DURATION, REALTIME_EVENT } = require("@/services/chat/chat-types");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const {
  activeMuteOf,
  applyUnreadCounts,
  recordArrival,
} = require("@/features/chat/unread-counters-model");
const useUnreadCounters = require("@/features/chat/useUnreadCounters").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const CARLOS_ID = "user-2";
const HOUR_MS = 60 * 60 * 1000;

const byId = (items, id) => items.find((item) => item.id === id);

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

describe("mock de cliente: contadores (T002)", () => {
  beforeEach(() => chatMock.resetChatMock());

  async function listed(id) {
    const page = await chatService.listConversations({ limit: 100 }, ADMIN);
    return byId(page.items, id);
  }

  test("a linha traz `unreadCount`: `lastSeq` menos o que a pessoa viu (cenário 1.1)", async () => {
    const direct = await listed(IDS.direct);

    expect(direct.unreadCount).toBe(direct.lastSeq - 2);
    expect(direct.unreadCount).toBeGreaterThan(0);
    expect((await listed(IDS.group)).unreadCount).toBe(0);
  });

  test("o detalhe também traz `unreadCount`", async () => {
    const detail = await chatService.getConversation(IDS.direct, ADMIN);

    expect(detail.unreadCount).toBe((await listed(IDS.direct)).unreadCount);
  });

  test("o total soma as conversas da lista; chegar mensagem soma 1 (cenário 1.1)", async () => {
    const page = await chatService.listConversations({ limit: 100 }, ADMIN);
    const sum = page.items
      .filter((item) => !item.mute)
      .reduce((total, item) => total + (item.unreadCount ?? 0), 0);

    expect(await chatService.getChatUnreadSummary(ADMIN)).toEqual({ unreadTotal: sum });

    chatMock.simulateIncomingMessage(IDS.direct, CARLOS_ID, "Bom dia");
    expect(await chatService.getChatUnreadSummary(ADMIN)).toEqual({ unreadTotal: sum + 1 });
  });

  test("ler a conversa zera o contador dela e tira do total (cenário 1.2)", async () => {
    const before = await chatService.getChatUnreadSummary(ADMIN);
    const direct = await listed(IDS.direct);

    await chatService.markConversationRead(IDS.direct, { lastReadSeq: direct.lastSeq }, ADMIN);

    expect((await listed(IDS.direct)).unreadCount).toBe(0);
    expect((await chatService.getChatUnreadSummary(ADMIN)).unreadTotal).toBe(
      before.unreadTotal - direct.unreadCount,
    );
  });

  test("a silenciada continua contando na linha, mas sai do total (cenário 1.3)", async () => {
    const before = await chatService.getChatUnreadSummary(ADMIN);
    const direct = await listed(IDS.direct);

    await chatService.muteConversation(IDS.direct, { duration: MUTE_DURATION.ALWAYS }, ADMIN);
    chatMock.simulateIncomingMessage(IDS.direct, CARLOS_ID, "Mais uma");

    const after = await listed(IDS.direct);
    expect(after.unreadCount).toBe(direct.unreadCount + 1);
    expect(after.mute).toEqual({ duration: MUTE_DURATION.ALWAYS });
    expect((await chatService.getChatUnreadSummary(ADMIN)).unreadTotal).toBe(
      before.unreadTotal - direct.unreadCount,
    );
  });

  test("solicitação pendente ou arquivada não soma no total (cenário 1.4)", async () => {
    const before = await chatService.getChatUnreadSummary(ADMIN);
    const requests = await chatService.listConversationRequests({}, ADMIN);
    const request = requests.items[0];

    chatMock.simulateIncomingMessage(request.conversationId, request.sender.id, "Oi");
    expect(await chatService.getChatUnreadSummary(ADMIN)).toEqual(before);
  });

  test("ler avisa só os aparelhos de quem leu, com o contador e o total", async () => {
    const publish = jest.spyOn(realtimeMock, "publishMockRealtimeEvent");
    const direct = await listed(IDS.direct);

    await chatService.markConversationRead(IDS.direct, { lastReadSeq: direct.lastSeq }, ADMIN);

    const call = publish.mock.calls.find(([, event]) => {
      const payload = typeof event === "function" ? event(ADMIN.userId) : event;
      return payload?.type === REALTIME_EVENT.NOTIFICATION_STATE_UPDATED;
    });
    expect(call[0]).toEqual([ADMIN.userId]);
    const payload = typeof call[1] === "function" ? call[1](ADMIN.userId) : call[1];
    expect(payload.data).toEqual({
      conversationId: IDS.direct,
      unreadCount: 0,
      lastReadSeq: direct.lastSeq,
      unreadTotal: (await chatService.getChatUnreadSummary(ADMIN)).unreadTotal,
    });
    publish.mockRestore();
  });

  test("ler sem avançar a marca não avisa", async () => {
    const publish = jest.spyOn(realtimeMock, "publishMockRealtimeEvent");

    await chatService.markConversationRead(IDS.direct, { lastReadSeq: 1 }, ADMIN);

    expect(publish).not.toHaveBeenCalled();
    publish.mockRestore();
  });
});

describe("modelo dos contadores", () => {
  const NOW = Date.parse("2026-12-18T12:00:00.000Z");
  const server = (overrides = {}) => ({ id: "c1", lastSeq: 10, unreadCount: 2, ...overrides });

  test("sem nada novo, vale o servidor", () => {
    const [item] = applyUnreadCounts([server()], { arrivals: new Map(), states: new Map(), now: NOW });

    expect(item.unreadCount).toBe(2);
  });

  test("soma as mensagens de outros que chegaram depois da lista (cenário 1.1)", () => {
    let arrivals = new Map();
    arrivals = recordArrival(arrivals, "c1", 10);
    arrivals = recordArrival(arrivals, "c1", 11);
    arrivals = recordArrival(arrivals, "c1", 12);
    arrivals = recordArrival(arrivals, "c1", 12);

    const [item] = applyUnreadCounts([server()], { arrivals, states: new Map(), now: NOW });

    expect(item.unreadCount).toBe(4);
  });

  test("o evento de leitura zera, e o que chega depois soma de novo (cenário 1.2)", () => {
    let arrivals = recordArrival(new Map(), "c1", 11);
    const states = new Map([["c1", { conversationId: "c1", unreadCount: 0, lastReadSeq: 11, unreadTotal: 0 }]]);

    expect(applyUnreadCounts([server()], { arrivals, states, now: NOW })[0].unreadCount).toBe(0);

    arrivals = recordArrival(arrivals, "c1", 12);
    expect(applyUnreadCounts([server()], { arrivals, states, now: NOW })[0].unreadCount).toBe(1);
  });

  test("a lista mais nova que o evento vale", () => {
    const states = new Map([["c1", { conversationId: "c1", unreadCount: 0, lastReadSeq: 8, unreadTotal: 0 }]]);

    const [item] = applyUnreadCounts([server({ lastSeq: 12, unreadCount: 1 })], {
      arrivals: new Map(),
      states,
      now: NOW,
    });

    expect(item.unreadCount).toBe(1);
  });

  test("o evento troca o silêncio da linha; o silêncio vencido não vale (cenários 3.5 e 3.7)", () => {
    const mute = { duration: MUTE_DURATION.EIGHT_HOURS, until: new Date(NOW + HOUR_MS).toISOString() };
    const states = new Map([["c1", { conversationId: "c1", unreadCount: 2, lastReadSeq: 8, mute, unreadTotal: 0 }]]);

    expect(applyUnreadCounts([server()], { arrivals: new Map(), states, now: NOW })[0].mute).toEqual(mute);
    expect(
      applyUnreadCounts([server()], { arrivals: new Map(), states, now: NOW + 2 * HOUR_MS })[0].mute,
    ).toBeUndefined();
  });

  test("`activeMuteOf`: sempre vale; com prazo, só antes de `until`", () => {
    expect(activeMuteOf({ duration: MUTE_DURATION.ALWAYS }, NOW)).toEqual({ duration: MUTE_DURATION.ALWAYS });
    expect(activeMuteOf(undefined, NOW)).toBeNull();
    const until = new Date(NOW).toISOString();
    expect(activeMuteOf({ duration: MUTE_DURATION.ONE_WEEK, until }, NOW)).toBeNull();
  });

  test("quem não participa mais fica sem contador", () => {
    const arrivals = recordArrival(new Map(), "c1", 11);
    const [item] = applyUnreadCounts([server({ unreadCount: 0, viewer: { leftAt: "2026-12-01T00:00:00Z" } })], {
      arrivals,
      states: new Map(),
      now: NOW,
    });

    expect(item.unreadCount).toBe(0);
  });
});

describe("useUnreadCounters", () => {
  let deps;
  let events;
  let resyncs;
  let open;
  let latest;
  let renderer;

  const event = (data) => ({ type: REALTIME_EVENT.NOTIFICATION_STATE_UPDATED, eventId: "e", occurredAt: "", data });
  const created = (conversationId, seq, authorId = CARLOS_ID) => ({
    type: REALTIME_EVENT.MESSAGE_CREATED,
    data: { message: { id: `m${seq}`, conversationId, seq, author: { id: authorId } } },
  });
  const ITEMS = [
    { id: "c1", lastSeq: 10, unreadCount: 2 },
    { id: "c2", lastSeq: 5, unreadCount: 1, mute: { duration: MUTE_DURATION.ALWAYS } },
  ];

  function Probe({ items }) {
    latest = useUnreadCounters(ADMIN, items, { deps });
    return null;
  }

  async function mount(items = ITEMS) {
    await act(async () => {
      renderer = create(<Probe items={items} />);
    });
    await settle();
  }

  function emit(payload) {
    act(() => {
      for (const listener of [...events]) listener(payload);
    });
  }

  beforeEach(() => {
    events = new Set();
    resyncs = new Set();
    open = null;
    deps = {
      getChatUnreadSummary: jest.fn(async () => ({ unreadTotal: 2 })),
      subscribeEvents: jest.fn((listener) => {
        events.add(listener);
        return () => events.delete(listener);
      }),
      subscribeResync: jest.fn((listener) => {
        resyncs.add(listener);
        return () => resyncs.delete(listener);
      }),
      isConversationOpen: (id) => id === open,
      now: () => Date.parse("2026-12-18T12:00:00.000Z"),
    };
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
  });

  test("o total vem de `getChatUnreadSummary`, e as linhas trazem o contador", async () => {
    await mount();

    expect(deps.getChatUnreadSummary).toHaveBeenCalledWith(ADMIN);
    expect(latest.unreadTotal).toBe(2);
    expect(latest.items.map((item) => item.unreadCount)).toEqual([2, 1]);
  });

  test("mensagem de colega numa conversa fechada soma na linha e no total (cenário 1.1)", async () => {
    await mount();

    emit(created("c1", 11));
    emit(created("c1", 12));

    expect(byId(latest.items, "c1").unreadCount).toBe(4);
    expect(latest.unreadTotal).toBe(4);
  });

  test("a própria mensagem, a conversa aberta e a repetida não somam", async () => {
    await mount();
    open = "c1";

    emit(created("c1", 11));
    open = null;
    emit(created("c1", 12, ADMIN.userId));
    emit(created("c1", 13));
    emit(created("c1", 13));

    expect(byId(latest.items, "c1").unreadCount).toBe(3);
    expect(latest.unreadTotal).toBe(3);
  });

  test("a silenciada soma na linha e não no total (cenário 1.3)", async () => {
    await mount();

    emit(created("c2", 6));

    expect(byId(latest.items, "c2").unreadCount).toBe(2);
    expect(latest.unreadTotal).toBe(2);
  });

  test("conversa fora da lista (solicitação) não soma no total (cenário 1.4)", async () => {
    await mount();

    emit(created("request-1", 1));

    expect(latest.unreadTotal).toBe(2);
  });

  test("`notificationState.updated` troca o contador da linha e o total (cenário 1.2)", async () => {
    await mount();

    emit(event({ conversationId: "c1", unreadCount: 0, lastReadSeq: 10, unreadTotal: 0 }));

    expect(byId(latest.items, "c1").unreadCount).toBe(0);
    expect(latest.unreadTotal).toBe(0);

    emit(created("c1", 11));
    expect(latest.unreadTotal).toBe(1);
  });

  test("ao reconectar, o total é buscado de novo e vale o do servidor", async () => {
    await mount();
    emit(created("c1", 11));
    deps.getChatUnreadSummary.mockResolvedValueOnce({ unreadTotal: 7 });

    act(() => {
      for (const listener of [...resyncs]) listener();
    });
    await settle();

    expect(deps.getChatUnreadSummary).toHaveBeenCalledTimes(2);
    expect(latest.unreadTotal).toBe(7);
  });

  test("sem conexão, fica o último valor conhecido (CHAT 28.09)", async () => {
    await mount();
    emit(created("c1", 11));
    deps.getChatUnreadSummary.mockRejectedValueOnce(Object.assign(new Error("offline"), { code: "NETWORK_ERROR" }));

    act(() => {
      for (const listener of [...resyncs]) listener();
    });
    await settle();

    expect(latest.unreadTotal).toBe(3);
    expect(byId(latest.items, "c1").unreadCount).toBe(3);
  });

  test("sem resposta do total, ele fica em zero, e a lista continua", async () => {
    deps.getChatUnreadSummary.mockRejectedValueOnce(new Error("falhou"));
    await mount();

    expect(latest.unreadTotal).toBe(0);
    expect(latest.items).toHaveLength(2);
  });

  test("sair cancela as assinaturas", async () => {
    await mount();

    act(() => renderer.unmount());
    renderer = null;

    expect(events.size).toBe(0);
    expect(resyncs.size).toBe(0);
  });
});

// --- Telas (T014) ---------------------------------------------------------------

const { Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const { colors } = require("@/theme");

const textsIn = (node) =>
  node.findAllByType(Text).map((item) => [item.props.children].flat().join(""));
const flat = (node) => Object.assign({}, ...[node.props.style].flat(3).filter(Boolean));

describe("linha da conversa (CHAT 28.01)", () => {
  let tree;
  const base = {
    id: "c1",
    type: "group",
    name: "Recepção — Turno da noite",
    lastActivityAt: new Date().toISOString(),
    lastSeq: 5,
    readOnly: false,
    viewer: {},
  };

  function render(conversation) {
    act(() => {
      tree = create(<ConversationRow conversation={conversation} onPress={jest.fn()} />);
    });
  }

  afterEach(() => {
    act(() => tree?.unmount());
    tree = null;
  });

  test("mostra o número de não lidas (cenário 1.1)", () => {
    render({ ...base, hasUnread: true, unreadCount: 2 });

    expect(textsIn(tree.root)).toContain("2");
    expect(tree.root.findAllByProps({ accessibilityRole: "button" })[0].props.accessibilityLabel).toContain(
      "2 mensagens não lidas",
    );
    const badge = tree.root.findAllByProps({ accessibilityLabel: "Mensagem não lida" }).at(-1);
    expect(flat(badge).backgroundColor).toBe(colors.palette.primary[600]);
  });

  test("na silenciada, o número fica cinza e aparece o sino cortado (cenário 1.3)", () => {
    render({ ...base, hasUnread: true, unreadCount: 12, mute: { duration: MUTE_DURATION.ALWAYS } });

    expect(textsIn(tree.root)).toContain("12");
    const badge = tree.root.findAllByProps({ accessibilityLabel: "Mensagem não lida" }).at(-1);
    expect(flat(badge).backgroundColor).toBe(colors.palette.grey[200]);
    expect(tree.root.findAllByType(Icon).map((node) => node.props.name)).toContain("bell-off");
    expect(tree.root.findAllByProps({ accessibilityRole: "button" })[0].props.accessibilityLabel).toContain("silenciada");
  });

  test("silenciada sem não lidas: só o sino cortado", () => {
    render({ ...base, hasUnread: false, unreadCount: 0, mute: { duration: MUTE_DURATION.ALWAYS } });

    expect(tree.root.findAllByProps({ accessibilityLabel: "Mensagem não lida" })).toHaveLength(0);
    expect(tree.root.findAllByType(Icon).map((node) => node.props.name)).toContain("bell-off");
  });

  test("sem não lidas, sem número", () => {
    render({ ...base, hasUnread: false, unreadCount: 0 });

    expect(tree.root.findAllByProps({ accessibilityLabel: "Mensagem não lida" })).toHaveLength(0);
    expect(tree.root.findAllByType(Icon).map((node) => node.props.name)).not.toContain("bell-off");
  });
});

describe("lista de conversas: total na aba (CHAT 28.01)", () => {
  let tree;

  beforeEach(() => chatMock.resetChatMock());

  afterEach(() => {
    act(() => tree?.unmount());
    tree = null;
  });

  test("a aba \"Conversas\" mostra o total sem as silenciadas; a linha silenciada, o sino cortado", async () => {
    const ConversationListScreen = require("../../../app/chat/index").default;
    mockSession.user = { id: ADMIN.userId, roles: ADMIN.roles };
    await act(async () => {
      tree = create(<ConversationListScreen />);
    });
    await settle();

    const { unreadTotal } = await chatService.getChatUnreadSummary(ADMIN);
    expect(unreadTotal).toBeGreaterThan(0);
    expect(
      tree.root.findAllByProps({ accessibilityRole: "tab", accessibilityLabel: `Conversas, ${unreadTotal}` }).length,
    ).toBeGreaterThan(0);

    const rows = tree.root.findAllByType(ConversationRow);
    const general = rows.find((row) => row.props.conversation.id === IDS.general);
    expect(general.props.conversation.mute).toBeDefined();
    expect(general.findAllByType(Icon).map((node) => node.props.name)).toContain("bell-off");
  });
});
