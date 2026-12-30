// Telas da citação e da thread (SPEC-030, T054): os itens "Responder citando" e
// "Responder em tópico" nas ações (CHAT 30.01; cenário 3.6), a faixa
// "Respondendo a" no campo de escrever (30.10), o selo da contagem de
// respostas (30.15) e a tela da thread sobre o mock de cliente (30.12 a 30.14).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined, messageId: undefined };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("expo-clipboard", () => ({ setStringAsync: jest.fn(async () => true) }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { FlatList, StyleSheet, Text, TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { replySectionOf } = require("@/features/chat/components/MessageActions/reply-section");
const {
  THREAD_EMPTY_DIVIDER,
  THREAD_EMPTY_TEXT,
  THREAD_LOADING_DIVIDER,
  THREAD_PLACEHOLDER,
  ThreadLoading,
  threadBadgeTextOf,
} = require("@/features/chat/components/ThreadScreen");
const { formatMessageTime } = require("@/features/chat/conversation-presentation");
const { replyQuoteFromMessage } = require("@/features/chat/reply-model");
const chat = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { createPhone } = require("../test-support/phone-list");
const ThreadScreen = require("../../../app/chat/[id]/messages/[messageId]/thread").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const { router } = require("expo-router");
const { setStringAsync } = require("expo-clipboard");
const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");

const account = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: account.id, roles: [...account.roles] });
const ADMIN_CONTEXT = Object.freeze({ roles: ADMIN.roles, userId: ADMIN.id });

const ORIGINAL = Object.freeze({
  id: "m1",
  seq: 3,
  conversationId: "c1",
  kind: "text",
  body: "Pessoal, o hóspede do 304 pediu **late checkout** até as 14h.",
  createdAt: "2026-12-18T21:10:00.000Z",
  author: { id: "u1", name: "Carlos Pereira" },
});

let renderer;
let sequence = 0;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .flatMap((node) => [].concat(node.props.children))
    .filter((item) => typeof item === "string");
/** Os pedidos de ida ao fim que chegam ao `ScrollView` do tópico. */
function spyOnListEnd() {
  const scrollToEnd = jest.fn();
  jest.spyOn(FlatList.prototype, "getScrollResponder").mockReturnValue({ scrollToEnd });
  jest.spyOn(global, "requestAnimationFrame").mockImplementation(() => 0);

  return scrollToEnd;
}
const list = () => renderer.root.findByType(FlatList);
const threadList = () => list().props;
const listSized = (height) =>
  act(async () => threadList().onLayout({ nativeEvent: { layout: { x: 0, y: 0, width: 390, height } } }));
const contentSized = (height) => act(async () => threadList().onContentSizeChange(390, height));
const scrolledTo = (y, height) =>
  act(async () =>
    threadList().onScroll({
      nativeEvent: { contentOffset: { x: 0, y }, layoutMeasurement: { width: 390, height } },
    }),
  );
const byLabel = (label) =>
  renderer.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");
const send = (body, extra = {}, context = ADMIN_CONTEXT, conversationId = IDS.group) =>
  chat.sendMessage(
    conversationId,
    { clientMessageId: `00000000-0000-4000-9000-${String((sequence += 1)).padStart(12, "0")}`, body, ...extra },
    context,
  );
/** Segura a resposta de `method` do serviço; a função devolvida a entrega. */
function hold(method) {
  const original = chat[method];
  let answer;
  jest.spyOn(chat, method).mockImplementationOnce(
    (...params) =>
      new Promise((resolve) => {
        answer = () => resolve(original(...params));
      }),
  );

  return () => act(async () => answer());
}

beforeEach(() => chat.resetChatMock());

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("ações da mensagem (CHAT 30.01; cenário 3.6)", () => {
  it("quem escreve vê responder citando e em tópico, com os ícones do frame", () => {
    const onQuote = jest.fn();
    const onOpenThread = jest.fn();
    const section = replySectionOf(ORIGINAL, { canWrite: true, onQuote, onOpenThread });

    expect(section.items.map(({ id, icon, label }) => ({ id, icon, label }))).toEqual([
      { id: "quote", icon: "reply", label: "Responder citando" },
      { id: "thread", icon: "thread", label: "Responder em tópico" },
    ]);
    section.items[1].onPress(ORIGINAL);
    expect(onOpenThread).toHaveBeenCalledWith(ORIGINAL);
  });

  it("some para quem não escreve (só lê o canal geral), na excluída e na resposta em thread", () => {
    const options = { onQuote: jest.fn(), onOpenThread: jest.fn() };

    expect(replySectionOf(ORIGINAL, { ...options, canWrite: false }).items).toEqual([]);
    expect(
      replySectionOf({ ...ORIGINAL, deletion: { by: "author" } }, { ...options, canWrite: true }).items,
    ).toEqual([]);
    expect(replySectionOf({ ...ORIGINAL, threadRootId: "m0" }, { ...options, canWrite: true }).items).toEqual([]);
  });
});

