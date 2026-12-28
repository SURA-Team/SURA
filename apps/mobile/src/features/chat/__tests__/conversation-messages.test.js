// Conversa aberta com mensagens (SPEC-024, T033) sobre o mock de cliente do
// Chat e o mock da conexão em tempo real: mensagens com autor, data e hora
// (cenário 1.1); a mensagem nova chega pelo evento, sem recarregar, na posição
// do `seq` (cenários 1.1 e 1.3); a enviada de outro aparelho do mesmo
// colaborador também aparece (cenário 1.4); o envio mostra "Enviando…" até a
// resposta; e o emoji e as quebras de linha aparecem como foram escritos (caso
// de borda). A marca de leitura segue a pesquisa, R9: ao abrir e, para o que
// chega, só com interação dentro de `sessionInactivityTimeout`.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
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
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const FormattedText = require("@/features/chat/components/FormattedText").default;
const {
  dayLabelOf,
  formatMessageTime,
} = require("@/features/chat/conversation-presentation");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

let renderer;

/** Deixa as respostas do mock e os eventos da conexão chegarem. */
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

const bubbles = () => renderer.root.findAllByType(MessageBubble);
const bodies = () => bubbles().map((bubble) => bubble.props.message.body);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const field = () => renderer.root.findByType(TextInput);
const sendButton = () => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" });

async function typeAndSend(text) {
  await act(async () => {
    field().props.onChangeText(text);
  });
  await act(async () => {
    sendButton().props.onPress();
  });
}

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

describe("mensagens da conversa", () => {
  it("(cenário 1.1) mostra as mensagens em ordem, com autor, data e hora", async () => {
    await render(ADMIN, IDS.group);

    expect(bodies()).toEqual([
      "Pessoal, o hóspede do 304 pediu late checkout.",
      "Pode liberar até as 14h.",
      "Anotado ✅",
    ]);
    expect(bubbles().map((bubble) => bubble.props.message.seq)).toEqual([1, 2, 3]);

    const [fromCarlos, fromAdmin] = bubbles();
    expect(fromCarlos.props).toMatchObject({ isOwn: false, showAuthor: true });
    expect(fromAdmin.props.isOwn).toBe(true);
    expect(texts()).toContain("Carlos Menezes");
    expect(texts()).toContain("Fernanda Lima");
    expect(texts()).toContain(formatMessageTime(fromCarlos.props.message.createdAt));
    expect(texts()).toContain(dayLabelOf(fromCarlos.props.message.createdAt));
    // O leitor de tela também diz o autor, inclusive na conversa 1 pra 1.
    const labels = fromCarlos
      .findAll((node) => typeof node.props.accessibilityLabel === "string")
      .map((node) => node.props.accessibilityLabel);
    expect(labels.some((label) => label.startsWith("Carlos Menezes"))).toBe(true);
  });

  it("(cenário 1.1) a mensagem nova chega pelo evento, sem recarregar a conversa", async () => {
    const list = jest.spyOn(chatService, "listConversationMessages");
    await render(ADMIN, IDS.group);
    expect(list).toHaveBeenCalledTimes(1);

    await act(async () => {
      simulateIncomingMessage(IDS.group, CARLOS.id, "Chegou agora");
    });
    await settle();

    expect(bodies()[bodies().length - 1]).toBe("Chegou agora");
    expect(bubbles().map((bubble) => bubble.props.message.seq)).toEqual([1, 2, 3, 4]);
    expect(list).toHaveBeenCalledTimes(1);
  });

  it("o mesmo evento repetido não duplica a mensagem", async () => {
    await render(ADMIN, IDS.group);
    const { publishMockRealtimeEvent, buildMockRealtimeEvent } = require(
      "@/services/chat/realtime/realtime-client.mock"
    );
    const message = simulateIncomingMessage(IDS.group, CARLOS.id, "Uma vez");
    await settle();

    await act(async () => {
      publishMockRealtimeEvent([ADMIN.id], buildMockRealtimeEvent("message.created", { message }));
    });
    await settle();

    expect(bodies().filter((body) => body === "Uma vez")).toHaveLength(1);
  });

  it("(cenário 1.3) a enviada fica na posição do seq, com a hora do servidor", async () => {
    await render(ADMIN, IDS.group);

    await typeAndSend("Combinado");
    await settle();

    const sent = bubbles()[bubbles().length - 1].props;
    expect(sent).toMatchObject({ isOwn: true, status: "sent" });
    expect(sent.message).toMatchObject({ seq: 4, body: "Combinado" });
    const { items } = await chatService.listConversationMessages(IDS.group, {}, contextOf(ADMIN));
    expect(sent.message.createdAt).toBe(items[items.length - 1].createdAt);
  });

  it("(cenário 1.4) a mensagem enviada de outro aparelho do mesmo colaborador aparece", async () => {
    await render(ADMIN, IDS.group);

    // Outro aparelho: o envio não passa por esta tela.
    await act(async () => {
      await chatService.sendMessage(
        IDS.group,
        { clientMessageId: "11111111-1111-4111-8111-111111111111", body: "Do celular" },
        contextOf(ADMIN),
      );
    });
    await settle();

    const last = bubbles()[bubbles().length - 1].props;
    expect(last).toMatchObject({ isOwn: true, status: "sent", message: { body: "Do celular" } });
  });

  it("o envio mostra 'Enviando…' até a resposta do servidor", async () => {
    let release;
    const original = chatService.sendMessage;
    const send = jest.spyOn(chatService, "sendMessage").mockImplementation(
      (...args) =>
        new Promise((resolve, reject) => {
          release = () => original(...args).then(resolve, reject);
        }),
    );
    await render(ADMIN, IDS.group);

    await typeAndSend("Já vou");

    expect(send).toHaveBeenCalledTimes(1);
    expect(bubbles()[bubbles().length - 1].props).toMatchObject({
      status: "sending",
      message: { body: "Já vou" },
    });
    expect(texts()).toContain("Enviando…");
    // O campo fica livre para a próxima mensagem.
    expect(field().props.value).toBe("");

    await act(async () => {
      release();
    });
    await settle();

    expect(texts()).not.toContain("Enviando…");
    expect(bodies().filter((body) => body === "Já vou")).toHaveLength(1);
    expect(bubbles()[bubbles().length - 1].props.status).toBe("sent");
  });

  it("(caso de borda) emoji e quebras de linha aparecem como foram escritos", async () => {
    await render(ADMIN, IDS.group);
    const body = "Bom dia! 😊\n\nQuarto 204 liberado 👍";

    await typeAndSend(body);
    await settle();

    expect(bodies()[bodies().length - 1]).toBe(body);
    // SPEC-032: o balão desenha o texto em `Text` aninhados (`FormattedText`);
    // o que aparece, juntando os trechos, é o texto como foi escrito.
    const shown = (node) =>
      node.children.map((child) => (typeof child === "string" ? child : shown(child))).join("");
    const lastBubble = bubbles()[bubbles().length - 1];
    expect(shown(lastBubble.findByType(FormattedText).findAllByType(Text)[0])).toBe(body);
  });
});

