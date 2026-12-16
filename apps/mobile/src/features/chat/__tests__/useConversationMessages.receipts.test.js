// Status de entrega e leitura na conversa aberta (SPEC-025, T025) sobre o mock
// de cliente do Chat e o mock da conexão em tempo real:
// - o cliente em tempo real manda `confirmDelivery` a cada `message.created`
//   de outro autor, mesmo sem interação, e nunca para a própria mensagem
//   (cenário 1.2; decisão D1);
// - `receipt.updated` troca o status do balão sem recarregar (cenários 1.2 e
//   1.3);
// - ao reconectar, a última página é buscada de novo e traz o status que mudou
//   sem conexão (decisão D8);
// - sem conexão, o status mostrado é o último conhecido, com o aviso do CHAT
//   25.03; com mensagens esperando a internet, fica o aviso do CHAT 24.09.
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
const chatMock = require("@/services/chat/chat-service.mock");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

const RECEIPTS_OFFLINE = "Sem internet. Os sinais de entrega e leitura podem estar desatualizados.";
const WAITING_OFFLINE = "Sem internet. As mensagens serão enviadas quando a internet voltar.";

let renderer;
let sent;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function openConversation(user, conversationId) {
  mockSession.user = user;
  mockParams.id = conversationId;
  realtimeClient.start(contextOf(user));
  await act(async () => {
    renderer = create(React.createElement(ConversationScreen));
  });
  await settle();
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const bubbles = () => renderer.root.findAllByType(MessageBubble);
const bubbleOf = (body) => bubbles().find((bubble) => bubble.props.message.body === body).props;
const confirmations = () => sent.filter((message) => message.action === "confirmDelivery");

async function typeAndSend(text) {
  await act(async () => {
    renderer.root.findByType(TextInput).props.onChangeText(text);
  });
  await act(async () => {
    renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress();
  });
  await settle();
}

/** Mexe no mock como o servidor faria, e deixa os eventos chegarem. */
async function onServer(change) {
  await act(async () => {
    change();
  });
  await settle();
}

beforeEach(() => {
  chatMock.resetChatMock();
  resetUserActivity();
  markUserInteraction();
  mockNetwork.state = { isConnected: true, isInternetReachable: true };
  mockNetwork.listeners.clear();
  sent = [];
  const originalSend = realtimeMock.MockRealtimeSocket.prototype.send;
  jest.spyOn(realtimeMock.MockRealtimeSocket.prototype, "send").mockImplementation(function send(data) {
    sent.push(JSON.parse(data));
    return originalSend.call(this, data);
  });
});

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
});

describe("confirmação de entrega pelo aparelho (cenário 1.2; decisão D1)", () => {
  it("confirma a mensagem de outro autor, mesmo sem interação, e o autor a vê entregue", async () => {
    await openConversation(ADMIN, IDS.direct);
    resetUserActivity();

    let incoming;
    await onServer(() => {
      incoming = chatMock.simulateIncomingMessage(IDS.direct, CARLOS.id, "Chegou?");
    });

    expect(confirmations()).toEqual([{ action: "confirmDelivery", messageId: incoming.id }]);
    const info = await chatMock.getMessageInfo(IDS.direct, incoming.id, contextOf(CARLOS));
    expect(info.deliveryStatus).toBe("delivered");
    expect(info.recipients[0]).toMatchObject({ profile: { id: ADMIN.id }, deliveredAt: expect.any(String) });
    // Sem interação, a leitura espera: a mensagem não passa a lida (FR-006).
    expect(info.recipients[0].readAt).toBeUndefined();
  });

  it("nunca confirma a própria mensagem", async () => {
    await openConversation(ADMIN, IDS.direct);

    await typeAndSend("Mandei agora.");

    expect(confirmations()).toEqual([]);
  });
});