describe("faixa \"Respondendo a\" (CHAT 30.10)", () => {
  it("mostra o autor e o trecho sem marcação; o x cancela", () => {
    const onCancel = jest.fn();
    render(
      React.createElement(Composer, {
        onSend: jest.fn(() => true),
        reply: { replyTo: replyQuoteFromMessage(ORIGINAL), onCancel },
      }),
    );

    expect(texts()).toEqual(
      expect.arrayContaining(["Respondendo a Carlos Pereira", "Pessoal, o hóspede do 304 pediu late checkout até as 14h."]),
    );
    act(() => byLabel("Cancelar resposta").props.onPress());
    expect(onCancel).toHaveBeenCalled();
  });

  it("na thread, o campo diz \"Responder no tópico\"", () => {
    render(React.createElement(Composer, { onSend: jest.fn(), placeholder: THREAD_PLACEHOLDER }));

    expect(texts()).toContain("Responder no tópico");
    expect(renderer.root.findByType(TextInput).props.accessibilityLabel).toBe("Responder no tópico");
  });
});

describe("contagem de respostas (CHAT 30.15)", () => {
  const lastReplyAt = "2026-12-18T21:30:00.000Z";

  it("\"{n} respostas · última às HH:MM\" abaixo do balão; o toque abre a thread", () => {
    const onOpenThread = jest.fn();
    render(
      React.createElement(MessageBubble, {
        isOwn: false,
        message: { ...ORIGINAL, thread: { replyCount: 3, lastReplyAt } },
        onOpenThread,
      }),
    );

    const expected = `3 respostas · última às ${formatMessageTime(lastReplyAt)}`;
    expect(texts()).toContain(expected);
    act(() => byLabel(expected).props.onPress());
    expect(onOpenThread).toHaveBeenCalled();
  });

  it("no singular com uma resposta, e sem selo sem respostas ou sem onde abrir", () => {
    expect(threadBadgeTextOf({ thread: { replyCount: 1, lastReplyAt } })).toBe(
      `1 resposta · última às ${formatMessageTime(lastReplyAt)}`,
    );
    expect(threadBadgeTextOf(ORIGINAL)).toBeNull();

    render(
      React.createElement(MessageBubble, { isOwn: false, message: { ...ORIGINAL, thread: { replyCount: 2, lastReplyAt } } }),
    );
    expect(renderer.root.findAll((node) => node.props.testID === "thread-badge")).toHaveLength(0);
  });
});

