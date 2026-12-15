// Telas da moderação (SPEC-031, T070, T071 e T072; CHAT 31.03, 31.04, 31.09 e
// 31.10): "Remover mensagem" só na mensagem de outra pessoa com
// `viewer.canModerateMessages`, a confirmação antes de `deleteMessage` e o
// balão "Removida pela moderação", sobre o mock de cliente do Chat. A lógica
// está em `message-moderation.test.js`.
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
const { Text } = require("react-native");
const {
  changeSectionOf,
  NOT_AUTHOR_NOTE,
  OFFLINE_ITEM_DESCRIPTION,
  OFFLINE_REMOVE_NOTICE,
  offlineNoticeOfSection,
  REMOVE_DESCRIPTION,
} = require("@/features/chat/components/MessageActions/change-sections");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { formatMessageTime } = require("@/features/chat/conversation-presentation");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { colors } = require("@/theme");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const START = Date.parse("2026-12-01T12:00:00Z");
const RAFAEL = { id: "user-9", name: "Rafael Costa", status: "active" };

const other = (changes = {}) => ({
  id: "msg-1",
  conversationId: "conv-1",
  seq: 3,
  author: RAFAEL,
  kind: "text",
  body: "Conteúdo indevido",
  createdAt: new Date(START).toISOString(),
  ...changes,
});

let renderer;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("'Remover mensagem' nas ações (CHAT 31.03 e 31.04)", () => {
  const sectionWith = (canModerateMessages, options = {}) =>
    changeSectionOf(other(), {
      viewerId: "user-1",
      viewer: { canPublish: true, canModerateMessages },
      onEdit: jest.fn(),
      onDelete: jest.fn(),
      onRemove: jest.fn(),
      ...options,
    });

  it("(cenário 3.1) quem pode remover vê o item em vermelho, com a descrição do CHAT 31.03", () => {
    const onRemove = jest.fn();
    const section = sectionWith(true, { onRemove });

    expect(section.items).toHaveLength(1);
    expect(section.items[0]).toMatchObject({
      label: "Remover mensagem",
      icon: "shield-check",
      iconColor: colors.palette.red[700],
      labelColor: colors.palette.red[700],
      description: REMOVE_DESCRIPTION,
      disabled: false,
    });
    expect(section.note).toBeUndefined();
    section.items[0].onPress(other());
    expect(onRemove).toHaveBeenCalledWith(expect.objectContaining({ id: "msg-1" }));
  });

  it("(cenário 3.2, 031-8) a descrição é a mesma para todos que podem remover", () => {
    const section = sectionWith(true);

    expect(section.items.map((item) => item.label)).toEqual(["Remover mensagem"]);
    expect(REMOVE_DESCRIPTION).toBe("Você pode remover mensagens desta conversa a qualquer momento");
    expect(section.items[0].description).toBe(REMOVE_DESCRIPTION);
  });

  it("(cenário 3.3, CHAT 31.04) sem canModerateMessages, não aparece; fica a nota", () => {
    const section = sectionWith(false);

    expect(section.items).toEqual([]);
    expect(section.note).toBe(NOT_AUTHOR_NOTE);
  });

  it("(cenário 3.6) a qualquer tempo: a mensagem antiga, sem editableUntil, também", () => {
    const section = changeSectionOf(other(), {
      viewerId: "user-1",
      viewer: { canModerateMessages: true },
      now: START + 30 * 24 * 60 * 60 * 1000,
      onRemove: jest.fn(),
    });

    expect(section.items.map((item) => item.label)).toEqual(["Remover mensagem"]);
  });

  it("(CHAT 31.15) sem conexão, aparece indisponível em cinza, sem esmaecer, e a faixa diz que volta", () => {
    const section = sectionWith(true, { isOffline: true });

    expect(section.items[0]).toMatchObject({
      disabled: true,
      dimmed: false,
      description: OFFLINE_ITEM_DESCRIPTION,
      iconColor: colors.palette.grey[500],
      labelColor: colors.palette.grey[500],
    });
    expect(offlineNoticeOfSection(section)).toBe(OFFLINE_REMOVE_NOTICE);
    expect(OFFLINE_REMOVE_NOTICE).toBe("Sem internet. Remover mensagem volta quando a internet voltar.");
    expect(offlineNoticeOfSection(sectionWith(true))).toBeNull();
  });
});