describe("marca de leitura (pesquisa, R9)", () => {
  it("ao abrir, marca até a última mensagem visível", async () => {
    const markRead = jest.spyOn(chatService, "markConversationRead");
    await render(ADMIN, IDS.direct);

    expect(markRead).toHaveBeenCalledWith(IDS.direct, { lastReadSeq: 3 }, contextOf(ADMIN));
  });

  it("para o que chega, marca na hora só com interação recente; sem ela, na próxima interação", async () => {
    const markRead = jest.spyOn(chatService, "markConversationRead");
    await render(ADMIN, IDS.direct);
    markRead.mockClear();

    await act(async () => {
      simulateIncomingMessage(IDS.direct, CARLOS.id, "Com você aí");
    });
    await settle();
    expect(markRead).toHaveBeenCalledWith(IDS.direct, { lastReadSeq: 4 }, contextOf(ADMIN));
    markRead.mockClear();

    // Sem interação dentro da janela: nenhuma chamada REST pelo evento.
    resetUserActivity();
    await act(async () => {
      simulateIncomingMessage(IDS.direct, CARLOS.id, "Ainda aí?");
    });
    await settle();
    expect(bodies()).toContain("Ainda aí?");
    expect(markRead).not.toHaveBeenCalled();

    await act(async () => {
      markUserInteraction();
    });
    await settle();
    expect(markRead).toHaveBeenCalledWith(IDS.direct, { lastReadSeq: 5 }, contextOf(ADMIN));
  });
});

