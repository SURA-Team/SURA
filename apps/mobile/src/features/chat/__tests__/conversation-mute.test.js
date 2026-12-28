// Silenciar conversa (SPEC-028, T019; cenários 3.1, 3.5, 3.6 e 3.7; CHAT 28.05
// a 28.07). Duas partes:
// - o mock de cliente (T002): `muteConversation` e `unmuteConversation`, com o
//   prazo pelo relógio do mock, a substituição, o vencimento, a recusa de quem
//   não participa e o aviso só aos aparelhos da própria pessoa;
// - o hook `useConversationMute`, com dependências falsas: silenciar, tirar o
//   silêncio, a mudança vinda do evento e o fim do prazo.
//
// - as telas (T021): a folha "Silenciar conversa" (CHAT 28.05), o aviso de
//   sucesso (CHAT 28.06), a faixa "Silenciada até …" com "Ativar avisos", o
//   sino cortado e o subtítulo do cabeçalho (CHAT 28.07) e a entrada no menu.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), setParams: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));
jest.mock("react-native-safe-area-context", () => ({
  ...jest.requireActual("react-native-safe-area-context"),
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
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
const { CHAT_ERROR_CODES, MUTE_DURATION, REALTIME_EVENT } = require("@/services/chat/chat-types");
const { ApiRequestError } = require("@/services/http/errors");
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

// --- Telas (T021) ---------------------------------------------------------------

const { Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const ConversationHeader = require("@/features/chat/components/ConversationHeader").default;
const MuteDurationSheet = require("@/features/chat/components/MuteDurationSheet").default;
const MutedBanner = require("@/features/chat/components/MutedBanner").default;
const {
  formatMuteUntil,
  muteSubtitleOf,
  muteSuccessOf,
  mutedBannerTextOf,
} = require("@/features/chat/mute-presentation");

const textsIn = (node) =>
  node.findAllByType(Text).map((item) => [item.props.children].flat().join(""));
const pressable = (root, props) =>
  root.findAllByProps(props).find((node) => typeof node.props.onPress === "function");

describe("textos do silêncio (CHAT 28.06 e 28.07)", () => {
  const now = new Date(2026, 11, 18, 10, 31);
  const at = (day, hour, minute) => new Date(2026, 11, day, hour, minute).toISOString();
  const eightHours = { duration: MUTE_DURATION.EIGHT_HOURS, until: at(18, 18, 31) };
  const group = { id: "g", type: "group", name: "Recepção — Turno da noite" };

  test("o prazo: hoje, amanhã ou a data", () => {
    expect(formatMuteUntil(at(18, 18, 31), now)).toBe("hoje, 18:31");
    expect(formatMuteUntil(at(19, 2, 5), now)).toBe("amanhã, 02:05");
    expect(formatMuteUntil(at(25, 10, 31), now)).toBe("25/12, 10:31");
  });

  test("subtítulo do cabeçalho: \"Grupo · Silenciada até hoje, 18:31\"", () => {
    expect(muteSubtitleOf(group, eightHours, now)).toBe("Grupo · Silenciada até hoje, 18:31");
    expect(muteSubtitleOf(group, { duration: MUTE_DURATION.ALWAYS }, now)).toBe("Grupo · Silenciada");
    expect(muteSubtitleOf(group, null, now)).toBeNull();
  });

  test("faixa da conversa silenciada", () => {
    expect(mutedBannerTextOf(eightHours, now)).toBe(
      "Silenciada até hoje, 18:31. Você ainda é avisado quando alguém mencionar você.",
    );
  });

  test("aviso de sucesso: \"Conversa silenciada por 8 horas, até 18:31.\"", () => {
    expect(muteSuccessOf(eightHours, now)).toBe("Conversa silenciada por 8 horas, até 18:31.");
    expect(
      muteSuccessOf({ duration: MUTE_DURATION.ONE_WEEK, until: at(25, 10, 31) }, now),
    ).toBe("Conversa silenciada por 1 semana, até 25/12, 10:31.");
    expect(muteSuccessOf({ duration: MUTE_DURATION.ALWAYS }, now)).toBe("Conversa silenciada.");
  });
});

describe("folha \"Silenciar conversa\" (CHAT 28.05)", () => {
  let tree;

  afterEach(() => {
    act(() => tree?.unmount());
    tree = null;
  });

  function render(props) {
    act(() => {
      tree = create(<MuteDurationSheet onClose={jest.fn()} onConfirm={jest.fn(async () => {})} visible {...props} />);
    });
  }

  const option = (label) => pressable(tree.root, { accessibilityRole: "radio", accessibilityLabel: label });

  test("título, explicação e os três períodos, com 8 horas marcado", () => {
    render();

    const texts = textsIn(tree.root);
    expect(texts).toContain("Silenciar conversa");
    expect(texts).toContain(
      "Você não recebe notificação de mensagens comuns. Você ainda é avisado quando alguém mencionar você ou usar @todos.",
    );
    expect(texts).toEqual(expect.arrayContaining(["Por 8 horas", "Por 1 semana", "Sempre", "Até você ativar os avisos de novo"]));
    expect(option("Por 8 horas").props.accessibilityState.checked).toBe(true);
    expect(option("Por 1 semana").props.accessibilityState.checked).toBe(false);
  });

  test("\"Silenciar\" confirma o período escolhido (cenário 3.1)", async () => {
    const onConfirm = jest.fn(async () => {});
    render({ onConfirm });

    act(() => option("Por 1 semana").props.onPress());
    await act(async () => {
      pressable(tree.root, { accessibilityLabel: "Silenciar" }).props.onPress();
    });

    expect(onConfirm).toHaveBeenCalledWith(MUTE_DURATION.ONE_WEEK);
  });

  test("\"Cancelar\" fecha sem silenciar", () => {
    const onClose = jest.fn();
    const onConfirm = jest.fn();
    render({ onClose, onConfirm });

    act(() => pressable(tree.root, { accessibilityLabel: "Cancelar" }).props.onPress());

    expect(onClose).toHaveBeenCalled();
    expect(onConfirm).not.toHaveBeenCalled();
  });
});

describe("faixa e cabeçalho da conversa silenciada (CHAT 28.07)", () => {
  let tree;

  afterEach(() => {
    act(() => tree?.unmount());
    tree = null;
  });

  test("a faixa mostra o prazo e \"Ativar avisos\" (cenário 3.6)", () => {
    const onActivate = jest.fn();
    act(() => {
      tree = create(<MutedBanner onActivate={onActivate} text="Silenciada até hoje, 18:31. Você ainda é avisado quando alguém mencionar você." />);
    });

    expect(textsIn(tree.root)).toContain(
      "Silenciada até hoje, 18:31. Você ainda é avisado quando alguém mencionar você.",
    );
    expect(tree.root.findAllByType(Icon).map((node) => node.props.name)).toContain("bell-off");
    act(() => pressable(tree.root, { accessibilityLabel: "Ativar avisos" }).props.onPress());
    expect(onActivate).toHaveBeenCalled();
  });

  test("o cabeçalho leva o sino cortado ao lado do nome", () => {
    act(() => {
      tree = create(
        <ConversationHeader conversation={{ id: "g", type: "group", name: "Recepção" }} muted onBack={jest.fn()} />,
      );
    });

    expect(tree.root.findAllByProps({ accessibilityLabel: "Silenciada" }).length).toBeGreaterThan(0);
  });
});

describe("tela da conversa: silenciar pelo menu e ativar avisos", () => {
  const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
  let tree;

  beforeEach(() => chatMock.resetChatMock());

  afterEach(() => {
    act(() => tree?.unmount());
    tree = null;
  });

  async function settle() {
    for (let round = 0; round < 4; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function renderScreen(Screen, conversationId, user = ADMIN_USER) {
    mockSession.user = user;
    mockParams.id = conversationId;
    await act(async () => {
      tree = create(<Screen />);
    });
    await settle();
  }

  const renderConversation = (conversationId, user) =>
    renderScreen(require("../../../app/chat/[id]/index").default, conversationId, user);
  const renderDetails = (conversationId, user) =>
    renderScreen(require("../../../app/chat/[id]/details").default, conversationId, user);

  const texts = () => textsIn(tree.root);
  const press = async (props) => {
    await act(async () => {
      tree.root.findAllByProps(props).find((node) => typeof node.props.onPress === "function").props.onPress();
    });
    await settle();
  };

  test("silenciar por 8 horas mostra o sucesso, a faixa e o subtítulo; \"Ativar avisos\" tira (cenários 3.1 e 3.6)", async () => {
    await renderConversation(IDS.group);

    await press({ accessibilityLabel: "Mais opções" });
    await press({ accessibilityLabel: "Silenciar conversa", accessibilityRole: "menuitem" });
    expect(tree.root.findByType(MuteDurationSheet).props.visible).toBe(true);

    await press({ accessibilityLabel: "Silenciar" });

    expect(tree.root.findByType(MuteDurationSheet).props.visible).toBe(false);
    expect(texts().some((text) => /^Conversa silenciada por 8 horas, até .+\.$/.test(text))).toBe(true);
    expect(texts().some((text) => /^Silenciada até .+\. Você ainda é avisado quando alguém mencionar você\.$/.test(text))).toBe(true);
    expect(tree.root.findByType(ConversationHeader).props.muted).toBe(true);
    expect(tree.root.findByType(ConversationHeader).props.subtitle).toMatch(/· Silenciada até /);
    expect((await chatService.getConversation(IDS.group, { roles: ADMIN_USER.roles, userId: ADMIN_USER.id })).mute).toMatchObject({
      duration: MUTE_DURATION.EIGHT_HOURS,
    });

    await press({ accessibilityLabel: "Ativar avisos" });

    expect(tree.root.findAllByType(MutedBanner)).toHaveLength(0);
    expect(tree.root.findByType(ConversationHeader).props.muted).toBe(false);
    expect(texts()).toContain("Avisos ativados.");
  });

  test("com a conversa silenciada, o menu oferece \"Ativar avisos\"", async () => {
    await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, { roles: ADMIN_USER.roles, userId: ADMIN_USER.id });
    await renderConversation(IDS.group);

    await press({ accessibilityLabel: "Mais opções" });
    await press({ accessibilityLabel: "Ativar avisos", accessibilityRole: "menuitem" });

    expect(tree.root.findAllByType(MutedBanner)).toHaveLength(0);
    expect(texts()).toContain("Avisos ativados.");
  });

  test("a conversa 1 pra 1 também tem o menu com \"Silenciar conversa\"", async () => {
    await renderConversation(IDS.direct);

    await press({ accessibilityLabel: "Mais opções" });

    expect(
      tree.root.findAllByProps({ accessibilityLabel: "Silenciar conversa", accessibilityRole: "menuitem" }).length,
    ).toBeGreaterThan(0);
  });

  // AJUSTE-006 (CHAT 22.11 a 22.14): "Silenciar" no detalhe.
  const quickAction = (label) =>
    tree.root.findAll(
      (node) =>
        node.props.accessibilityRole === "button" &&
        typeof node.props.onPress === "function" &&
        node.props.accessibilityHint &&
        textsIn(node).includes(label),
    )[0];
  const pressQuickAction = async (label) => {
    await act(async () => quickAction(label).props.onPress());
    await settle();
  };
  const muteOf = async (id) =>
    (await chatService.getConversation(id, { roles: ADMIN_USER.roles, userId: ADMIN_USER.id })).mute;

  test.each([
    ["grupo", IDS.group],
    ["canal manual", IDS.manualChannel],
  ])("nos detalhes do %s, \"Silenciar\" abre a folha, silencia, e \"Ativar avisos\" desfaz", async (_, id) => {
    await renderDetails(id);

    await pressQuickAction("Silenciar");
    expect(tree.root.findByType(MuteDurationSheet).props.visible).toBe(true);
    expect(await muteOf(id)).toBeUndefined();

    await press({ accessibilityLabel: "Silenciar" });
    expect(tree.root.findByType(MuteDurationSheet).props.visible).toBe(false);
    expect(await muteOf(id)).toMatchObject({ duration: MUTE_DURATION.EIGHT_HOURS });
    expect(texts().some((text) => /^Conversa silenciada por 8 horas, até .+\.$/.test(text))).toBe(true);
    expect(quickAction("Silenciar")).toBeUndefined();

    await pressQuickAction("Ativar avisos");
    expect(await muteOf(id)).toBeUndefined();
    expect(texts()).toContain("Avisos ativados.");
    expect(quickAction("Silenciar")).toBeDefined();
  });

  test("se ativar os avisos falhar, a ação continua nos detalhes para repetir", async () => {
    await chatService.muteConversation(IDS.group, { duration: MUTE_DURATION.ALWAYS }, { roles: ADMIN_USER.roles, userId: ADMIN_USER.id });
    await renderDetails(IDS.group);
    const unmute = jest.spyOn(chatService, "unmuteConversation").mockRejectedValueOnce(new Error("falha"));

    await pressQuickAction("Ativar avisos");
    unmute.mockRestore();

    expect(texts()).not.toContain("Avisos ativados.");
    expect(texts()).toContain("Não foi possível ativar os avisos");
    expect(quickAction("Ativar avisos").props.disabled).toBe(false);
    expect(await muteOf(IDS.group)).toMatchObject({ duration: MUTE_DURATION.ALWAYS });
  });

  test("se silenciar falhar nos detalhes, a folha fecha e o aviso aparece", async () => {
    await renderDetails(IDS.group);
    const mute = jest.spyOn(chatService, "muteConversation");
    mute.mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await pressQuickAction("Silenciar");
    await press({ accessibilityLabel: "Silenciar" });

    expect(tree.root.findByType(MuteDurationSheet).props.visible).toBe(false);
    expect(texts()).toContain("Sem conexão");
    expect(await muteOf(IDS.group)).toBeUndefined();

    // Na nova tentativa, o aviso sai.
    await pressQuickAction("Silenciar");
    await press({ accessibilityLabel: "Silenciar" });
    mute.mockRestore();

    expect(texts()).not.toContain("Sem conexão");
    expect(await muteOf(IDS.group)).toMatchObject({ duration: MUTE_DURATION.EIGHT_HOURS });
  });

  test("quem não participa mais busca na conversa e nos detalhes, mas não silencia", async () => {
    const account = MOCK_ACCOUNTS.find((item) => item.email === "gestor-setor@sura.test");
    const former = { id: account.id, roles: [...account.roles] };

    await renderConversation(IDS.formerLeftGroup, former);
    expect(tree.root.findByType(ConversationHeader).props.onSearch).toBeDefined();
    expect(tree.root.findByType(ConversationHeader).props.onOpenMenu).toBeUndefined();
    act(() => tree.unmount());

    await renderDetails(IDS.formerLeftGroup, former);

    expect(quickAction("Buscar")).toBeDefined();
    expect(quickAction("Silenciar")).toBeUndefined();
  });

  test("no canal automático, o resumo não traz as ações (CHAT 22.14)", async () => {
    await renderDetails(IDS.general);

    expect(texts()).toContain("Detalhes do canal");
    expect(quickAction("Silenciar")).toBeUndefined();
    expect(quickAction("Buscar")).toBeUndefined();
  });
});
