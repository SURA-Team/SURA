// Prévia da mensagem que chega em tempo real sem os símbolos de marcação
// (SPEC-032, T086; cenário 1.7, CHAT 32.04). O `message.created` traz `body`
// como foi escrito; a lista monta a prévia como o servidor: limpa a marcação
// e só depois corta em 200 pontos de código, sem esperar recarregar.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };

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
    useLocalSearchParams: () => ({}),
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
const chatService = require("@/services/chat/chat-service");
const { CHAT_MESSAGE_PREVIEW_MAX_LENGTH } = require("@/services/chat/chat-types");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

// Símbolos do dialeto que não podem sobrar na prévia (FR-002).
const MARKUP = /\*\*|~~|`|\]\(|^- /m;

let renderer;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function renderList(user) {
  mockSession.user = user;
  realtimeClient.start(contextOf(user));
  await act(async () => {
    renderer = create(React.createElement(ConversationListScreen));
  });
  await settle();
}

const rowOf = (id) =>
  renderer.root.findAllByType(ConversationRow).find((row) => row.props.conversation.id === id);
const textsOf = (node) => node.findAllByType(Text).map((text) => text.props.children);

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

describe("prévia da mensagem em tempo real (T086, cenário 1.7)", () => {
  it("mostra a mensagem que chegou sem os símbolos, sem recarregar a lista", async () => {
    await renderList(ADMIN);
    const listConversations = jest.spyOn(chatService, "listConversations");

    await act(async () => {
      simulateIncomingMessage(
        IDS.otherOwnerGroup,
        "user-6",
        "**Escala** _nova_ ~~velha~~ `B2`\n- item\nveja [aqui](https://sura.test/a)",
      );
    });
    await settle();

    const lastMessage = rowOf(IDS.otherOwnerGroup).props.conversation.lastMessage;
    expect(lastMessage.body).toBe("Escala nova velha B2\nitem\nveja aqui");
    expect(lastMessage.body).not.toMatch(MARKUP);
    expect(listConversations).not.toHaveBeenCalled();
  });

  it("limpa antes do corte de 200, para um '**' no ponto do corte não aparecer", async () => {
    await renderList(ADMIN);
    const before = "a".repeat(CHAT_MESSAGE_PREVIEW_MAX_LENGTH - 1);

    await act(async () => {
      simulateIncomingMessage(IDS.otherOwnerGroup, "user-6", `${before}**bc**`);
    });
    await settle();

    const { body } = rowOf(IDS.otherOwnerGroup).props.conversation.lastMessage;
    expect(body).toBe(`${before}b`);
    expect(Array.from(body)).toHaveLength(CHAT_MESSAGE_PREVIEW_MAX_LENGTH);
  });

  it("mantém como escrito o que não é marcação do dialeto", async () => {
    await renderList(ADMIN);

    await act(async () => {
      simulateIncomingMessage(IDS.otherOwnerGroup, "user-6", "# Título\n5 * 3");
    });
    await settle();

    expect(textsOf(rowOf(IDS.otherOwnerGroup)).join("\n")).toContain("# Título\n5 * 3");
  });
});
