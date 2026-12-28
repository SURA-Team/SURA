// Mensagem de `kind` que esta versão do aplicativo não conhece (SPEC-031,
// T075; DEC-100 q2, caso de borda do spec.md): o balão da mensagem apagada
// (CHAT 31.10), com "Mensagem não suportada nesta versão" e sem ações.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const { changeSectionOf } = require("@/features/chat/components/MessageActions/change-sections");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { formatMessageTime } = require("@/features/chat/conversation-presentation");
const { MESSAGE_NOTICE, messageNoticeOf } = require("../message-change-model");

const START = Date.parse("2026-12-04T12:00:00Z");
const BRUNO = { id: "user-2", name: "Bruno Costa", status: "active" };

// Uma enquete de uma versão futura, sem `body`.
const unknown = {
  id: "msg-9",
  conversationId: "conv-1",
  seq: 9,
  author: BRUNO,
  kind: "poll",
  createdAt: new Date(START).toISOString(),
};

let renderer;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("kind desconhecido (T075, DEC-100 q2)", () => {
  it("o modelo pede o aviso de não suportada", () => {
    expect(messageNoticeOf(unknown)).toBe(MESSAGE_NOTICE.UNSUPPORTED);
  });

  it("o balão mostra o autor, 'Mensagem não suportada nesta versão' e a hora", () => {
    act(() => {
      renderer = create(React.createElement(MessageBubble, { isOwn: false, message: unknown, showAuthor: true }));
    });

    // A foto do autor (Avatar) mostra as iniciais.
    expect(texts()).toEqual([
      "BC",
      "Bruno Costa",
      "Mensagem não suportada nesta versão",
      formatMessageTime(unknown.createdAt),
    ]);
  });

  it("sem ações: nem toque longo no balão, nem itens no menu", () => {
    act(() => {
      renderer = create(
        React.createElement(MessageBubble, { isOwn: false, message: unknown, onLongPress: jest.fn() }),
      );
    });

    expect(renderer.root.findAll((node) => node.type !== MessageBubble && node.props.onLongPress)).toHaveLength(0);
    expect(
      changeSectionOf(unknown, {
        viewerId: "user-1",
        viewer: { canPublish: true, canModerateMessages: true },
        onEdit: jest.fn(),
        onDelete: jest.fn(),
      }),
    ).toEqual({ id: "change", items: [] });
  });
});
