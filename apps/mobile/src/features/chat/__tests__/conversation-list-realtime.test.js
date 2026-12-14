// Lista de conversas com as mensagens em tempo real (SPEC-024, T034; cenário
// 1.2): `message.created` de uma conversa que não está aberta sobe a conversa
// ao topo e marca não lida, sem consultar o servidor (pesquisa, R9); a prévia
// da última mensagem aparece na linha (CHAT 24.11); e abrir a conversa chama
// `markConversationRead` e tira a marca.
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
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const { previewOf } = require("@/features/chat/conversation-presentation");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const FERNANDA = Object.freeze({ id: "user-3", roles: ["employee"] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

let renderers = [];

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function mount(element) {
  let renderer;
  await act(async () => {
    renderer = create(element);
  });
  renderers.push(renderer);
  await settle();

  return renderer;
}

async function renderList(user) {
  mockSession.user = user;
  realtimeClient.start(contextOf(user));

  return mount(React.createElement(ConversationListScreen));
}

const rowsOf = (renderer) => renderer.root.findAllByType(ConversationRow);
const rowOf = (renderer, id) => rowsOf(renderer).find((row) => row.props.conversation.id === id);
const textsOf = (node) => node.findAllByType(Text).map((text) => text.props.children);

beforeEach(() => {
  resetChatMock();
  resetUserActivity();
  markUserInteraction();
});

afterEach(() => {
  jest.restoreAllMocks();
  for (const renderer of renderers) act(() => renderer.unmount());
  renderers = [];
  realtimeClient.stop();
});

describe("prévia e marca de não lida (CHAT 24.11)", () => {
  it("mostra a prévia da última mensagem, com 'Você:' e o autor no grupo", async () => {
    const list = await renderList(ADMIN);

    expect(textsOf(rowOf(list, IDS.direct))).toContain("Pode me mandar a escala de amanhã?");
    expect(textsOf(rowOf(list, IDS.group))).toContain("Fernanda Lima: Anotado ✅");
    expect(textsOf(rowOf(list, IDS.manualChannel))).toContain("Você: Fechamento do mês na sexta.");
    expect(rowOf(list, IDS.direct).props.conversation.hasUnread).toBe(true);
    expect(rowOf(list, IDS.group).props.conversation.hasUnread).toBe(false);
    expect(
      rowOf(list, IDS.direct).findAllByProps({ accessibilityLabel: "Mensagem não lida" }).length,
    ).toBeGreaterThan(0);
    expect(
      rowOf(list, IDS.group).findAllByProps({ accessibilityLabel: "Mensagem não lida" }),
    ).toHaveLength(0);
  });

  it("previewOf usa o nome do autor só em grupo e canal, e 'Você:' na própria", () => {
    const lastMessage = { authorId: "user-2", authorName: "Carlos Menezes", body: "Oi" };

    expect(previewOf({ type: "direct", lastMessage }, ADMIN.id)).toBe("Oi");
    expect(previewOf({ type: "group", lastMessage }, ADMIN.id)).toBe("Carlos Menezes: Oi");
    expect(previewOf({ type: "group", lastMessage }, "user-2")).toBe("Você: Oi");
    expect(previewOf({ type: "group" }, ADMIN.id)).toBeNull();
  });
});

describe("mensagem nova em tempo real (cenário 1.2)", () => {
  it("sobe a conversa ao topo e marca não lida, sem consultar o servidor", async () => {
    const list = await renderList(ADMIN);
    const listConversations = jest.spyOn(chatService, "listConversations");
    const getConversation = jest.spyOn(chatService, "getConversation");
    expect(rowsOf(list)[0].props.conversation.id).not.toBe(IDS.otherOwnerGroup);

    await act(async () => {
      simulateIncomingMessage(IDS.otherOwnerGroup, "user-6", "Escala publicada.");
    });
    await settle();

    const first = rowsOf(list)[0];
    expect(first.props.conversation).toMatchObject({
      id: IDS.otherOwnerGroup,
      hasUnread: true,
      lastMessage: { body: "Escala publicada." },
    });
    expect(listConversations).not.toHaveBeenCalled();
    expect(getConversation).not.toHaveBeenCalled();
  });

  it("a própria mensagem, enviada de outro aparelho, sobe a conversa sem marcar não lida", async () => {
    const list = await renderList(ADMIN);

    await act(async () => {
      await chatService.sendMessage(
        IDS.group,
        { clientMessageId: "22222222-2222-4222-8222-222222222222", body: "Já cheguei" },
        contextOf(ADMIN),
      );
    });
    await settle();

    expect(rowsOf(list)[0].props.conversation).toMatchObject({ id: IDS.group, hasUnread: false });
    expect(textsOf(rowsOf(list)[0])).toContain("Você: Já cheguei");
  });

  it("conversa nova, que ainda não estava na lista, é buscada e entra no topo", async () => {
    const list = await renderList(FERNANDA);
    const opened = await chatService.openDirectConversation({ userId: FERNANDA.id }, contextOf(CARLOS));
    expect(rowOf(list, opened.id)).toBeUndefined();

    await act(async () => {
      await chatService.sendMessage(
        opened.id,
        { clientMessageId: "33333333-3333-4333-8333-333333333333", body: "Oi, Fernanda!" },
        contextOf(CARLOS),
      );
    });
    await settle();

    expect(rowsOf(list)[0].props.conversation).toMatchObject({ id: opened.id, hasUnread: true });
  });
});

describe("abrir a conversa (cenário 1.2)", () => {
  it("chama markConversationRead e tira a marca de não lida", async () => {
    const markRead = jest.spyOn(chatService, "markConversationRead");
    const list = await renderList(ADMIN);
    expect(rowOf(list, IDS.direct).props.conversation.hasUnread).toBe(true);

    mockParams.id = IDS.direct;
    await mount(React.createElement(ConversationScreen));

    expect(markRead).toHaveBeenCalledWith(IDS.direct, { lastReadSeq: 3 }, contextOf(ADMIN));

    // De volta à lista, que busca a primeira página de novo no foco.
    act(() => renderers.shift().unmount());
    const again = await mount(React.createElement(ConversationListScreen));
    expect(rowOf(again, IDS.direct).props.conversation.hasUnread).toBe(false);
  });

  it("com a conversa aberta, a mensagem que chega nela não marca a lista como não lida", async () => {
    const list = await renderList(ADMIN);
    mockParams.id = IDS.group;
    await mount(React.createElement(ConversationScreen));

    await act(async () => {
      simulateIncomingMessage(IDS.group, CARLOS.id, "Vista na hora");
    });
    await settle();

    expect(rowsOf(list)[0].props.conversation).toMatchObject({ id: IDS.group, hasUnread: false });
  });
});

describe("prévia da mensagem editada ou excluída (SPEC-031, T021)", () => {
  it("message.updated da última mensagem troca a prévia, sem consultar o servidor", async () => {
    const list = await renderList(ADMIN);
    const sent = await chatService.sendMessage(
      IDS.group,
      { clientMessageId: "55555555-5555-4555-8555-555555555555", body: "Texto antigo" },
      contextOf(CARLOS),
    );
    await settle();
    const listConversations = jest.spyOn(chatService, "listConversations");

    await act(async () => {
      await chatService.editMessage(IDS.group, sent.id, { body: "Texto novo" }, contextOf(CARLOS));
    });
    await settle();
    expect(textsOf(rowOf(list, IDS.group))).toContain("Carlos Menezes: Texto novo");

    await act(async () => {
      await chatService.deleteMessage(IDS.group, sent.id, contextOf(CARLOS));
    });
    await settle();
    const { lastMessage } = rowOf(list, IDS.group).props.conversation;
    expect(lastMessage).toMatchObject({ id: sent.id, deletion: { by: "author" } });
    expect(lastMessage).not.toHaveProperty("body");
    expect(listConversations).not.toHaveBeenCalled();
  });

  it("a lista lida antes da edição não desfaz o message.updated que chegou durante a busca", async () => {
    const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
    const list = await renderList(ADMIN);
    const sent = await chatService.sendMessage(
      IDS.group,
      { clientMessageId: "66666666-6666-4666-8666-666666666666", body: "Texto antigo" },
      contextOf(CARLOS),
    );
    await settle();
    const real = chatService.listConversations;
    let release;
    jest.spyOn(chatService, "listConversations").mockImplementationOnce(async (...args) => {
      const page = await real(...args);
      await new Promise((resolve) => {
        release = resolve;
      });
      return page;
    });

    // A reconexão (de 0,5 a 1 segundo) busca a primeira página de novo.
    await act(async () => {
      realtimeMock.simulateMockRealtimeDrop();
    });
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 1200));
    });
    await settle();
    expect(release).toEqual(expect.any(Function));

    await act(async () => {
      await chatService.editMessage(IDS.group, sent.id, { body: "Texto novo" }, contextOf(CARLOS));
    });
    await settle();
    expect(textsOf(rowOf(list, IDS.group))).toContain("Carlos Menezes: Texto novo");

    await act(async () => release());
    await settle();
    expect(textsOf(rowOf(list, IDS.group))).toContain("Carlos Menezes: Texto novo");
  });

  it("a alteração de uma mensagem que não é a última não muda a prévia", async () => {
    const list = await renderList(ADMIN);

    await act(async () => {
      await chatService.deleteMessage(IDS.group, "msg-group-1", contextOf(ADMIN));
    });
    await settle();

    expect(textsOf(rowOf(list, IDS.group))).toContain("Fernanda Lima: Anotado ✅");
  });
});
