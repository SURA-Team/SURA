// Telas das mensagens fixadas (SPEC-034, T031) sobre o mock de cliente e o mock
// da conexão em tempo real: "Fixar no topo" só com `canPinMessages`, com a
// nota do CHAT 34.02 (cenário 1.3); escolha do tempo (CHAT 34.03, cenário
// 1.8); aviso do limite com "Ver mensagens fixadas" (CHAT 34.04, cenário
// 1.7); faixa "Fixada · 1 de 3" (CHAT 34.05, cenários 1.1, 1.2 e 1.6); lista
// com "Desafixar" (CHAT 34.06, cenário 1.5); o evento troca a lista; textos
// do vazio por tipo (CHAT 34.07, cenário 1.9). A saída da fixada em
// `expiresAt` e o descarte de respostas velhas ficam em
// `use-pinned-messages.test.js`; o rótulo do prazo, em
// `saved-messages-model.test.js`. O salto até a mensagem pela faixa e pela
// lista, com o `aroundSeq` da SPEC-026, e a mensagem que não vem na janela
// ficam no bloco "salto até a fixada" (T036; cenário 1.4, SC-001).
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
      dismissTo: jest.fn(),
      setParams: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Modal, Text } = require("react-native");
const { router } = require("expo-router");
const { SAVED_ACTION_FAILURES } = require("@/features/chat/components/MessageActions/saved-sections");
const { colors } = require("@/theme");
const AppModal = require("@/components/ui/AppModal").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const PinDurationSheet = require("@/features/chat/components/PinDurationSheet").default;
const PinnedBanner = require("@/features/chat/components/PinnedBanner").default;
const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");
const chatService = require("@/services/chat/chat-service");
const saved = require("@/services/chat/saved-messages-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const PinnedMessagesScreen = require("../../../app/chat/[id]/pinned").default;

const { PIN_DURATION } = saved;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
// Dono do grupo "Turno da noite" e do canal manual, no mock.
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Carlos: participante comum do grupo e colega da conversa 1 pra 1.
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });

const contextOf = (user) => ({ roles: user.roles, userId: user.id });

let renderer;

