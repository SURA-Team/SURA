// "Informações da mensagem" (SPEC-025, T042, T048 e T049; cenários 2.1 e 2.2),
// sobre o mock de cliente do Chat e o mock da conexão em tempo real:
// - carregando (CHAT 25.06), "Lida por" e "Entregue a" com as horas (CHAT
//   25.05) e, abaixo, "Ainda não recebeu", sem ícone nem hora (DEC-085 q2);
// - o erro com "Tentar de novo" (CHAT 25.10, DEC-054 q1);
// - sem conexão: a lista mantida com o aviso (CHAT 25.11) e o aviso sem lista
//   (CHAT 25.12, DEC-054 q2);
// - `receipt.updated` atualiza a linha de quem leu (cenário 2.2).
//
// O `eslint.config.js` dá os globais do Jest só aos testes `.js`; o caminho
// `.jsx` é o do `tasks.md` (T042).
/* global afterEach, beforeEach, describe, expect, it, jest */
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined, messageId: undefined };
const mockNetwork = {
  state: { isConnected: true, isInternetReachable: true },
  listeners: new Set(),
  emit(isConnected) {
    this.state = { isConnected, isInternetReachable: isConnected };
    for (const listener of [...this.listeners]) listener(this.state);
  },
};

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
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ ...mockNetwork.state })),
  addNetworkStateListener: jest.fn((listener) => {
    mockNetwork.listeners.add(listener);
    return { remove: () => mockNetwork.listeners.delete(listener) };
  }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const {
  MESSAGE_INFO_ERROR_TITLE,
  MESSAGE_INFO_OFFLINE_DESCRIPTION,
  MESSAGE_INFO_OFFLINE_TITLE,
} = require("@/features/chat/components/MessageInfo");
const {
  formatReceiptTime,
  MESSAGE_INFO_FOOTER,
  MESSAGE_INFO_OFFLINE_NOTICE,
  rememberMessageForInfo,
} = require("@/features/chat/message-info-model");
const chatService = require("@/services/chat/chat-service");
const chatMock = require("@/services/chat/chat-service.mock");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const MessageInfoScreen = require("../../../../../app/chat/[id]/messages/[messageId]/info").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });
// Participantes do grupo do mock, além do autor.
const CARLOS = "user-2";
const FERNANDA = "user-3";

let renderer;
let sentMessage;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function onServer(change) {
  await act(async () => {
    change();
  });
  await settle();
}

async function sendInGroup(body) {
  const sent = await chatMock.sendMessage(
    IDS.group,
    { clientMessageId: "00000000-0000-4000-8000-000000000001", body },
    contextOf(ADMIN),
  );
  const { items } = await chatMock.listConversationMessages(IDS.group, {}, contextOf(ADMIN));

  return items.find((item) => item.id === sent.id);
}

async function openInfo(message) {
  mockSession.user = ADMIN;
  mockParams.id = IDS.group;
  mockParams.messageId = message.id;
  rememberMessageForInfo(message);
  realtimeClient.start(contextOf(ADMIN));
  await act(async () => {
    renderer = create(React.createElement(MessageInfoScreen));
  });
  await settle();
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .map((node) => node.props.children)
    .filter((child) => typeof child === "string");
const rowOf = (name) =>
  renderer.root.findAll(
    (node) => typeof node.props.accessibilityLabel === "string" && node.props.accessibilityLabel.startsWith(`${name},`) && node.props.accessible,
  )[0];
const pressRetry = async () => {
  const button = renderer.root.findAll(
    (node) => node.props.accessibilityLabel === "Tentar de novo" && typeof node.props.onPress === "function",
  )[0];
  await act(async () => button.props.onPress());
  await settle();
};

beforeEach(async () => {
  chatMock.resetChatMock();
  resetUserActivity();
  markUserInteraction();
  mockNetwork.state = { isConnected: true, isInternetReachable: true };
  mockNetwork.listeners.clear();
  sentMessage = await sendInGroup("Pode liberar até as 14h. Já avisei a governança.");
});

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
});

describe("carregando (CHAT 25.06)", () => {
  it("'LIDA POR' e 'ENTREGUE A' com linhas em esqueleto, e a mensagem no topo", async () => {
    jest.spyOn(chatService, "getMessageInfo").mockImplementation(() => new Promise(() => {}));

    await openInfo(sentMessage);

    expect(texts()).toEqual(expect.arrayContaining(["Informações da mensagem", "LIDA POR", "ENTREGUE A"]));
    expect(renderer.root.findAllByProps({ testID: "message-info-loading-row" }).length).toBeGreaterThanOrEqual(3);
    expect(renderer.root.findAllByType(MessageBubble)[0].props.message.body).toBe(sentMessage.body);
  });
});

