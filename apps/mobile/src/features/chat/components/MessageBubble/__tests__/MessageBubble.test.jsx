// Indicador de enviada, entregue e lida no balão (SPEC-025, T024; CHAT 25.01 e
// 25.02): pelo `deliveryStatus` que o servidor devolve, só nas mensagens
// próprias já confirmadas (cenários 1.1, 1.2 e 1.3); antes da confirmação
// continuam "Enviando…", "Esperando a internet" e "Não enviada" da SPEC-024,
// sem indicador (cenário 1.4).
//
// O `eslint.config.js` dá os globais do Jest só aos testes `.js`; o caminho
// `.jsx` é o do `tasks.md` (T024).
/* global afterEach, describe, expect, it, jest */
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Pressable, Text, View } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { DELIVERY_INDICATORS } = require("@/features/chat/components/MessageBubble");
const { MESSAGE_STATUS } = require("@/features/chat/message-model");

const VOCE = { id: "user-1", name: "Admin", status: "active" };
const ANA = { id: "user-2", name: "Ana Souza", status: "active" };

let renderer;

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

function message(changes = {}) {
  return {
    id: "msg-1",
    conversationId: "conv-1",
    seq: 1,
    author: VOCE,
    kind: "text",
    body: "Te mandei a escala por e-mail.",
    createdAt: "2026-12-16T13:20:00Z",
    ...changes,
  };
}

function renderBubble(props) {
  act(() => {
    renderer = create(React.createElement(MessageBubble, { isOwn: true, ...props }));
  });
}

const indicators = () => renderer.root.findAll((node) => node.type === Icon && node.props.testID === "delivery-indicator");
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const bubbleLabel = () =>
  renderer.root.findAll((node) => (node.type === View || node.type === Pressable) && node.props.accessible)[0].props
    .accessibilityLabel;

describe("indicador do status no balão próprio (T024)", () => {
  it("enviada: um check ao lado da hora, e o leitor de tela diz 'enviada' (cenário 1.1)", () => {
    renderBubble({ message: message({ deliveryStatus: "sent" }) });

    expect(indicators()).toHaveLength(1);
    expect(indicators()[0].props.name).toBe("check-thin");
    expect(indicators()[0].props.color).toBe(DELIVERY_INDICATORS.sent.color);
    expect(bubbleLabel()).toMatch(/, enviada$/);
  });

  it("entregue: dois checks no tom do balão (cenário 1.2)", () => {
    renderBubble({ message: message({ deliveryStatus: "delivered" }) });

    expect(indicators()[0].props.name).toBe("check-check");
    expect(indicators()[0].props.color).toBe(DELIVERY_INDICATORS.delivered.color);
    expect(bubbleLabel()).toMatch(/, entregue$/);
  });

  it("lida: dois checks verdes (cenário 1.3; CHAT 25.03)", () => {
    renderBubble({ message: message({ deliveryStatus: "read" }) });

    expect(indicators()[0].props.name).toBe("check-check");
    expect(indicators()[0].props.color).toBe("#81CF92");
    expect(bubbleLabel()).toMatch(/, lida$/);
  });

  it("o status novo troca o indicador sem outra mudança na mensagem", () => {
    renderBubble({ message: message({ deliveryStatus: "delivered" }) });
    act(() => {
      renderer.update(React.createElement(MessageBubble, { isOwn: true, message: message({ deliveryStatus: "read" }) }));
    });

    expect(indicators()[0].props.color).toBe(DELIVERY_INDICATORS.read.color);
  });

  it("a mensagem editada mantém 'editada', a hora e o indicador", () => {
    renderBubble({ message: message({ deliveryStatus: "read", editedAt: "2026-12-16T13:21:00Z" }) });

    expect(texts()).toContain("editada");
    expect(indicators()).toHaveLength(1);
  });
});

describe("sem indicador", () => {
  it("na mensagem de outra pessoa, mesmo com o campo", () => {
    renderBubble({ isOwn: false, message: message({ author: ANA, deliveryStatus: "read" }) });

    expect(indicators()).toHaveLength(0);
    expect(bubbleLabel()).not.toMatch(/lida/);
  });

  it("sem `deliveryStatus` (canal, CHAT 25.08) ou com valor desconhecido", () => {
    renderBubble({ message: message() });
    expect(indicators()).toHaveLength(0);

    act(() => {
      renderer.update(React.createElement(MessageBubble, { isOwn: true, message: message({ deliveryStatus: "seen" }) }));
    });
    expect(indicators()).toHaveLength(0);
  });

  it("na mensagem excluída, que mostra o aviso (caso de borda da SPEC-031)", () => {
    renderBubble({
      message: message({ body: undefined, deletion: { by: "author", deletedAt: "2026-12-16T13:22:00Z" } }),
    });

    expect(indicators()).toHaveLength(0);
  });
});

describe("antes da confirmação do servidor, os estados da SPEC-024 (cenário 1.4; CHAT 25.02)", () => {
  it("'Enviando…' no lugar da hora, sem indicador", () => {
    renderBubble({ message: message({ deliveryStatus: "sent" }), status: MESSAGE_STATUS.SENDING });

    expect(texts()).toContain("Enviando…");
    expect(indicators()).toHaveLength(0);
  });

  it("'Esperando a internet', sem indicador", () => {
    renderBubble({ message: message(), status: MESSAGE_STATUS.WAITING });

    expect(texts()).toContain("Esperando a internet");
    expect(indicators()).toHaveLength(0);
  });

  it("'Não enviada' com 'Tentar novamente', sem indicador", () => {
    renderBubble({ message: message(), status: MESSAGE_STATUS.FAILED, canRetry: true, onRetry: jest.fn() });

    expect(texts()).toEqual(expect.arrayContaining(["Não enviada", "Tentar novamente"]));
    expect(indicators()).toHaveLength(0);
  });
});