describe("tela da thread (CHAT 30.12 a 30.14)", () => {
  async function renderThread(rootId, { conversationId = IDS.group, viewer = ADMIN_CONTEXT } = {}) {
    mockSession.user = { id: viewer.userId, roles: viewer.roles };
    mockParams.id = conversationId;
    mockParams.messageId = rootId;
    await act(async () => {
      renderer = create(React.createElement(ThreadScreen));
    });
  }

  it("carregando: \"Carregando respostas…\" e os blocos (30.14)", () => {
    render(React.createElement(ThreadLoading));

    expect(texts()).toContain(THREAD_LOADING_DIVIDER);
  });

  it("vazia: a origem, \"Nenhuma resposta ainda\" e o convite (30.13)", async () => {
    const root = await send("Alguém viu o carregador da recepção?");
    await renderThread(root.id);

    expect(texts()).toEqual(expect.arrayContaining(["Tópico", root.body, THREAD_EMPTY_DIVIDER, THREAD_EMPTY_TEXT]));
    expect(texts()).toContain("Responder no tópico");
    expect(renderer.root.findByType(TextInput).props.accessibilityLabel).toBe("Responder no tópico");
  });

  it("preenchida: a origem, \"{n} respostas\" e as respostas em ordem (30.12)", async () => {
    const root = await send("Pessoal, o hóspede do 304 pediu late checkout até as 14h.");
    await send("Combinado, vou avisar o hóspede.", { threadRootId: root.id });
    await send("A governança já sabe.", { threadRootId: root.id });
    await renderThread(root.id);

    const shown = texts();
    expect(shown).toContain("2 respostas");
    expect(shown.indexOf(root.body)).toBeLessThan(shown.indexOf("Combinado, vou avisar o hóspede."));
    expect(shown.indexOf("Combinado, vou avisar o hóspede.")).toBeLessThan(shown.indexOf("A governança já sabe."));
    // A origem não mostra o selo dentro da própria thread.
    expect(renderer.root.findAll((node) => node.props.testID === "thread-badge")).toHaveLength(0);
  });

  it("responder no tópico manda a resposta para a thread, fora da lista principal", async () => {
    const root = await send("Quem fecha o caixa hoje?");
    await renderThread(root.id);

    await act(async () => {
      renderer.root.findByType(Composer).props.onSend("Eu fecho.");
    });

    expect(texts()).toEqual(expect.arrayContaining(["1 resposta", "Eu fecho."]));
    const { items } = await chat.listConversationMessages(IDS.group, {}, ADMIN_CONTEXT);
    expect(items.map((item) => item.body)).not.toContain("Eu fecho.");
  });

  it("o espaço do teclado é o último da coluna, com a lista encolhendo (AJUSTE-039)", async () => {
    const root = await send("Quem confere o estoque hoje?");
    await renderThread(root.id);

    const column = renderer.toJSON().children.map((child) => StyleSheet.flatten(child.props.style));
    expect(column.at(-1)).toMatchObject({ height: 0, flexShrink: 1 });
    expect(column.filter((style) => style?.flex === 1)).toHaveLength(1);
  });

  it("quando o teclado encurta a lista, quem via o fim continua vendo; quem lia o começo, não sai dele (AJUSTE-039)", async () => {
    const scrollToEnd = spyOnListEnd();
    const root = await send("Quem abre a recepção amanhã?");
    await renderThread(root.id);

    // Respostas que cabem na tela, até o teclado abrir.
    await listSized(600);
    await contentSized(400);
    expect(scrollToEnd).not.toHaveBeenCalled();
    await listSized(300);
    expect(scrollToEnd.mock.calls).toEqual([[{ animated: false }]]);

    // Um tópico longo: no começo, no meio e no fim dele.
    await contentSized(2000);
    for (const [y, calls] of [[0, 0], [700, 0], [1400, 1]]) {
      await listSized(600);
      await scrolledTo(y, 600);
      scrollToEnd.mockClear();
      await listSized(300);
      expect(scrollToEnd).toHaveBeenCalledTimes(calls);
    }
  });

  it("abre na mensagem de origem, mesmo com o campo encurtando a lista ao entrar com as respostas (AJUSTE-039)", async () => {
    const scrollToEnd = spyOnListEnd();
    const root = await send("Quem cobre o turno da noite?");
    const answer = hold("listThreadMessages");
    await renderThread(root.id);
    expect(texts()).toContain(THREAD_LOADING_DIVIDER);
    expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
    await listSized(640);
    await contentSized(330);

    // O celular avisa a altura da lista antes da altura do conteúdo novo.
    await answer();
    expect(renderer.root.findAllByType(Composer)).toHaveLength(1);
    await listSized(580);
    await contentSized(620);
    expect(scrollToEnd).not.toHaveBeenCalled();

    // Com o campo na tela, o teclado leva junto quem via o fim.
    await listSized(290);
    expect(scrollToEnd.mock.calls).toEqual([[{ animated: false }]]);
  });

  it("com o teclado aberto, o primeiro toque na lista já vale (AJUSTE-039)", async () => {
    const root = await send("Quem leva as chaves?");
    await renderThread(root.id);

    expect(threadList().keyboardShouldPersistTaps).toBe("handled");
  });

  describe.each(["android", "ios"])("onde o tópico para no celular (%s; AJUSTE-039)", (system) => {
    const ROW_HEIGHTS = { divider: 24, empty: 60, loading: 230, message: 60 };
    // A lista sem o campo de escrever e com ele.
    const HEIGHT = 640;
    const HEIGHT_WITH_FIELD = 580;
    const COLLEAGUE = Object.freeze({ userId: "user-2", roles: ["employee"] });
    let phone;
    let root;

    /** Um tópico com respostas, que chegam junto com o campo de escrever, se a pessoa escreve ali. */
    async function open(replyCount, { conversationId = IDS.group, viewer = ADMIN_CONTEXT, height = HEIGHT_WITH_FIELD } = {}) {
      const sendThere = (body, extra) => send(body, extra, ADMIN_CONTEXT, conversationId);
      realtimeClient.start(viewer);
      root = await sendThere("Quem cobre o turno da noite?");
      for (let index = 1; index <= replyCount; index += 1) await sendThere(`Resposta ${index}`, { threadRootId: root.id });
      const answer = hold("listThreadMessages");
      phone = createPhone({ getList: list, heightOf: (row) => ROW_HEIGHTS[row.kind], system, height: HEIGHT });
      await renderThread(root.id, { conversationId, viewer });
      await phone.settle();
      await answer();
      await phone.resize(height);
    }

    async function reply(method, ...params) {
      await act(async () => renderer.root.findByType(Composer).props[method](...params));
      await phone.settle();
    }

    /** Traz a página seguinte. As linhas a mais só estão nos dados: aqui a lista não as desenha. */
    async function loadNextPage(replyCount) {
      await act(async () => threadList().onEndReached());
      await phone.settle();
      // A origem e a divisão também são linhas.
      expect(threadList().data).toHaveLength(replyCount + 2);
    }

    const topOfRoot = () => phone.topOf(`root:${root.id}`);

    afterEach(() => realtimeClient.stop());

    it("abre na mensagem de origem, e a resposta enviada dali aparece", async () => {
      await open(12);
      expect(topOfRoot()).toBe(16);
      expect(renderer.root.findAllByType(MessageBubble)).toHaveLength(13);

      await reply("onSend", "Eu cubro.");
      expect(phone.distanceToEnd()).toBe(0);
      await reply("onSendSticker", "sura-01");
      expect(phone.distanceToEnd()).toBe(0);
    });

    it("com outra página por vir, a resposta enviada continua à vista", async () => {
      await open(35);
      // A página inteira é desenhada de uma vez.
      expect(renderer.root.findAllByType(MessageBubble)).toHaveLength(31);

      await reply("onSend", "Eu cubro.");
      expect(phone.distanceToEnd()).toBe(0);
      await loadNextPage(36);
      expect(phone.distanceToEnd()).toBe(0);
    });

    it("a página seguinte que chega durante a ida ao fim não esconde a resposta enviada", async () => {
      await open(35);
      await reply("onSend", "Eu cubro.");

      await act(async () => threadList().onEndReached());
      await phone.lateScroll();
      await phone.settle();
      expect(phone.distanceToEnd()).toBe(0);
    });

    it("a página seguinte não tira do lugar quem lê", async () => {
      await open(35);
      await phone.drag(Infinity);
      const reading = topOfRoot();

      await loadNextPage(35);
      expect(topOfRoot()).toBe(reading);
    });

    it("a resposta de um colega aparece para quem vê o fim, e não tira ninguém da origem", async () => {
      await open(12);
      await act(async () => send("Pode deixar.", { threadRootId: root.id }, COLLEAGUE));
      await phone.settle();
      expect(texts()).toContain("Pode deixar.");
      expect(topOfRoot()).toBe(16);

      await phone.drag(Infinity);
      await act(async () => send("Combinado.", { threadRootId: root.id }, COLLEAGUE));
      await phone.settle();
      expect(phone.distanceToEnd()).toBe(0);
    });

    it("quem só lê também abre na origem e, perto do fim, vê a resposta nova", async () => {
      await open(8, { conversationId: IDS.general, viewer: COLLEAGUE, height: HEIGHT });
      expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
      expect(topOfRoot()).toBe(16);

      await act(async () => send("Pode deixar.", { threadRootId: root.id }, ADMIN_CONTEXT, IDS.general));
      await phone.settle();
      expect(texts()).toContain("Pode deixar.");
      expect(phone.distanceToEnd()).toBe(0);
    });

    it("quem rolou até o fim antes de o campo aparecer continua vendo o fim", async () => {
      const showField = hold("getConversation");
      await open(12);
      await phone.resize(HEIGHT);
      expect(renderer.root.findAllByType(Composer)).toHaveLength(0);
      await phone.drag(Infinity);

      await showField();
      expect(renderer.root.findAllByType(Composer)).toHaveLength(1);
      await phone.resize(HEIGHT_WITH_FIELD);
      expect(phone.distanceToEnd()).toBe(0);
    });
  });
});

