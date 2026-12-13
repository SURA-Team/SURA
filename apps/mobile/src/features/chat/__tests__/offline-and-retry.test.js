// Sem conexão, falha e reconexão (SPEC-024, T060; história 3; pesquisa, R5 e
// R15): o aviso de sem conexão aparece com o `expo-network` sem rede ou com a
// conexão em tempo real fechada há mais de 5 segundos, e some ao reconectar
// (cenário 3.1); o envio sem rede fica como não enviado, com "Tentar de novo",
// e continua na tela (cenário 3.2); "Tentar de novo" reenvia com o mesmo
// `clientMessageId`, uma vez só (cenário 3.3); a falha 503 marca como não
// enviada (cenário 3.5); ao reconectar, as mensagens do intervalo aparecem na
// ordem (cenário 3.4); e o evento com lacuna no `seq` dispara a busca com
// `afterSeq`. Nada é guardado no aparelho (DEC-017 q4).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
const mockNetwork = {
  state: { isConnected: true, isInternetReachable: true },
  listeners: new Set(),
  emit(isConnected) {
    this.state = { isConnected, isInternetReachable: isConnected };
    for (const listener of [...this.listeners]) listener(this.state);
  },
};
let mockUuid = 0;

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
jest.mock("expo-crypto", () => ({
  randomUUID: jest.fn(() => {
    mockUuid += 1;
    return `00000000-0000-4000-8000-${String(mockUuid).padStart(12, "0")}`;
  }),
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ ...mockNetwork.state })),
  addNetworkStateListener: jest.fn((listener) => {
    mockNetwork.listeners.add(listener);
    return { remove: () => mockNetwork.listeners.delete(listener) };
  }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

const CONVERSATION_OFFLINE = "Sem conexão.";
const LIST_OFFLINE = "Sem conexão. Mostrando as conversas já carregadas.";
const RECONNECTED = "Conectado de novo.";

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

async function openConversation(user, conversationId) {
  mockSession.user = user;
  mockParams.id = conversationId;
  realtimeClient.start(contextOf(user));

  return mount(React.createElement(ConversationScreen));
}

const textsOf = (renderer) => renderer.root.findAllByType(Text).map((node) => node.props.children);
const bubblesOf = (renderer) => renderer.root.findAllByType(MessageBubble);
const lastBubbleOf = (renderer) => bubblesOf(renderer)[bubblesOf(renderer).length - 1].props;

async function typeAndSend(renderer, text) {
  await act(async () => {
    renderer.root.findByType(TextInput).props.onChangeText(text);
  });
  await act(async () => {
    renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress();
  });
  await settle();
}

const networkError = () =>
  new ApiRequestError("Não foi possível conectar à API.", { status: 0, code: "NETWORK_ERROR" });

beforeEach(() => {
  resetChatMock();
  resetUserActivity();
  markUserInteraction();
  mockNetwork.state = { isConnected: true, isInternetReachable: true };
  mockNetwork.listeners.clear();
});

afterEach(() => {
  jest.restoreAllMocks();
  jest.useRealTimers();
  for (const renderer of renderers) act(() => renderer.unmount());
  renderers = [];
  realtimeClient.stop();
});

describe("aviso de sem conexão (cenário 3.1)", () => {
  it("aparece com o expo-network sem rede, na conversa e na lista, e some ao reconectar", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    const list = await mount(React.createElement(ConversationListScreen));
    expect(textsOf(conversation)).not.toContain(CONVERSATION_OFFLINE);

    await act(async () => {
      mockNetwork.emit(false);
      realtimeMock.simulateMockRealtimeDrop();
    });
    await settle();

    expect(textsOf(conversation)).toContain(CONVERSATION_OFFLINE);
    // CHAT 24.09: o cabeçalho também diz que está sem conexão.
    expect(textsOf(conversation)).toContain("Sem conexão");
    expect(textsOf(list)).toContain(LIST_OFFLINE);

    await act(async () => {
      mockNetwork.emit(true);
    });
    await settle();

    expect(textsOf(conversation)).not.toContain(CONVERSATION_OFFLINE);
    expect(textsOf(list)).not.toContain(LIST_OFFLINE);
    // CHAT 24.10: o aviso de que a conexão voltou.
    expect(textsOf(conversation)).toContain(RECONNECTED);
  });

  it("aparece com a conexão em tempo real fechada há mais de 5 segundos", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    jest.useFakeTimers();
    // O servidor não responde: cada pedido de ticket falha.
    jest.spyOn(chatService, "createRealtimeTicket").mockRejectedValue(networkError());

    await act(async () => {
      realtimeMock.simulateMockRealtimeDrop();
      await jest.advanceTimersByTimeAsync(4900);
    });
    expect(textsOf(conversation)).not.toContain(CONVERSATION_OFFLINE);

    await act(async () => {
      await jest.advanceTimersByTimeAsync(200);
    });
    expect(textsOf(conversation)).toContain(CONVERSATION_OFFLINE);

    chatService.createRealtimeTicket.mockRestore();
    await act(async () => {
      await jest.advanceTimersByTimeAsync(30000);
    });
    expect(textsOf(conversation)).not.toContain(CONVERSATION_OFFLINE);
  });
});