async function settle() {
  for (let round = 0; round < 4; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(Screen, user, conversationId) {
  mockSession.user = user;
  mockParams.id = conversationId;
  realtimeClient.start(contextOf(user));
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await settle();
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const pressableByLabel = (label) =>
  renderer.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
const pressablesByLabel = (label) =>
  renderer.root.findAll((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
const actions = () => renderer.root.findByType(MessageActions);
const banner = () => renderer.root.findByType(PinnedBanner);
const durationSheet = () => renderer.root.findByType(PinDurationSheet);
const modalTitled = (title) => renderer.root.findAllByType(AppModal).find((modal) => modal.props.title === title);
const bubbleOf = (messageId) =>
  renderer.root
    .findAllByType(MessageBubble)
    .find((bubble) => bubble.props.message.id === messageId && bubble.props.onLongPress);

async function messageIdsOf(conversationId, user) {
  const page = await chatService.listConversationMessages(conversationId, {}, contextOf(user));

  return page.items.map((message) => message.id);
}

async function openActions(messageId) {
  await act(async () => bubbleOf(messageId).props.onLongPress());
}

async function press(label) {
  await act(async () => {
    await pressableByLabel(label).props.onPress();
  });
  await settle();
}

beforeEach(() => {
  resetChatMock();
  resetSavedMessagesMock();
  resetUserActivity();
  markUserInteraction();
  router.push.mockClear();
  router.dismissTo.mockClear();
  router.setParams.mockClear();
  delete mockParams.open;
  delete mockParams.seq;
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
});

describe("ações da mensagem na conversa", () => {
  it("o dono do grupo fixa por 24 horas e a fixada aparece na faixa e no balão (cenários 1.1 e 1.8)", async () => {
    const [messageId] = await messageIdsOf(IDS.group, ADMIN);
    await render(ConversationScreen, ADMIN, IDS.group);
    expect(banner().props.pinnedMessages).toEqual([]);

    await openActions(messageId);
    expect(actions().props.message.id).toBe(messageId);
    expect(texts()).toEqual(expect.arrayContaining(["Fixar no topo", "Todos os participantes veem"]));

    await press("Fixar no topo");
    expect(actions().props.message).toBeNull();
    expect(durationSheet().props.visible).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Fixar por quanto tempo?",
        "A mensagem fica no topo para todos e sai sozinha ao fim do prazo. Até 3 por conversa.",
        "24 horas",
        "7 dias",
        "Sempre",
        "Até alguém desafixar",
      ]),
    );
    // O frame abre com "7 dias" marcado.
    expect(pressableByLabel("7 dias").props.accessibilityState.checked).toBe(true);

    const pinSpy = jest.spyOn(saved, "pinMessage");
    await press("24 horas");
    await press("Fixar");

    expect(pinSpy).toHaveBeenCalledWith(IDS.group, messageId, { duration: PIN_DURATION.ONE_DAY }, expect.anything());
    expect(durationSheet().props.visible).toBe(false);
    expect(texts()).toEqual(expect.arrayContaining(["Fixada · 1 de 1"]));
    expect(bubbleOf(messageId).props.isPinned).toBe(true);
  });

  it("na fixada, o menu oferece Desafixar, que tira a fixada do topo (cenário 1.5)", async () => {
    const [messageId] = await messageIdsOf(IDS.group, ADMIN);
    await saved.pinMessage(IDS.group, messageId, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    await render(ConversationScreen, ADMIN, IDS.group);
    expect(banner().props.pinnedMessages).toHaveLength(1);

    await openActions(messageId);
    expect(pressablesByLabel("Fixar no topo")).toHaveLength(0);
    expect(pressableByLabel("Desafixar").props.accessibilityHint).toBe("Sai do topo para todos");
    expect(texts()).toContain("Sai do topo para todos");
    await press("Desafixar");

    expect(banner().props.pinnedMessages).toEqual([]);
    expect(texts()).not.toContain("Fixada · 1 de 1");
  });

  it("o participante comum do grupo não tem Fixar no topo; a seção traz a nota (cenário 1.3)", async () => {
    const [messageId] = await messageIdsOf(IDS.group, CARLOS);
    await render(ConversationScreen, CARLOS, IDS.group);

    await openActions(messageId);
    // A seção desta spec, depois de "Responder" da SPEC-030 (CHAT 30.01).
    const section = actions().props.sections.find((item) => item.id === "saved");

    expect(section.items.map((item) => item.id)).toEqual(["favorite", "categorize"]);
    expect(section.note).toBe("Só o dono do grupo fixa mensagens. Nos canais, quem gerencia o canal.");
    expect(pressablesByLabel("Fixar no topo")).toHaveLength(0);
    // Com "Favoritar" (história 2), o menu abre e mostra a nota (CHAT 34.02).
    expect(actions().findByType(Modal).props.visible).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining(["Favoritar", "Só o dono do grupo fixa mensagens. Nos canais, quem gerencia o canal."]),
    );
  });

  it("no canal, quem não gerencia vê a nota; na conversa 1 pra 1, nunca (CHAT 34.02, cenário 1.3)", async () => {
    const manager = MOCK_ACCOUNTS.find((account) => account.email === "gestor@sura.test");
    const MANAGER = Object.freeze({ id: manager.id, roles: [...manager.roles] });
    const channel = await chatService.getConversation(IDS.manualChannel, contextOf(MANAGER));
    expect(channel.viewer.canPinMessages).toBe(false);
    const [channelMessage] = await messageIdsOf(IDS.manualChannel, MANAGER);
    await render(ConversationScreen, MANAGER, IDS.manualChannel);

    await openActions(channelMessage);
    expect(actions().findByType(Modal).props.visible).toBe(true);
    expect(texts()).toContain("Só o dono do grupo fixa mensagens. Nos canais, quem gerencia o canal.");
    act(() => renderer.unmount());
    realtimeClient.stop();

    // 1 pra 1 com o colega inativo: ninguém fixa, e a nota não se aplica.
    const direct = await chatService.getConversation(IDS.directInactive, contextOf(ADMIN));
    expect(direct.viewer.canPinMessages).toBe(false);
    const [directMessage] = await messageIdsOf(IDS.directInactive, ADMIN);
    await render(ConversationScreen, ADMIN, IDS.directInactive);

    await openActions(directMessage);
    // A seção desta spec, depois de "Responder" da SPEC-030 (CHAT 30.01).
    const section = actions().props.sections.find((item) => item.id === "saved");
    expect(section.items.map((item) => item.id)).toEqual(["favorite", "categorize"]);
    expect(section.note).toBeUndefined();
    expect(actions().findByType(Modal).props.visible).toBe(true);
  });

  it("na conversa 1 pra 1, qualquer um dos dois fixa (cenário 1.6)", async () => {
    const [messageId] = await messageIdsOf(IDS.direct, CARLOS);
    await render(ConversationScreen, CARLOS, IDS.direct);

    await openActions(messageId);
    await press("Fixar no topo");
    await press("Fixar");

    expect(banner().props.pinnedMessages.map((item) => item.message.id)).toEqual([messageId]);
  });

  it("a quarta fixada abre o aviso do limite, com Ver mensagens fixadas (cenário 1.7)", async () => {
    await chatService.sendMessage(IDS.group, { body: "Quarta mensagem", clientMessageId: "4d1c2b7e-0000-4000-8000-000000000004" }, contextOf(ADMIN));
    const ids = await messageIdsOf(IDS.group, ADMIN);
    for (const id of ids.slice(0, 3)) {
      await saved.pinMessage(IDS.group, id, { duration: PIN_DURATION.SEVEN_DAYS }, contextOf(ADMIN));
    }
    await render(ConversationScreen, ADMIN, IDS.group);
    expect(texts()).toEqual(expect.arrayContaining(["Fixada · 1 de 3"]));

    await openActions(ids[3]);
    await press("Fixar no topo");
    await press("Fixar");

    const limit = modalTitled("Já há 3 mensagens fixadas");
    expect(limit.props.visible).toBe(true);
    expect(limit.props.description).toBe("Desafixe uma delas para fixar esta mensagem.");
    // O círculo de fundo atrás do ícone, como no frame (DEC-078 q7; 031-11).
    expect(limit.props.iconBackgroundColor).toBe(colors.palette.yellow[50]);
    expect(renderer.root.findAll((node) => node.props.testID === "app-modal-icon-circle").length).toBeGreaterThan(0);
    expect(durationSheet().props.visible).toBe(false);

    await press("Ver mensagens fixadas");
    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/pinned`);
  });

  it("a falha ao fixar e ao desafixar avisa com os textos da UX/UI (034-1)", async () => {
    const [first, second] = await messageIdsOf(IDS.group, ADMIN);
    await saved.pinMessage(IDS.group, first, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    jest.spyOn(saved, "pinMessage").mockRejectedValue(Object.assign(new Error("falha"), { status: 0 }));
    jest.spyOn(saved, "unpinMessage").mockRejectedValue(Object.assign(new Error("falha"), { status: 0 }));
    await render(ConversationScreen, ADMIN, IDS.group);

    await openActions(second);
    await press("Fixar no topo");
    await press("Fixar");
    const pinFailure = modalTitled(SAVED_ACTION_FAILURES.pin.title);
    expect(pinFailure.props.title).toBe("Não deu para fixar. Confira a internet e tente de novo.");
    expect(pinFailure.props.visible).toBe(true);
    expect(pinFailure.props.description).toBeUndefined();
    await act(async () => pinFailure.props.onRequestClose());

    await openActions(first);
    await press("Desafixar");
    expect(modalTitled("Não deu para desafixar. Confira a internet e tente de novo.").props.visible).toBe(true);
    jest.restoreAllMocks();
  });

  it("a fixada por outra pessoa chega pelo evento e troca a faixa (cenário 1.1)", async () => {
    const [messageId] = await messageIdsOf(IDS.direct, ADMIN);
    await render(ConversationScreen, ADMIN, IDS.direct);

    await act(async () => {
      await saved.pinMessage(IDS.direct, messageId, { duration: PIN_DURATION.ALWAYS }, contextOf(CARLOS));
    });
    await settle();

    expect(texts()).toEqual(expect.arrayContaining(["Fixada · 1 de 1"]));
  });

  it("a seta da faixa abre a lista de fixadas", async () => {
    const [messageId] = await messageIdsOf(IDS.group, ADMIN);
    await saved.pinMessage(IDS.group, messageId, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    await render(ConversationScreen, ADMIN, IDS.group);

    await act(async () => banner().findByProps({ accessibilityHint: "Abre as mensagens fixadas" }).props.onPress());

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/pinned`);
  });
});

// SPEC-034 (T069) com a SPEC-031: `message.updated` troca a fixada pelo `id`,
// e a mensagem da conversa mantém o `viewerMarks` que o aparelho já conhecia.
describe("mensagem fixada editada ou excluída", () => {
  async function sendAsAdmin(body) {
    return chatService.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000340", body },
      contextOf(ADMIN),
    );
  }

  it("um menu só: as ações desta spec, as da SPEC-031 e a da SPEC-025 na mesma folha (T070)", async () => {
    const sent = await sendAsAdmin("Mensagem recente do dono");
    await render(ConversationScreen, ADMIN, IDS.group);

    await openActions(sent.id);

    // No grupo, a seção das informações (SPEC-025, T047) vem depois da SPEC-031;
    // "Responder" (SPEC-030, CHAT 30.01) fica no alto.
    expect(actions().props.sections.map((section) => section.id)).toEqual([
      "reply",
      "saved",
      "change",
      "message-info",
    ]);
    expect(texts()).toEqual(
      expect.arrayContaining(["Fixar no topo", "Favoritar", "Categorizar", "Editar", "Excluir"]),
    );
  });

  it("a editada continua fixada e favorita, com o texto novo", async () => {
    const sent = await sendAsAdmin("Check-in às 14h");
    await saved.pinMessage(IDS.group, sent.id, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    await saved.favoriteMessage(IDS.group, sent.id, contextOf(ADMIN));
    await render(ConversationScreen, ADMIN, IDS.group);
    expect(bubbleOf(sent.id).props.message.viewerMarks.favorite).toBe(true);

    await act(async () => {
      await chatService.editMessage(IDS.group, sent.id, { body: "Check-in às 15h" }, contextOf(ADMIN));
    });
    await settle();

    const [pinnedItem] = banner().props.pinnedMessages;
    expect(pinnedItem.message.id).toBe(sent.id);
    expect(pinnedItem.message.body).toBe("Check-in às 15h");
    expect(bubbleOf(sent.id).props.isPinned).toBe(true);
    expect(bubbleOf(sent.id).props.message.body).toBe("Check-in às 15h");
    expect(bubbleOf(sent.id).props.message.viewerMarks.favorite).toBe(true);
  });

  it("a excluída sai do topo (T068)", async () => {
    const sent = await sendAsAdmin("Aviso que vai sair");
    await saved.pinMessage(IDS.group, sent.id, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    await render(ConversationScreen, ADMIN, IDS.group);
    expect(banner().props.pinnedMessages).toHaveLength(1);

    await act(async () => {
      await chatService.deleteMessage(IDS.group, sent.id, contextOf(ADMIN));
    });
    await settle();

    expect(banner().props.pinnedMessages).toEqual([]);
    await expect(
      saved.pinMessage(IDS.group, sent.id, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN)),
    ).rejects.toMatchObject({ status: 404, code: "MESSAGE_NOT_FOUND" });
  });
});

describe("lista de mensagens fixadas", () => {
  it("preenchida: autor, prazo, texto e Desafixar para quem pode (CHAT 34.06, cenário 1.5)", async () => {
    const [first, second] = await messageIdsOf(IDS.group, ADMIN);
    await saved.pinMessage(IDS.group, first, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    await saved.pinMessage(IDS.group, second, { duration: PIN_DURATION.SEVEN_DAYS }, contextOf(ADMIN));
    await render(PinnedMessagesScreen, ADMIN, IDS.group);

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Mensagens fixadas",
        "Turno da noite · 2 de 3",
        "Sempre",
        "Pessoal, o hóspede do 304 pediu late checkout.",
        "Pode liberar até as 14h.",
        "Toque em uma mensagem para ir até ela na conversa.",
      ]),
    );
    expect(texts().filter((text) => typeof text === "string" && text.startsWith("Até "))).toHaveLength(1);
    expect(texts().filter((text) => text === "Desafixar")).toHaveLength(2);

    await act(async () => {
      const [unpin] = renderer.root.findAll(
        (node) =>
          typeof node.props.accessibilityLabel === "string" &&
          node.props.accessibilityLabel.startsWith("Desafixar mensagem de") &&
          typeof node.props.onPress === "function",
      );
      await unpin.props.onPress();
    });
    await settle();

    expect(texts().filter((text) => text === "Desafixar")).toHaveLength(1);
    expect(texts()).toContain("Turno da noite · 1 de 3");
  });

  it("quem não pode fixar vê a lista sem Desafixar (cenário 1.3)", async () => {
    const [first] = await messageIdsOf(IDS.group, ADMIN);
    await saved.pinMessage(IDS.group, first, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));
    await render(PinnedMessagesScreen, CARLOS, IDS.group);

    expect(texts()).toContain("Pessoal, o hóspede do 304 pediu late checkout.");
    expect(texts()).not.toContain("Desafixar");
  });

  it.each([
    ["grupo", IDS.group, ADMIN, "O dono do grupo pode fixar até 3 mensagens importantes no topo da conversa."],
    ["canal", IDS.manualChannel, ADMIN, "Quem gerencia o canal pode fixar até 3 mensagens importantes no topo da conversa."],
    ["1 pra 1", IDS.direct, ADMIN, "Vocês dois podem fixar até 3 mensagens importantes no topo da conversa."],
  ])("vazia no %s: diz quem pode fixar (CHAT 34.07, cenário 1.9)", async (_type, conversationId, user, text) => {
    await render(PinnedMessagesScreen, user, conversationId);

    expect(texts()).toEqual(expect.arrayContaining(["Nenhuma mensagem fixada", text]));
    expect(texts()).not.toContain("Toque em uma mensagem para ir até ela na conversa.");
  });
});