describe("na conversa (cenários 3.1 e 3.4)", () => {
  async function renderConversation() {
    mockSession.user = ADMIN;
    mockParams.id = IDS.group;
    mockParams.messageId = undefined;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
  }

  function chooseAction(message, itemId) {
    act(() => renderer.root.findByType(MessageArea).props.onLongPressMessage(message));
    const item = renderer.root
      .findByType(MessageActions)
      .props.sections.flatMap((section) => section.items)
      .find((entry) => entry.id === itemId);
    act(() => item.onPress(message));
  }

  it("responder citando mostra a faixa e envia a citação; o balão mostra o trecho", async () => {
    const original = await send("Confere o 304?");
    await renderConversation();

    chooseAction(original, "quote");
    expect(texts().filter((item) => item.startsWith("Respondendo"))).toEqual([`Respondendo a ${original.author.name}`]);

    await act(async () => {
      renderer.root.findByType(Composer).props.onSend("Conferido.");
    });

    expect(renderer.root.findByType(Composer).props.reply).toBeUndefined();
    // O balão pendente já mostra a citação, como o servidor a devolverá.
    const [pending] = renderer.root.findByType(MessageArea).props.pending;
    expect(pending).toMatchObject({ body: "Conferido.", replyTo: { messageId: original.id, excerpt: "Confere o 304?" } });
    expect(texts()).toContain("Confere o 304?");
  });

  it("responder em tópico abre a rota da thread", async () => {
    const original = await send("Quem cobre a recepção amanhã?");
    await renderConversation();

    chooseAction(original, "thread");
    expect(router.push).toHaveBeenCalledWith(
      `/chat/${encodeURIComponent(IDS.group)}/messages/${encodeURIComponent(original.id)}/thread`,
    );
  });
});