describe("balão da removida pela moderação (CHAT 31.10, T072)", () => {
  it("mostra o autor, 'Removida pela moderação' e a hora, sem o texto e sem ações", () => {
    const { body: _body, ...rest } = other();
    const removed = { ...rest, deletion: { by: "moderation", deletedAt: new Date(START).toISOString() } };
    act(() => {
      renderer = create(
        React.createElement(MessageBubble, { isOwn: false, message: removed, showAuthor: true, onLongPress: jest.fn() }),
      );
    });

    // A foto do autor (Avatar) mostra as iniciais.
    expect(texts()).toEqual(["RC", "Rafael Costa", "Removida pela moderação", formatMessageTime(removed.createdAt)]);
    expect(renderer.root.findAll((node) => node.type !== MessageBubble && node.props.onLongPress)).toHaveLength(0);
  });
});

describe("na conversa, sobre o mock", () => {
  const accountOf = (email) => {
    const account = MOCK_ACCOUNTS.find((item) => item.email === email);
    return { id: account.id, roles: [...account.roles] };
  };
  const ADMIN = accountOf("admin@sura.test");
  const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });

  beforeEach(() => {
    resetChatMock();
  });

  async function settle() {
    for (let round = 0; round < 4; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function openAs(user, conversationId) {
    mockSession.user = user;
    mockParams.id = conversationId;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  async function longPress(body) {
    const bubble = renderer.root
      .findAll((node) => node.props.onLongPress && String(node.props.accessibilityLabel).includes(body))
      .at(0);
    await act(async () => bubble.props.onLongPress());
  }

  const removeItems = () =>
    renderer.root.findAll(
      (node) => node.props.accessibilityRole === "menuitem" && node.props.accessibilityLabel === "Remover mensagem",
    );

  const button = (label) =>
    renderer.root.findAll((node) => node.props.accessibilityRole === "button" && node.props.accessibilityLabel === label).at(0);

  it("(cenários 3.1 e CHAT 31.09) o dono confirma, e o balão vira 'Removida pela moderação'", async () => {
    simulateIncomingMessage(IDS.group, CARLOS.id, "Conteúdo indevido");
    const spy = jest.spyOn(chatService, "deleteMessage");
    await openAs(ADMIN, IDS.group);
    await longPress("Conteúdo indevido");

    expect(texts()).toContain(REMOVE_DESCRIPTION);
    await act(async () => removeItems()[0].props.onPress());

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Remover a mensagem de Carlos?",
        "Ela vira “Removida pela moderação” para todos. A remoção fica registrada.",
      ]),
    );
    expect(spy).not.toHaveBeenCalled();

    await act(async () => button("Sim, remover").props.onPress());
    await settle();

    expect(spy).toHaveBeenCalledTimes(1);
    expect(texts()).not.toContain("Remover a mensagem de Carlos?");
    expect(texts()).not.toContain("Conteúdo indevido");
    expect(texts()).toContain("Removida pela moderação");
  });

  it("'Cancelar' fecha a confirmação sem chamar deleteMessage", async () => {
    simulateIncomingMessage(IDS.group, CARLOS.id, "Fica");
    const spy = jest.spyOn(chatService, "deleteMessage");
    await openAs(ADMIN, IDS.group);
    await longPress("Fica");
    await act(async () => removeItems()[0].props.onPress());

    await act(async () => button("Cancelar").props.onPress());
    await settle();

    expect(spy).not.toHaveBeenCalled();
    expect(texts()).not.toContain("Remover a mensagem de Carlos?");
    expect(texts()).toContain("Fica");
  });

  it("(cenário 3.3) o participante comum não vê 'Remover mensagem' na mensagem de outro", async () => {
    simulateIncomingMessage(IDS.group, ADMIN.id, "Mensagem do dono");
    await openAs(CARLOS, IDS.group);
    await longPress("Mensagem do dono");

    expect(removeItems()).toHaveLength(0);
  });

  it("(cenário 3.4) na conversa 1 pra 1, nem quem tem a permissão vê 'Remover mensagem'", async () => {
    simulateIncomingMessage(IDS.direct, CARLOS.id, "Oi, tudo bem?");
    await openAs(ADMIN, IDS.direct);
    await longPress("Oi, tudo bem?");

    expect(removeItems()).toHaveLength(0);
  });
});
