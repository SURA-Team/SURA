// Silenciar conversa (SPEC-028, T019; cenários 3.1, 3.5, 3.6 e 3.7; CHAT 28.05
// a 28.07). Duas partes:
// - o mock de cliente (T002): `muteConversation` e `unmuteConversation`, com o
//   prazo pelo relógio do mock, a substituição, o vencimento, a recusa de quem
//   não participa e o aviso só aos aparelhos da própria pessoa;
// - o hook `useConversationMute`, com dependências falsas: silenciar, tirar o
//   silêncio, a mudança vinda do evento e o fim do prazo.
//
// A folha, o sucesso, a faixa e a entrada no menu esperam a conferência dos
// frames no Figma (T021).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const chatService = require("@/services/chat/chat-service");
const chatMock = require("@/services/chat/chat-service.mock");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { CHAT_ERROR_CODES, MUTE_DURATION, REALTIME_EVENT } = require("@/services/chat/chat-types");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const useConversationMute = require("@/features/chat/useConversationMute").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };
const HOUR_MS = 60 * 60 * 1000;
const NOW = Date.parse("2026-12-18T12:00:00.000Z");

function notificationEvents(publish) {
  return publish.mock.calls
    .map(([userIds, event]) => [userIds, typeof event === "function" ? event(userIds[0]) : event])
    .filter(([, payload]) => payload?.type === REALTIME_EVENT.NOTIFICATION_STATE_UPDATED);
}

describe("mock de cliente: silêncio (T002)", () => {
  let publish;

  beforeEach(() => {
    jest.useFakeTimers({ now: NOW, doNotFake: ["nextTick", "setImmediate", "queueMicrotask"] });
    chatMock.resetChatMock();
    publish = jest.spyOn(realtimeMock, "publishMockRealtimeEvent");
  });

  afterEach(() => {
    publish.mockRestore();
    jest.useRealTimers();
  });

  test.each([
    [MUTE_DURATION.EIGHT_HOURS, 8 * HOUR_MS],
    [MUTE_DURATION.ONE_WEEK, 7 * 24 * HOUR_MS],
  ])("silenciar por %s devolve o fim do prazo (cenário 3.1)", async (duration, ms) => {
    const mute = await chatService.muteConversation(IDS.group, { duration }, ADMIN);

    expect(mute).toEqual({ duration, until: new Date(NOW + ms).toISOString() });
    expect((await chatService.getConversation(IDS.group, ADMIN)).mute).toEqual(mute);
  });

  test("silenciar sempre não tem fim (cenário 3.1)", async () => {
    const mute = await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, ADMIN);

    expect(mute).toEqual({ duration: MUTE_DURATION.ALWAYS });
  });

  test("silenciar de novo substitui o silêncio anterior", async () => {
    await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, ADMIN);
    const mute = await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.EIGHT_HOURS }, ADMIN);

    expect((await chatService.getConversation(IDS.group, ADMIN)).mute).toEqual(mute);
  });

  test("o silêncio vencido não aparece (cenário 3.5)", async () => {
    await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.EIGHT_HOURS }, ADMIN);
    jest.setSystemTime(NOW + 8 * HOUR_MS);

    expect((await chatService.getConversation(IDS.group, ADMIN)).mute).toBeUndefined();
  });

  test("tirar o silêncio volta a conversa ao normal; sem silêncio, nada muda (cenário 3.6)", async () => {
    await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, ADMIN);

    await expect(chatService.unmuteConversation(IDS.group, ADMIN)).resolves.toBeNull();
    expect((await chatService.getConversation(IDS.group, ADMIN)).mute).toBeUndefined();
    await expect(chatService.unmuteConversation(IDS.group, ADMIN)).resolves.toBeNull();
  });

  test("período inválido é HTTP 400", async () => {
    await expect(
      chatService.muteConversation(IDS.group, { duration: "oneDay" }, ADMIN),
    ).rejects.toMatchObject({ status: 400 });
  });

  test("quem não participa recebe HTTP 404 `CONVERSATION_NOT_FOUND`", async () => {
    const outsider = { roles: ["employee"], userId: "user-que-nao-existe" };

    await expect(
      chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, outsider),
    ).rejects.toMatchObject({ status: 404, code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND });
    await expect(chatService.unmuteConversation(IDS.group, outsider)).rejects.toMatchObject({
      status: 404,
      code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
    });
  });

  test("silenciar e tirar o silêncio avisam só os aparelhos da pessoa (cenário 3.7)", async () => {
    const mute = await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, ADMIN);
    await chatService.unmuteConversation(IDS.group, ADMIN);

    const events = notificationEvents(publish);
    expect(events).toHaveLength(2);
    expect(events.map(([userIds]) => userIds)).toEqual([[ADMIN.userId], [ADMIN.userId]]);
    expect(events[0][1].data).toMatchObject({ conversationId: IDS.group, mute });
    expect(events[1][1].data).not.toHaveProperty("mute");
    expect(events[1][1].data).toEqual(
      expect.objectContaining({ conversationId: IDS.group, unreadCount: expect.any(Number) }),
    );
  });
});