describe("copiar texto na conversa (AJUSTE-007; CHAT 30.01)", () => {
  it("depois de \"Criar tarefa\" e antes de fixar, copia o texto e fecha o menu", async () => {
    mockSession.user = ADMIN;
    mockParams.id = IDS.group;
    mockParams.messageId = undefined;
    const message = await send("Confere o **304**?");
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });

    act(() => renderer.root.findByType(MessageArea).props.onLongPressMessage(message));
    const labels = renderer.root
      .findByType(MessageActions)
      .props.sections.flatMap((section) => section.items)
      .map((item) => item.label);
    expect(labels.slice(0, 5)).toEqual([
      "Responder citando",
      "Responder em tópico",
      "Criar tarefa",
      "Copiar texto",
      "Fixar no topo",
    ]);

    await act(async () => byLabel("Copiar texto").props.onPress());

    expect(setStringAsync).toHaveBeenCalledWith("Confere o 304?");
    expect(renderer.root.findByType(MessageActions).props.message).toBeNull();
  });
});

describe("envio com citação (R4)", () => {
  it("manda só replyToMessageId ao servidor; o servidor monta o replyTo", async () => {
    const sendMessage = jest.fn(async (_conversationId, input) => ({
      id: "m9",
      seq: 9,
      conversationId: "c1",
      clientMessageId: input.clientMessageId,
      body: input.body,
      createdAt: "2026-12-18T21:20:00.000Z",
      author: { id: ADMIN.id, name: "Você" },
    }));
    const store = createConversationMessagesStore("c1", ADMIN_CONTEXT, {
      deps: {
        listMessages: async () => ({ items: [ORIGINAL] }),
        markRead: async () => ({}),
        sendMessage,
        randomUUID: () => "00000000-0000-4000-a000-000000000001",
        markInteraction: () => {},
        hasRecentInteraction: () => true,
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeInteraction: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ isOffline: false, status: "open" }),
      },
    });

    store.start();
    await act(async () => {
      await Promise.resolve();
    });
    await act(async () => {
      store.send("Conferido.", { replyTo: replyQuoteFromMessage(ORIGINAL) });
      await Promise.resolve();
    });

    expect(sendMessage).toHaveBeenCalledWith(
      "c1",
      { clientMessageId: "00000000-0000-4000-a000-000000000001", body: "Conferido.", replyToMessageId: "m1" },
      ADMIN_CONTEXT,
    );
    store.dispose();
  });
});
