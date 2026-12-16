// Telas da exclusão de mensagens (SPEC-031, T059, T060 e T061; CHAT 31.01,
// 31.02, 31.08, 31.10 e 31.11): "Excluir" na seção de ações desta spec, a
// confirmação antes de `deleteMessage`, o balão da mensagem apagada, com autor
// e hora e sem o texto nem ações, e o fluxo inteiro na conversa, sobre o mock
// de cliente do Chat. A lógica da exclusão está em `message-delete.test.js`.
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
  OFFLINE_ITEM_DESCRIPTION,
  WINDOW_CLOSED_NOTE,
} = require("@/features/chat/components/MessageActions/change-sections");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { formatMessageTime } = require("@/features/chat/conversation-presentation");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { colors } = require("@/theme");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const MINUTE = 60 * 1000;
const START = Date.parse("2026-12-04T12:00:00Z");
const ANA = { id: "user-1", name: "Ana Lima", status: "active" };
const BRUNO = { id: "user-2", name: "Bruno Costa", status: "active" };
const VIEWER = Object.freeze({ canPublish: true, canModerateMessages: false });

const message = (changes = {}) => ({
  id: "msg-1",
  conversationId: "conv-1",
  seq: 7,
  author: ANA,
  kind: "text",
  body: "Mandei na conversa errada",
  createdAt: new Date(START).toISOString(),
  editableUntil: new Date(START + 15 * MINUTE).toISOString(),
  ...changes,
});

const deleted = (changes = {}) => {
  const { body: _body, editableUntil: _until, ...rest } = message(changes);
  return { ...rest, deletion: { by: "author", deletedAt: new Date(START + MINUTE).toISOString() } };
};

let renderer;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("'Excluir' nas ações da própria mensagem (CHAT 31.01, 31.02 e 31.11)", () => {
  const sectionAt = (target, options = {}) =>
    changeSectionOf(target, {
      viewerId: ANA.id,
      viewer: VIEWER,
      now: START + 3 * MINUTE,
      onEdit: jest.fn(),
      onDelete: jest.fn(),
      ...options,
    });

  it("(cenário 2.1) no prazo, aparece ao lado de 'Editar', em vermelho, e entrega a mensagem", () => {
    const onDelete = jest.fn();
    const section = sectionAt(message(), { onDelete });

    expect(section.items.map((item) => item.label)).toEqual(["Editar", "Excluir"]);
    const item = section.items[1];
    expect(item).toMatchObject({
      icon: "trash",
      iconColor: colors.palette.red[700],
      labelColor: colors.palette.red[700],
      disabled: false,
    });
    item.onPress(message());
    expect(onDelete).toHaveBeenCalledWith(expect.objectContaining({ id: "msg-1" }));
  });

  it("(cenário 2.2, CHAT 31.02) depois do prazo, 'Excluir' some e fica a nota", () => {
    const section = sectionAt(message(), { now: START + 15 * MINUTE });

    expect(section.items).toEqual([]);
    expect(section.note).toBe(WINDOW_CLOSED_NOTE);
  });

  it("sem poder escrever, 'Excluir' continua (N3)", () => {
    const section = sectionAt(message(), { viewer: { ...VIEWER, canPublish: false } });

    expect(section.items.map((item) => item.label)).toEqual(["Excluir"]);
  });

  it("(CHAT 31.11) sem conexão, aparece indisponível, em cinza", () => {
    const section = sectionAt(message(), { isOffline: true });

    expect(section.items[1]).toMatchObject({
      label: "Excluir",
      disabled: true,
      description: OFFLINE_ITEM_DESCRIPTION,
      labelColor: colors.palette.grey[500],
    });
  });

  it("(cenário 2.5) só a mensagem escolhida: nenhuma opção de apagar várias", () => {
    const labels = sectionAt(message()).items.map((item) => item.label);

    expect(labels.filter((label) => /exclu|apag|remov/i.test(label))).toEqual(["Excluir"]);
  });
});

describe("balão da mensagem apagada (CHAT 31.10, T061)", () => {
  function renderBubble(target, props = {}) {
    act(() => {
      renderer = create(React.createElement(MessageBubble, { isOwn: false, message: target, ...props }));
    });
  }

  it("(cenário 2.1) no grupo, mostra o autor, 'Mensagem apagada' e a hora, sem o texto", () => {
    const target = deleted({ author: BRUNO });
    renderBubble(target, { showAuthor: true });

    // A foto do autor (Avatar) mostra as iniciais.
    expect(texts()).toEqual(["BC", "Bruno Costa", "Mensagem apagada", formatMessageTime(target.createdAt)]);
    expect(texts()).not.toContain("Mandei na conversa errada");
  });

  it("a própria mensagem apagada não repete o autor; o leitor de tela diz 'Você'", () => {
    renderBubble(deleted(), { isOwn: true, showAuthor: true });

    expect(texts()).toEqual(["Mensagem apagada", formatMessageTime(message().createdAt)]);
    expect(renderer.root.findByProps({ accessible: true }).props.accessibilityLabel).toMatch(
      /^Você: Mensagem apagada\./,
    );
  });

  it("não tem ações: o toque longo não é ligado", () => {
    const onLongPress = jest.fn();
    renderBubble(deleted({ author: BRUNO }), { onLongPress });

    expect(renderer.root.findAll((node) => node.type !== MessageBubble && node.props.onLongPress)).toHaveLength(0);
  });
});

describe("na conversa, sobre o mock (cenário 2.1)", () => {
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

  async function openDelete(body, clientMessageId) {
    const sent = await chatService.sendMessage(
      IDS.group,
      { clientMessageId, body },
      { roles: CARLOS.roles, userId: CARLOS.id },
    );
    mockSession.user = CARLOS;
    mockParams.id = IDS.group;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();

    const bubble = renderer.root
      .findAll((node) => node.props.onLongPress && String(node.props.accessibilityLabel).includes(body))
      .at(0);
    await act(async () => bubble.props.onLongPress());
    const deleteItem = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: "Excluir" });
    await act(async () => deleteItem.props.onPress());

    return sent;
  }

  const button = (label) =>
    renderer.root.findAll((node) => node.props.accessibilityRole === "button" && node.props.accessibilityLabel === label).at(0);

  it("'Excluir' abre a confirmação do CHAT 31.08 sem chamar deleteMessage; confirmar troca o balão pelo aviso", async () => {
    const spy = jest.spyOn(chatService, "deleteMessage");
    await openDelete("Mandei errado", "00000000-0000-4000-8000-000000000911");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Excluir esta mensagem?",
        "Ela vira “Mensagem apagada” para todos. Não dá para desfazer.",
      ]),
    );
    expect(spy).not.toHaveBeenCalled();

    await act(async () => button("Sim, excluir").props.onPress());
    await settle();

    expect(spy).toHaveBeenCalledTimes(1);
    expect(texts()).not.toContain("Excluir esta mensagem?");
    expect(texts()).not.toContain("Mandei errado");
    expect(texts()).toContain("Mensagem apagada");
  });

  it("'Cancelar' fecha sem chamar deleteMessage, e a mensagem fica como estava", async () => {
    const spy = jest.spyOn(chatService, "deleteMessage");
    await openDelete("Fica assim", "00000000-0000-4000-8000-000000000912");

    await act(async () => button("Cancelar").props.onPress());
    await settle();

    expect(spy).not.toHaveBeenCalled();
    expect(texts()).not.toContain("Excluir esta mensagem?");
    expect(texts()).toContain("Fica assim");
  });
});
