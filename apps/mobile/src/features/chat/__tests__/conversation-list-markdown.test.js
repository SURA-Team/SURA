// Lista de conversas sem os símbolos de marcação (SPEC-032, T020; cenário
// 1.7, CHAT 32.04). O servidor monta `lastMessage.body` com a marcação já
// tirada, e a linha o mostra como veio, sem ler de novo. No mock de cliente,
// a prévia vem sem os símbolos, como no servidor: a limpeza vem antes do corte
// de 200 pontos de código.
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
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const chatService = require("@/services/chat/chat-service");
const { CHAT_MESSAGE_PREVIEW_MAX_LENGTH } = require("@/services/chat/chat-types");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

// Símbolos do dialeto que não podem sobrar na prévia (FR-002).
const MARKUP = /\*\*|~~|`|\]\(|^- /m;

let renderer;

async function render(user = ADMIN) {
  mockSession.user = user;
  await act(async () => {
    renderer = create(React.createElement(ConversationListScreen));
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

const rowOf = (id) =>
  renderer.root.findAllByType(ConversationRow).find((row) => row.props.conversation.id === id);
const textsOf = (node) => node.findAllByType(Text).map((text) => text.props.children);

async function lastMessageOf(conversationId, user = ADMIN) {
  const { items } = await chatService.listConversations({}, contextOf(user));
  return items.find((item) => item.id === conversationId).lastMessage;
}

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("linha da lista de conversas (cenário 1.7, CHAT 32.04)", () => {
  it("mostra a última mensagem formatada do mock sem os símbolos", async () => {
    await render(ADMIN);

    expect(textsOf(rowOf(IDS.otherOwnerGroup))).toContain(
      "Rafael Costa: Combinado! Já li o manual.",
    );
  });

  it("mostra lastMessage.body como veio do servidor, sem ler de novo", async () => {
    // O servidor tira a marcação; o que sobrou, como o `*` escapado ou
    // "5 * 3", é texto e fica como está.
    const body = "preço *promo* hoje, 5 * 3 = 15, nome_do_arquivo.txt";
    jest.spyOn(chatService, "listConversations").mockResolvedValue({
      items: [
        {
          id: "conv-a",
          type: "direct",
          readOnly: false,
          counterpart: { id: "user-2", name: "Carlos Menezes", active: true },
          lastActivityAt: "2026-12-01T12:00:00Z",
          lastMessage: {
            id: "msg-a",
            seq: 1,
            authorId: "user-2",
            authorName: "Carlos Menezes",
            body,
            createdAt: "2026-12-01T12:00:00Z",
          },
          lastSeq: 1,
          hasUnread: false,
          viewer: { role: "member", canPublish: true, canManageParticipants: false, canLeave: true },
        },
      ],
      nextCursor: null,
    });

    await render(ADMIN);

    expect(textsOf(rowOf("conv-a"))).toContain(body);
  });
});

describe("prévia da última mensagem no mock de cliente", () => {
  it("vem sem os símbolos dos seis formatos e com as quebras de linha", async () => {
    await chatService.sendMessage(
      IDS.group,
      {
        clientMessageId: "11111111-1111-4111-8111-111111111111",
        body: "**Escala** _nova_ ~~velha~~ `B2`\n- item\n1. passo\nveja [aqui](https://sura.test/a)",
      },
      contextOf(ADMIN),
    );

    const preview = await lastMessageOf(IDS.group);

    expect(preview.body).toBe("Escala nova velha B2\nitem\n1. passo\nveja aqui");
    expect(preview.body).not.toMatch(MARKUP);
  });

  it("tira a marcação antes do corte, para um '**' no ponto do corte não aparecer", async () => {
    const before = "a".repeat(CHAT_MESSAGE_PREVIEW_MAX_LENGTH - 1);
    await chatService.sendMessage(
      IDS.group,
      { clientMessageId: "22222222-2222-4222-8222-222222222222", body: `${before}**bc**` },
      contextOf(ADMIN),
    );

    const preview = await lastMessageOf(IDS.group);

    expect(preview.body).toBe(`${before}b`);
    expect(Array.from(preview.body)).toHaveLength(CHAT_MESSAGE_PREVIEW_MAX_LENGTH);
  });

  it("mantém como escrito o que não é marcação do dialeto", async () => {
    await chatService.sendMessage(
      IDS.group,
      { clientMessageId: "33333333-3333-4333-8333-333333333333", body: "# Título\n> citação\n5 * 3" },
      contextOf(ADMIN),
    );

    expect((await lastMessageOf(IDS.group)).body).toBe("# Título\n> citação\n5 * 3");
  });
});