// SPEC-034 (T036; cenário 1.4, SC-001): um toque na faixa ou na lista leva à
// mensagem, pela janela em volta dela (`aroundSeq` da SPEC-026, sem parâmetro
// novo). A mensagem que não vem na janela (fora do que a pessoa vê; SPEC-026,
// R2) fica em `target.found` falso, e a conversa abre naquele ponto.
describe("salto até a fixada", () => {
  function storeWith(listMessages) {
    return createConversationMessagesStore("conv-1", { userId: "user-1" }, {
      deps: {
        listMessages,
        markRead: jest.fn(async () => undefined),
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeInteraction: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        subscribeMessageUpdated: () => () => {},
        subscribeReceiptUpdated: () => () => {},
        getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
        hasRecentInteraction: () => true,
      },
    });
  }
  const message = (seq) => ({ id: `m${seq}`, seq, conversationId: "conv-1", body: `Mensagem ${seq}` });
  const windowOf = (seqs, more = {}) => ({ items: seqs.map(message), hasMoreBefore: false, hasMoreAfter: false, ...more });

  async function pinFirst() {
    const page = await chatService.listConversationMessages(IDS.group, {}, contextOf(ADMIN));
    const [first] = page.items;
    await saved.pinMessage(IDS.group, first.id, { duration: PIN_DURATION.ALWAYS }, contextOf(ADMIN));

    return first;
  }

  it("goToMessage carrega a janela em volta do seq e diz que a mensagem veio", async () => {
    const listMessages = jest
      .fn()
      .mockResolvedValueOnce(windowOf([90, 91, 92]))
      .mockResolvedValueOnce(windowOf([10, 11, 12], { hasMoreBefore: true, hasMoreAfter: true }));
    const store = storeWith(listMessages);
    store.start();
    await settle();
    expect(store.getSnapshot().target).toBeNull();

    store.goToMessage(11);
    await settle();

    expect(listMessages).toHaveBeenLastCalledWith("conv-1", { aroundSeq: 11 }, expect.anything());
    expect(store.getSnapshot()).toMatchObject({ target: { seq: 11, found: true }, hasMoreAfter: true });
    expect(store.getSnapshot().messages.map((item) => item.seq)).toEqual([10, 11, 12]);
    store.dispose();
  });

  it("a mensagem que não vem na janela fica com found falso; a ida ao fim limpa o salto", async () => {
    const listMessages = jest
      .fn()
      .mockResolvedValueOnce(windowOf([90, 91, 92]))
      .mockResolvedValueOnce(windowOf([12, 13], { hasMoreBefore: true, hasMoreAfter: true }))
      .mockResolvedValueOnce(windowOf([90, 91, 92]));
    const store = storeWith(listMessages);
    store.start();
    await settle();

    store.goToMessage(11);
    await settle();
    expect(store.getSnapshot().target).toEqual({ seq: 11, found: false });
    expect(store.getSnapshot().status).toBe("ready");

    store.goToEnd();
    await settle();
    expect(listMessages).toHaveBeenLastCalledWith("conv-1", {}, expect.anything());
    expect(store.getSnapshot().target).toBeNull();
    store.dispose();
  });

  it("goToMessage ignora seq inválido", async () => {
    const listMessages = jest.fn().mockResolvedValue(windowOf([1, 2]));
    const store = storeWith(listMessages);
    store.start();
    await settle();

    store.goToMessage(undefined);
    store.goToMessage(0);
    expect(listMessages).toHaveBeenCalledTimes(1);
    store.dispose();
  });

  it("tocar na faixa leva à fixada pelo aroundSeq, com a posição nela", async () => {
    const first = await pinFirst();
    await render(ConversationScreen, ADMIN, IDS.group);
    const listSpy = jest.spyOn(chatService, "listConversationMessages");

    await act(async () => banner().findByProps({ accessibilityHint: "Vai até a mensagem na conversa" }).props.onPress());
    await settle();

    expect(listSpy).toHaveBeenCalledWith(IDS.group, { aroundSeq: first.seq }, expect.anything());
    expect(renderer.root.findByType(MessageArea).props.anchorSeq).toBe(first.seq);
    expect(bubbleOf(first.id)).toBeDefined();
    expect(router.push).not.toHaveBeenCalled();
    listSpy.mockRestore();
  });

  it("tocar numa fixada da lista volta à conversa em volta dela", async () => {
    const first = await pinFirst();
    await render(PinnedMessagesScreen, ADMIN, IDS.group);

    await act(async () =>
      renderer.root
        .find((node) => node.props.accessibilityHint === "Vai até a mensagem na conversa" && node.props.onPress)
        .props.onPress(),
    );

    expect(router.dismissTo).toHaveBeenCalledWith(`/chat/${IDS.group}?open=message&seq=${first.seq}`);
  });

  it("a conversa aberta pela rota da fixada começa em volta dela, e um novo salto pela rota recarrega", async () => {
    const first = await pinFirst();
    const listSpy = jest.spyOn(chatService, "listConversationMessages");
    mockParams.open = "message";
    mockParams.seq = String(first.seq);
    await render(ConversationScreen, ADMIN, IDS.group);

    expect(listSpy).toHaveBeenCalledWith(IDS.group, { aroundSeq: first.seq }, expect.anything());
    expect(listSpy).toHaveBeenCalledTimes(1);
    expect(renderer.root.findByType(MessageArea).props.anchorSeq).toBe(first.seq);
    // A rota já usada sai, para o mesmo salto pedido de novo chegar como mudança.
    expect(router.setParams).toHaveBeenCalledWith({ open: undefined, seq: undefined });

    // A lista de fixadas volta a esta tela com outro `seq` (o mock não limpa os parâmetros).
    mockParams.seq = "9999";
    await act(async () => renderer.update(React.createElement(ConversationScreen)));
    await settle();

    expect(listSpy).toHaveBeenLastCalledWith(IDS.group, { aroundSeq: 9999 }, expect.anything());
    // Fora do que a pessoa vê: a conversa abre naquele ponto, sem texto novo.
    expect(renderer.root.findByType(MessageArea).props.anchorSeq).toBe(9999);
    expect(texts()).not.toContain("Não foi possível carregar as mensagens");
    listSpy.mockRestore();
  });
});
