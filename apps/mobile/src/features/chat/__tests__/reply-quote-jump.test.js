// Cenário 3.2 e 3.3 da SPEC-030 (T086): tocar no trecho citado leva a conversa
// à mensagem original, pelo `seq` dela (o `goToMessage` da conversa, que abre
// em volta da mensagem); a original apagada mostra o aviso no lugar do trecho
// (CHAT 30.11), e a indisponível não aparece nem leva a lugar nenhum.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { OPEN_REPLY_ACTION } = require("@/features/chat/components/MessageBubble");
const MessageArea = require("@/features/chat/components/MessageArea").default;

const ORIGINAL_TEXT = "Pessoal, o hóspede do 304 pediu late checkout até as 14h.";

function replyWith(replyTo) {
  return {
    id: "m2",
    seq: 12,
    conversationId: "c1",
    body: "Combinado, vou avisar o hóspede.",
    createdAt: "2026-12-18T12:14:00.000Z",
    author: { id: "u2", name: "Ana Souza" },
    replyTo,
  };
}

const AVAILABLE = Object.freeze({
  messageId: "m1",
  seq: 3,
  author: { id: "u1", name: "Carlos Pereira" },
  kind: "text",
  excerpt: ORIGINAL_TEXT,
});

let renderer;

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .flatMap((node) => [].concat(node.props.children))
    .filter((item) => typeof item === "string");
const quotes = () => renderer.root.findAll((node) => node.props.testID === "reply-quote" && node.props.accessible);

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("salto pela citação (cenário 3.2)", () => {
  it("mostra o autor e o trecho, e o toque leva ao seq da original", () => {
    const onJump = jest.fn();
    render(React.createElement(MessageBubble, { isOwn: false, message: replyWith(AVAILABLE), onJumpToReply: onJump }));

    expect(texts()).toEqual(expect.arrayContaining(["Carlos Pereira", ORIGINAL_TEXT]));
    const [quote] = quotes();
    expect(quote.props.accessibilityRole).toBe("button");
    act(() => quote.props.onPress());
    expect(onJump).toHaveBeenCalledWith(3);
  });

  it("o leitor de tela ouve a citação e ganha a ação de ir até a original", () => {
    const onJump = jest.fn();
    render(React.createElement(MessageBubble, { isOwn: true, message: replyWith(AVAILABLE), onJumpToReply: onJump }));

    const bubble = renderer.root.find(
      (node) => Array.isArray(node.props.accessibilityActions) && typeof node.props.onAccessibilityAction === "function",
    );
    expect(bubble.props.accessibilityLabel).toContain(`Em resposta a: Carlos Pereira: ${ORIGINAL_TEXT}`);
    expect(bubble.props.accessibilityActions).toContainEqual(OPEN_REPLY_ACTION);
    act(() => bubble.props.onAccessibilityAction({ nativeEvent: { actionName: OPEN_REPLY_ACTION.name } }));
    expect(onJump).toHaveBeenCalledWith(3);
  });

  it("a área de mensagens repassa o toque ao goToMessage da conversa", () => {
    const goToMessage = jest.fn();
    render(
      React.createElement(MessageArea, {
        messages: [replyWith(AVAILABLE)],
        onJumpToReply: goToMessage,
        viewerId: "u9",
      }),
    );

    act(() => quotes()[0].props.onPress());
    expect(goToMessage).toHaveBeenCalledWith(3);
  });

  it("sem onJumpToReply (a prévia das ações), a citação aparece sem toque", () => {
    render(React.createElement(MessageBubble, { isOwn: false, message: replyWith(AVAILABLE) }));

    const [quote] = quotes();
    expect(quote.props.onPress).toBeUndefined();
  });
});

describe("original apagada (cenário 3.3; CHAT 30.11)", () => {
  it("pelo autor: \"Mensagem apagada\" no lugar do trecho, e o toque leva ao aviso na conversa", () => {
    const onJump = jest.fn();
    const replyTo = { messageId: "m1", seq: 3, deletion: { by: "author", deletedAt: "2026-12-18T12:20:00Z" } };
    render(React.createElement(MessageBubble, { isOwn: false, message: replyWith(replyTo), onJumpToReply: onJump }));

    expect(texts()).toContain("Mensagem apagada");
    expect(texts()).not.toContain(ORIGINAL_TEXT);
    act(() => quotes()[0].props.onPress());
    expect(onJump).toHaveBeenCalledWith(3);
  });

  it("pela moderação: \"Removida pela moderação\"", () => {
    const replyTo = { messageId: "m1", seq: 3, deletion: { by: "moderation", deletedAt: "2026-12-18T12:20:00Z" } };
    render(React.createElement(MessageBubble, { isOwn: false, message: replyWith(replyTo), onJumpToReply: jest.fn() }));

    expect(texts()).toContain("Removida pela moderação");
  });
});

describe("original indisponível", () => {
  it("não mostra a citação nem dá a ação de ir até ela", () => {
    render(
      React.createElement(MessageBubble, {
        isOwn: false,
        message: replyWith({ messageId: "m1", unavailable: true }),
        onJumpToReply: jest.fn(),
      }),
    );

    expect(quotes()).toHaveLength(0);
    const actionable = renderer.root.findAll((node) => Array.isArray(node.props.accessibilityActions));
    expect(actionable).toHaveLength(0);
  });
});