describe("status no balão pelo receipt.updated (cenários 1.1 a 1.3)", () => {
  it("enviada, entregue e lida, sem recarregar a conversa", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Te mandei a escala por e-mail.");
    expect(bubbleOf("Te mandei a escala por e-mail.").message.deliveryStatus).toBe("sent");

    const listMessages = jest.spyOn(chatService, "listConversationMessages");

    await onServer(() => chatMock.simulateRecipientDelivery(IDS.direct, CARLOS.id));
    expect(bubbleOf("Te mandei a escala por e-mail.").message.deliveryStatus).toBe("delivered");

    await onServer(() => chatMock.simulateRecipientRead(IDS.direct, CARLOS.id));
    expect(bubbleOf("Te mandei a escala por e-mail.").message.deliveryStatus).toBe("read");

    expect(listMessages).not.toHaveBeenCalled();
  });

  it("todas as mensagens lidas de uma vez passam a lidas juntas (cenário 1.5)", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Primeira.");
    await typeAndSend("Segunda.");

    await onServer(() => chatMock.simulateRecipientRead(IDS.direct, CARLOS.id));

    expect(bubbleOf("Primeira.").message.deliveryStatus).toBe("read");
    expect(bubbleOf("Segunda.").message.deliveryStatus).toBe("read");
  });

  it("message.updated (SPEC-031), que não traz o status, mantém o que a mensagem já tinha", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Te mando em 5 minutos.");
    await onServer(() => chatMock.simulateRecipientRead(IDS.direct, CARLOS.id));
    const { id } = bubbleOf("Te mando em 5 minutos.").message;

    // A edição feita em outro aparelho do autor chega só pelo evento.
    await onServer(() => {
      chatMock.editMessage(IDS.direct, id, { body: "Te mando em 10 minutos." }, contextOf(ADMIN));
    });

    const edited = bubbleOf("Te mando em 10 minutos.");
    expect(edited.message.editedAt).toEqual(expect.any(String));
    expect(edited.message.deliveryStatus).toBe("read");
  });

  it("a mensagem excluída pelo message.updated não mostra mais o status", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Vou apagar esta.");
    const { id } = bubbleOf("Vou apagar esta.").message;

    await onServer(() => {
      chatMock.deleteMessage(IDS.direct, id, contextOf(ADMIN));
    });

    const deleted = bubbles().find((bubble) => bubble.props.message.id === id).props.message;
    expect(deleted.deletion).toBeDefined();
    expect(deleted).not.toHaveProperty("deliveryStatus");
  });

  it("o recibo de outra conversa não muda nada", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Só nesta conversa.");

    await onServer(() => chatMock.simulateRecipientRead(IDS.group, CARLOS.id));

    expect(bubbleOf("Só nesta conversa.").message.deliveryStatus).toBe("sent");
  });
});

describe("sem conexão e reconexão (CHAT 25.03; decisão D8)", () => {
  it("mantém o último status com o aviso do CHAT 25.03 e o atualiza ao reconectar", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Se precisar trocar, me avisa.");

    await onServer(() => {
      mockNetwork.emit(false);
      realtimeMock.simulateMockRealtimeDrop();
    });
    expect(texts()).toContain(RECEIPTS_OFFLINE);
    expect(texts()).not.toContain(WAITING_OFFLINE);

    // O recibo se perde: o autor não está conectado.
    await onServer(() => chatMock.simulateRecipientRead(IDS.direct, CARLOS.id));
    expect(bubbleOf("Se precisar trocar, me avisa.").message.deliveryStatus).toBe("sent");

    await onServer(() => mockNetwork.emit(true));

    expect(texts()).not.toContain(RECEIPTS_OFFLINE);
    expect(bubbleOf("Se precisar trocar, me avisa.").message.deliveryStatus).toBe("read");
  });

  it("com mensagem esperando a internet, fica o aviso do CHAT 24.09", async () => {
    await openConversation(ADMIN, IDS.direct);

    await onServer(() => {
      mockNetwork.emit(false);
      realtimeMock.simulateMockRealtimeDrop();
    });
    await typeAndSend("Vou só confirmar com o Marcos.");

    expect(texts()).toContain(WAITING_OFFLINE);
    expect(texts()).not.toContain(RECEIPTS_OFFLINE);
  });
});

describe("resumo de leitura no grupo (SPEC-025, T053, DEC-085 q1; CHAT 25.04)", () => {
  const { router } = require("expo-router");
  const summaryOf = (body) => {
    const bubble = bubbles().find((item) => item.props.message.body === body);
    return bubble.findAllByType(Text).map((node) => node.props.children).find((text) => String(text).startsWith("Lida por"));
  };

  it("acompanha o receipt.updated e o toque abre 'Informações da mensagem'", async () => {
    await openConversation(ADMIN, IDS.group);
    await typeAndSend("Pode liberar até as 14h. Já avisei a governança.");
    expect(summaryOf("Pode liberar até as 14h. Já avisei a governança.")).toBe("Lida por 0 de 3 · toque para ver");

    await onServer(() => chatMock.simulateRecipientRead(IDS.group, CARLOS.id));
    expect(summaryOf("Pode liberar até as 14h. Já avisei a governança.")).toBe("Lida por 1 de 3 · toque para ver");

    const { id } = bubbleOf("Pode liberar até as 14h. Já avisei a governança.").message;
    await act(async () => bubbleOf("Pode liberar até as 14h. Já avisei a governança.").onOpenInfo());
    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/messages/${id}/info`);
  });

  it("na conversa 1 pra 1 não há resumo", async () => {
    await openConversation(ADMIN, IDS.direct);
    await typeAndSend("Só para o Carlos.");

    expect(summaryOf("Só para o Carlos.")).toBeUndefined();
  });
});