describe("mensagem não enviada", () => {
  it("(cenário 3.2) sem rede, fica como não enviada, com 'Tentar de novo', e continua na tela", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    jest.spyOn(chatService, "sendMessage").mockRejectedValueOnce(networkError());

    await typeAndSend(conversation, "Sem rede");

    expect(lastBubbleOf(conversation)).toMatchObject({
      status: "failed",
      canRetry: true,
      message: { body: "Sem rede" },
    });
    expect(textsOf(conversation)).toContain("Não enviada");
    expect(conversation.root.findAllByProps({ accessibilityLabel: "Tentar de novo" }).length).toBeGreaterThan(0);
  });

  it("(cenário 3.3) 'Tentar de novo' reenvia com o mesmo clientMessageId, uma vez só", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    const send = jest.spyOn(chatService, "sendMessage").mockRejectedValueOnce(networkError());
    await typeAndSend(conversation, "De novo");

    // A conexão volta, e o aplicativo não reenvia sozinho.
    await act(async () => {
      realtimeMock.simulateMockRealtimeDrop();
      mockNetwork.emit(false);
      mockNetwork.emit(true);
    });
    await settle();
    expect(send).toHaveBeenCalledTimes(1);

    await act(async () => {
      conversation.root.findByProps({ accessibilityLabel: "Tentar de novo" }).props.onPress();
    });
    await settle();

    expect(send).toHaveBeenCalledTimes(2);
    expect(send.mock.calls[1][1].clientMessageId).toBe(send.mock.calls[0][1].clientMessageId);
    expect(lastBubbleOf(conversation)).toMatchObject({ status: "sent", message: { body: "De novo" } });
    expect(bubblesOf(conversation).filter((bubble) => bubble.props.message.body === "De novo")).toHaveLength(1);
    const { items } = await chatService.listConversationMessages(IDS.group, {}, contextOf(ADMIN));
    expect(items.filter((item) => item.body === "De novo")).toHaveLength(1);
  });

  it("(cenário 3.5) a falha 503 do servidor marca como não enviada", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    jest.spyOn(chatService, "sendMessage").mockRejectedValueOnce(
      new ApiRequestError("Serviço indisponível.", { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );

    await typeAndSend(conversation, "Servidor fora");

    expect(lastBubbleOf(conversation)).toMatchObject({ status: "failed", canRetry: true });
    expect(textsOf(conversation)).toContain("Não enviada");
  });
});

describe("recuperação (cenário 3.4; pesquisa, R5)", () => {
  it("ao reconectar, as mensagens do intervalo aparecem na ordem", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);

    await act(async () => {
      mockNetwork.emit(false);
      realtimeMock.simulateMockRealtimeDrop();
    });
    await settle();
    // Enquanto o aparelho está sem conexão, chegam três mensagens.
    simulateIncomingMessage(IDS.group, CARLOS.id, "Primeira");
    simulateIncomingMessage(IDS.group, "user-3", "Segunda");
    simulateIncomingMessage(IDS.group, CARLOS.id, "Terceira");
    expect(bubblesOf(conversation).map((bubble) => bubble.props.message.body)).not.toContain("Primeira");

    await act(async () => {
      mockNetwork.emit(true);
    });
    await settle();

    const bodies = bubblesOf(conversation).map((bubble) => bubble.props.message.body);
    expect(bodies.slice(-3)).toEqual(["Primeira", "Segunda", "Terceira"]);
    expect(bubblesOf(conversation).map((bubble) => bubble.props.message.seq)).toEqual([1, 2, 3, 4, 5, 6]);
  });

  it("ao reconectar, a lista busca as conversas de novo", async () => {
    mockSession.user = ADMIN;
    realtimeClient.start(contextOf(ADMIN));
    await mount(React.createElement(ConversationListScreen));
    const listConversations = jest.spyOn(chatService, "listConversations");

    await act(async () => {
      mockNetwork.emit(false);
      realtimeMock.simulateMockRealtimeDrop();
    });
    await act(async () => {
      mockNetwork.emit(true);
    });
    await settle();

    expect(listConversations).toHaveBeenCalled();
  });

  it("evento com lacuna no seq dispara a busca com afterSeq", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    const list = jest.spyOn(chatService, "listConversationMessages");
    // A entrega da mensagem 4 se perde (entrega de no máximo uma vez).
    jest.spyOn(realtimeMock, "publishMockRealtimeEvent").mockImplementationOnce(() => {});

    simulateIncomingMessage(IDS.group, CARLOS.id, "Perdida no caminho");
    await act(async () => {
      simulateIncomingMessage(IDS.group, CARLOS.id, "Chegou");
    });
    await settle();

    expect(list).toHaveBeenCalledWith(IDS.group, { afterSeq: 3 }, contextOf(ADMIN));
    expect(bubblesOf(conversation).map((bubble) => bubble.props.message.body).slice(-2)).toEqual([
      "Perdida no caminho",
      "Chegou",
    ]);
  });

  it("sem interação, a busca da lacuna fica para a próxima interação", async () => {
    const conversation = await openConversation(ADMIN, IDS.group);
    const list = jest.spyOn(chatService, "listConversationMessages");
    jest.spyOn(realtimeMock, "publishMockRealtimeEvent").mockImplementationOnce(() => {});
    resetUserActivity();

    simulateIncomingMessage(IDS.group, CARLOS.id, "Perdida");
    await act(async () => {
      simulateIncomingMessage(IDS.group, CARLOS.id, "Depois da perdida");
    });
    await settle();
    expect(list).not.toHaveBeenCalled();

    await act(async () => {
      markUserInteraction();
    });
    await settle();
    expect(list).toHaveBeenCalledWith(IDS.group, { afterSeq: 3 }, contextOf(ADMIN));
    expect(bubblesOf(conversation).map((bubble) => bubble.props.message.body)).toContain("Perdida");
  });
});