describe("preenchida (CHAT 25.05; cenário 2.1; DEC-085 q2)", () => {
  it("a seta do Voltar é roxa, como nas outras telas do Chat (AJUSTE-033)", async () => {
    await openInfo(sentMessage);
    const arrow = renderer.root.findAllByType(Icon).find((node) => node.props.name === "arrow-left");

    expect(arrow.props.color).toBe("#4A45C0");
  });

  it("'Lida por', 'Entregue a' com o ícone e a hora, e 'Ainda não recebeu' sem ícone nem hora", async () => {
    chatMock.simulateRecipientRead(IDS.group, CARLOS);
    chatMock.simulateRecipientDelivery(IDS.group, FERNANDA);
    const info = await chatMock.getMessageInfo(IDS.group, sentMessage.id, contextOf(ADMIN));
    const carlos = info.recipients.find((item) => item.profile.id === CARLOS);
    const fernanda = info.recipients.find((item) => item.profile.id === FERNANDA);
    const pending = info.recipients.find((item) => !item.deliveredAt);

    await openInfo(sentMessage);

    const shown = texts();
    expect(shown).toEqual(
      expect.arrayContaining(["LIDA POR · 1", "ENTREGUE A · 1", "AINDA NÃO RECEBEU · 1", MESSAGE_INFO_FOOTER]),
    );
    // "Ainda não recebeu" fica abaixo das outras duas.
    expect(shown.indexOf("AINDA NÃO RECEBEU · 1")).toBeGreaterThan(shown.indexOf("ENTREGUE A · 1"));
    expect(shown.indexOf("ENTREGUE A · 1")).toBeGreaterThan(shown.indexOf("LIDA POR · 1"));

    const readRow = rowOf(carlos.profile.name);
    expect(readRow.findAllByType(Text).map((node) => node.props.children)).toContain(formatReceiptTime(carlos.readAt));
    expect(readRow.findByType(Icon).props.name).toBe("check-check");
    expect(readRow.props.accessibilityLabel).toBe(`${carlos.profile.name}, lida ${formatReceiptTime(carlos.readAt)}`);

    const deliveredRow = rowOf(fernanda.profile.name);
    expect(deliveredRow.findAllByType(Text).map((node) => node.props.children)).toContain(
      formatReceiptTime(fernanda.deliveredAt),
    );

    const pendingRow = rowOf(pending.profile.name);
    expect(pendingRow.findAllByType(Icon)).toHaveLength(0);
    const pendingTexts = pendingRow.findAllByType(Text).map((node) => node.props.children);
    expect(pendingTexts).toContain(pending.profile.name);
    expect(pendingTexts.some((text) => /\d{2}:\d{2}/.test(String(text)))).toBe(false);
  });

  it("'Hoje, 21:13' no dia e a divisão de data nos outros dias", () => {
    const now = new Date(2026, 11, 16, 22, 0);

    expect(formatReceiptTime(new Date(2026, 11, 16, 21, 13).toISOString(), now)).toBe("Hoje, 21:13");
    expect(formatReceiptTime(new Date(2026, 11, 15, 9, 5).toISOString(), now)).toBe("Ontem, 09:05");
  });

  it("seção sem pessoas não aparece", async () => {
    await openInfo(sentMessage);

    expect(texts()).toContain("AINDA NÃO RECEBEU · 3");
    expect(texts().some((text) => text.startsWith("LIDA POR"))).toBe(false);
    expect(texts().some((text) => text.startsWith("ENTREGUE A"))).toBe(false);
  });
});

describe("atualização em tempo real (cenário 2.2)", () => {
  it("quem lê passa para 'Lida por' sem recarregar a tela", async () => {
    chatMock.simulateRecipientDelivery(IDS.group, CARLOS);
    await openInfo(sentMessage);
    expect(texts()).toContain("ENTREGUE A · 1");
    const getInfo = jest.spyOn(chatService, "getMessageInfo");

    await onServer(() => chatMock.simulateRecipientRead(IDS.group, CARLOS));

    expect(texts()).toContain("LIDA POR · 1");
    expect(texts().some((text) => text.startsWith("ENTREGUE A"))).toBe(false);
    expect(getInfo).not.toHaveBeenCalled();
  });
});

describe("erro ao carregar (CHAT 25.10, DEC-054 q1)", () => {
  it("o cartão com 'Tentar de novo', que busca de novo", async () => {
    chatMock.setChatMessageInfoMockScenario(chatMock.CHAT_MESSAGE_INFO_MOCK_SCENARIOS.ERROR);
    await openInfo(sentMessage);

    expect(texts()).toEqual(expect.arrayContaining([MESSAGE_INFO_ERROR_TITLE, "Confira sua internet e tente novamente."]));

    chatMock.setChatMessageInfoMockScenario(null);
    await pressRetry();

    expect(texts()).not.toContain(MESSAGE_INFO_ERROR_TITLE);
    expect(texts()).toContain("AINDA NÃO RECEBEU · 3");
  });
});

describe("sem conexão (DEC-054 q2)", () => {
  it("com a lista já carregada, ela fica com o aviso e é buscada de novo ao reconectar (CHAT 25.11)", async () => {
    await openInfo(sentMessage);
    expect(texts()).toContain("AINDA NÃO RECEBEU · 3");

    await onServer(() => {
      mockNetwork.emit(false);
      realtimeMock.simulateMockRealtimeDrop();
    });
    expect(texts()).toEqual(expect.arrayContaining([MESSAGE_INFO_OFFLINE_NOTICE, "AINDA NÃO RECEBEU · 3"]));

    // A leitura acontece sem conexão: o recibo se perde.
    await onServer(() => chatMock.simulateRecipientRead(IDS.group, CARLOS));
    expect(texts()).not.toContain("LIDA POR · 1");

    await onServer(() => mockNetwork.emit(true));

    expect(texts()).not.toContain(MESSAGE_INFO_OFFLINE_NOTICE);
    expect(texts()).toContain("LIDA POR · 1");
  });

  it("sem lista carregada, o aviso com 'Tentar de novo' (CHAT 25.12)", async () => {
    const offline = Object.assign(new Error("Sem conexão"), { code: "NETWORK_ERROR", status: 0 });
    const getInfo = jest.spyOn(chatService, "getMessageInfo").mockRejectedValueOnce(offline);

    await openInfo(sentMessage);

    expect(texts()).toEqual(expect.arrayContaining([MESSAGE_INFO_OFFLINE_TITLE, MESSAGE_INFO_OFFLINE_DESCRIPTION]));

    getInfo.mockRestore();
    await pressRetry();

    expect(texts()).not.toContain(MESSAGE_INFO_OFFLINE_TITLE);
    expect(texts()).toContain("AINDA NÃO RECEBEU · 3");
  });
});