describe("useConversationMute", () => {
  let deps;
  let events;
  let latest;
  let renderer;
  let clock;
  let timers;

  const CONVERSATION_ID = "c1";
  const event = (data) => ({
    type: REALTIME_EVENT.NOTIFICATION_STATE_UPDATED,
    data: { conversationId: CONVERSATION_ID, unreadCount: 0, lastReadSeq: 3, unreadTotal: 0, ...data },
  });

  function Probe({ conversation }) {
    latest = useConversationMute(CONVERSATION_ID, ADMIN, { conversation, deps });
    return null;
  }

  async function mount(conversation = { id: CONVERSATION_ID }) {
    await act(async () => {
      renderer = create(<Probe conversation={conversation} />);
    });
  }

  function emit(payload) {
    act(() => {
      for (const listener of [...events]) listener(payload);
    });
  }

  beforeEach(() => {
    events = new Set();
    clock = NOW;
    timers = [];
    deps = {
      muteConversation: jest.fn(async (id, { duration }) =>
        duration === MUTE_DURATION.ALWAYS
          ? { duration }
          : { duration, until: new Date(clock + 8 * HOUR_MS).toISOString() },
      ),
      unmuteConversation: jest.fn(async () => null),
      subscribeEvents: jest.fn((listener) => {
        events.add(listener);
        return () => events.delete(listener);
      }),
      now: () => clock,
      setTimer: jest.fn((callback, delay) => {
        const timer = { callback, delay };
        timers.push(timer);
        return timer;
      }),
      clearTimer: jest.fn((timer) => {
        timers = timers.filter((item) => item !== timer);
      }),
    };
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
  });

  test("sem silêncio na conversa, começa sem silêncio", async () => {
    await mount();

    expect(latest.mute).toBeNull();
    expect(latest.isMuted).toBe(false);
  });

  test("o silêncio vem da conversa (CHAT 28.07)", async () => {
    await mount({ id: CONVERSATION_ID, mute: { duration: MUTE_DURATION.ALWAYS } });

    expect(latest.isMuted).toBe(true);
    expect(latest.mute).toEqual({ duration: MUTE_DURATION.ALWAYS });
  });

  test("silenciar chama o serviço e guarda o prazo devolvido (cenário 3.1)", async () => {
    await mount();

    let result;
    await act(async () => {
      result = await latest.muteFor(MUTE_DURATION.EIGHT_HOURS);
    });

    expect(deps.muteConversation).toHaveBeenCalledWith(
      CONVERSATION_ID,
      { duration: MUTE_DURATION.EIGHT_HOURS },
      ADMIN,
    );
    expect(result).toEqual({ duration: MUTE_DURATION.EIGHT_HOURS, until: new Date(NOW + 8 * HOUR_MS).toISOString() });
    expect(latest.mute).toEqual(result);
  });

  test("a recusa volta a quem chamou, e o estado não muda", async () => {
    deps.muteConversation.mockRejectedValueOnce(Object.assign(new Error("x"), { status: 404 }));
    await mount();

    await act(async () => {
      await expect(latest.muteFor(MUTE_DURATION.ALWAYS)).rejects.toMatchObject({ status: 404 });
    });
    expect(latest.isMuted).toBe(false);
  });

  test("\"Ativar avisos\" tira o silêncio (cenário 3.6)", async () => {
    await mount({ id: CONVERSATION_ID, mute: { duration: MUTE_DURATION.ALWAYS } });

    await act(async () => {
      await latest.unmute();
    });

    expect(deps.unmuteConversation).toHaveBeenCalledWith(CONVERSATION_ID, ADMIN);
    expect(latest.isMuted).toBe(false);
  });

  test("o evento de outro aparelho silencia e tira o silêncio (cenário 3.7)", async () => {
    await mount();

    emit(event({ mute: { duration: MUTE_DURATION.ALWAYS } }));
    expect(latest.isMuted).toBe(true);

    emit(event({}));
    expect(latest.isMuted).toBe(false);
  });

  test("o evento de outra conversa não muda nada", async () => {
    await mount();

    emit({ ...event({ mute: { duration: MUTE_DURATION.ALWAYS } }), data: { conversationId: "c2", mute: { duration: MUTE_DURATION.ALWAYS } } });

    expect(latest.isMuted).toBe(false);
  });

  test("no fim do prazo, a conversa volta sem silêncio (cenário 3.5)", async () => {
    await mount({
      id: CONVERSATION_ID,
      mute: { duration: MUTE_DURATION.EIGHT_HOURS, until: new Date(NOW + HOUR_MS).toISOString() },
    });

    expect(latest.isMuted).toBe(true);
    const timer = timers[timers.length - 1];
    expect(timer.delay).toBe(HOUR_MS);

    clock = NOW + HOUR_MS;
    act(() => timer.callback());

    expect(latest.isMuted).toBe(false);
  });

  test("a conversa buscada de novo troca o silêncio", async () => {
    await mount({ id: CONVERSATION_ID, mute: { duration: MUTE_DURATION.ALWAYS } });

    await act(async () => {
      renderer.update(<Probe conversation={{ id: CONVERSATION_ID }} />);
    });

    expect(latest.isMuted).toBe(false);
  });

  test("sair cancela a assinatura e o temporizador", async () => {
    await mount({
      id: CONVERSATION_ID,
      mute: { duration: MUTE_DURATION.EIGHT_HOURS, until: new Date(NOW + HOUR_MS).toISOString() },
    });

    act(() => renderer.unmount());
    renderer = null;

    expect(events.size).toBe(0);
    expect(timers).toHaveLength(0);
  });
});