describe("conversa vazia", () => {
  it("(CHAT 24.03) a 1 pra 1 sem mensagens convida a começar, com o campo pronto", async () => {
    const opened = await chatService.openDirectConversation({ userId: "user-3" }, contextOf(ADMIN));
    await render(ADMIN, opened.id);

    expect(bubbles()).toHaveLength(0);
    expect(texts()).toContain("Comece a conversa com Fernanda");
    expect(texts()).toContain("Escreva a primeira mensagem abaixo.");
    expect(field().props.editable).not.toBe(false);
    // Resposta da UX/UI à SPEC-026 (026-1): o campo abre sem foco.
    expect(field().props.autoFocus).not.toBe(true);
  });
});

describe("carregando ao abrir (CHAT 24.02; resposta da UX/UI à SPEC-026, 026-2)", () => {
  it("enquanto a conversa carrega, os balões em esqueleto: 220, 180, 250, 140 e 200, a partir da esquerda", async () => {
    const { LoadingBubbles } = require("@/features/chat/components/MessageArea");
    const { View } = require("react-native");
    jest.spyOn(chatService, "getConversation").mockReturnValue(new Promise(() => {}));
    await render(ADMIN, IDS.direct);

    const loading = renderer.root.findByType(LoadingBubbles);
    const bones = loading.findAllByType(View).filter((node) => {
      const style = Object.assign({}, ...[node.props.style].flat(2).filter(Boolean));
      return typeof style.width === "number";
    });
    const shapes = bones.map((node) => {
      const style = Object.assign({}, ...[node.props.style].flat(2).filter(Boolean));
      return [style.width, style.alignSelf];
    });

    expect(shapes).toEqual([
      [220, "flex-start"],
      [180, "flex-end"],
      [250, "flex-start"],
      [140, "flex-end"],
      [200, "flex-start"],
    ]);
    expect(texts()).toContain("Carregando mensagens…");
    jest.restoreAllMocks();
  });
});

describe("mensagem editada ou excluída em tempo real (SPEC-031, T021)", () => {
  const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
  const sendAs = (user, body) =>
    chatService.sendMessage(
      IDS.group,
      { clientMessageId: `44444444-4444-4444-8444-${String((mockUuid += 1)).padStart(12, "0")}`, body },
      contextOf(user),
    );
  const bubbleOf = (id) => bubbles().find((bubble) => bubble.props.message.id === id);

  it("(cenário 1.1) message.updated troca o texto pelo id, sem recarregar a conversa", async () => {
    const list = jest.spyOn(chatService, "listConversationMessages");
    await render(ADMIN, IDS.group);
    const sent = await sendAs(CARLOS, "Quarto 206 liberado");
    await settle();

    await act(async () => {
      await chatService.editMessage(IDS.group, sent.id, { body: "Quarto 208 liberado" }, contextOf(CARLOS));
    });
    await settle();

    expect(bubbleOf(sent.id).props.message).toMatchObject({
      body: "Quarto 208 liberado",
      editedAt: expect.any(String),
    });
    expect(bodies().filter((body) => body?.startsWith("Quarto"))).toEqual(["Quarto 208 liberado"]);
    expect(list).toHaveBeenCalledTimes(1);
  });

  it("(cenários 2.1 e 3.1) a exclusão e a remoção chegam como aviso, sem o texto", async () => {
    await render(CARLOS, IDS.group);
    const own = await sendAs(ADMIN, "Mensagem errada");
    await settle();

    await act(async () => {
      await chatService.deleteMessage(IDS.group, own.id, contextOf(ADMIN));
      await chatService.deleteMessage(IDS.group, "msg-group-3", contextOf(ADMIN));
    });
    await settle();

    expect(bubbleOf(own.id).props.message).toMatchObject({ deletion: { by: "author" } });
    expect(bubbleOf(own.id).props.message).not.toHaveProperty("body");
    expect(bubbleOf("msg-group-3").props.message.deletion.by).toBe("moderation");
  });

  it("(pesquisa, R6) ao reconectar, a página mais recente troca o que mudou sem conexão", async () => {
    await render(ADMIN, IDS.group);
    const sent = await sendAs(CARLOS, "Antes da queda");
    await settle();

    await act(async () => {
      realtimeMock.simulateMockRealtimeDrop();
    });
    await settle();
    // Sem conexão aberta, o evento não chega a este aparelho.
    await chatService.editMessage(IDS.group, sent.id, { body: "Editada na queda" }, contextOf(CARLOS));
    await settle();
    expect(bubbleOf(sent.id).props.message.body).toBe("Antes da queda");

    // A reconexão espera de 0,5 a 1 segundo (pesquisa, R15).
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 1200));
    });
    await settle();

    expect(bubbleOf(sent.id).props.message).toMatchObject({ body: "Editada na queda" });
  });
});
