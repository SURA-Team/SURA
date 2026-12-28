// "Informações da mensagem" na folha de ações do toque longo (SPEC-025, T043 e
// T047; CHAT 25.07; cenário 2.3): o item aparece só nas mensagens próprias em
// grupo, como seção própria depois da da SPEC-031; na mensagem de outra pessoa
// no grupo fica só a nota do frame, e na conversa 1 pra 1 e no canal, nada. O
// servidor confere de novo quem vê a lista (FR-007).
//
// O `eslint.config.js` dá os globais do Jest só aos testes `.js`; o caminho
// `.jsx` é o do `tasks.md` (T043).
/* global afterEach, beforeEach, describe, expect, it, jest */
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
const { router } = require("expo-router");
const MessageActions = require("@/features/chat/components/MessageActions").default;
const { CHANGE_SECTION_ID } = require("@/features/chat/components/MessageActions/change-sections");
const { SAVED_SECTION_ID } = require("@/features/chat/components/MessageActions/saved-sections");
const { REPLY_SECTION_ID } = require("@/features/chat/components/MessageActions/reply-section");
const {
  MESSAGE_INFO_SECTION_ID,
  messageInfoSectionOf,
} = require("@/features/chat/components/MessageActions/info-section");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { MESSAGE_INFO_ONLY_OWN_NOTE, rememberedMessageOf } = require("@/features/chat/message-info-model");
const chatMock = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

const GROUP = { id: IDS.group, type: "group" };
const DIRECT = { id: IDS.direct, type: "direct" };
const CHANNEL = { id: IDS.manualChannel, type: "channel" };

function message(changes = {}) {
  return {
    id: "msg-1",
    conversationId: IDS.group,
    seq: 1,
    kind: "text",
    author: { id: ADMIN.id, name: "Admin" },
    body: "Pode liberar até as 14h.",
    createdAt: "2026-12-16T21:12:00Z",
    ...changes,
  };
}

describe("seção 'Informações da mensagem' (T047)", () => {
  it("na própria mensagem do grupo, o item que abre as informações", () => {
    const onOpenInfo = jest.fn();
    const section = messageInfoSectionOf(message(), { conversation: GROUP, viewerId: ADMIN.id, onOpenInfo });

    expect(section.id).toBe(MESSAGE_INFO_SECTION_ID);
    expect(section.items).toEqual([
      { id: "info", icon: "info", label: "Informações da mensagem", onPress: onOpenInfo },
    ]);
    expect(section.note).toBeUndefined();
  });

  it("na mensagem de outra pessoa no grupo, sem o item e com a nota do CHAT 25.07 (cenário 2.3)", () => {
    const section = messageInfoSectionOf(message({ author: { id: "user-2", name: "Carlos" } }), {
      conversation: GROUP,
      viewerId: ADMIN.id,
      onOpenInfo: jest.fn(),
    });

    expect(section.items).toEqual([]);
    expect(section.note).toBe(MESSAGE_INFO_ONLY_OWN_NOTE);
  });

  it.each([
    ["na conversa 1 pra 1", { conversation: DIRECT }],
    ["no canal (DEC-006 q1)", { conversation: CHANNEL }],
  ])("%s, nada, nem a nota", (_, { conversation }) => {
    const section = messageInfoSectionOf(message(), { conversation, viewerId: ADMIN.id, onOpenInfo: jest.fn() });

    expect(section.items).toEqual([]);
    expect(section.note).toBeUndefined();
  });

  it("na mensagem excluída, nada", () => {
    const section = messageInfoSectionOf(message({ deletion: { kind: "deleted" } }), {
      conversation: GROUP,
      viewerId: ADMIN.id,
      onOpenInfo: jest.fn(),
    });

    expect(section.items).toEqual([]);
    expect(section.note).toBeUndefined();
  });

  it("na folha, tocar no item fecha a folha e entrega a mensagem", () => {
    const onClose = jest.fn();
    const onOpenInfo = jest.fn();
    const target = message();
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(MessageActions, {
          message: target,
          onClose,
          sections: [messageInfoSectionOf(target, { conversation: GROUP, viewerId: ADMIN.id, onOpenInfo })],
        }),
      );
    });

    act(() => renderer.root.findByProps({ accessibilityLabel: "Informações da mensagem" }).props.onPress());

    expect(onClose).toHaveBeenCalled();
    expect(onOpenInfo).toHaveBeenCalledWith(target);
    act(() => renderer.unmount());
  });
});

describe("na conversa, pelo toque longo (T043, cenário 2.3)", () => {
  let renderer;

  beforeEach(() => {
    chatMock.resetChatMock();
    resetUserActivity();
    markUserInteraction();
    router.push.mockClear();
  });

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
    realtimeClient.stop();
  });

  async function settle() {
    for (let round = 0; round < 3; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function openConversation(conversationId) {
    mockSession.user = ADMIN;
    mockParams.id = conversationId;
    realtimeClient.start(contextOf(ADMIN));
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  async function longPress(body) {
    const bubble = renderer.root
      .findAllByType(MessageBubble)
      .find((node) => node.props.message?.body === body && node.props.onLongPress);
    await act(async () => bubble.props.onLongPress());
  }

  const sheet = () => renderer.root.findByType(MessageActions);
  const sectionIds = () => sheet().props.sections.map((section) => section.id);
  const infoItems = () => renderer.root.findAll((node) => node.props.accessibilityLabel === "Informações da mensagem");
  const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

  it("a própria mensagem no grupo tem o item, depois da seção da SPEC-031, e ele abre a tela", async () => {
    await openConversation(IDS.group);
    await longPress("Pode liberar até as 14h.");

    // No menu único da SPEC-034 (T070), as seções dela vêm antes.
    // "Responder" (SPEC-030, CHAT 30.01) fica no alto.
    expect(sectionIds()).toEqual([REPLY_SECTION_ID, SAVED_SECTION_ID, CHANGE_SECTION_ID, MESSAGE_INFO_SECTION_ID]);
    expect(infoItems().length).toBeGreaterThan(0);

    await act(async () => infoItems()[0].props.onPress());

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/messages/msg-group-2/info`);
    expect(rememberedMessageOf("msg-group-2")).toMatchObject({ body: "Pode liberar até as 14h." });
  });

  it("a mensagem de outra pessoa no grupo não tem o item (CHAT 25.07)", async () => {
    await openConversation(IDS.group);
    await longPress("Anotado ✅");

    expect(infoItems()).toHaveLength(0);
    const infoSection = sheet().props.sections.find((section) => section.id === MESSAGE_INFO_SECTION_ID);
    expect(infoSection.items).toEqual([]);
    expect(infoSection.note).toBe(MESSAGE_INFO_ONLY_OWN_NOTE);
    expect(texts()).not.toContain("Informações da mensagem");
  });

  it("a própria mensagem na conversa 1 pra 1 não tem o item", async () => {
    await openConversation(IDS.direct);
    const own = (await chatMock.listConversationMessages(IDS.direct, {}, contextOf(ADMIN))).items.find(
      (item) => item.author.id === ADMIN.id && !item.deletion,
    );
    await longPress(own.body);

    expect(infoItems()).toHaveLength(0);
    const infoSection = sheet().props.sections.find((section) => section.id === MESSAGE_INFO_SECTION_ID);
    expect(infoSection).toEqual({ id: MESSAGE_INFO_SECTION_ID, items: [] });
  });
});
