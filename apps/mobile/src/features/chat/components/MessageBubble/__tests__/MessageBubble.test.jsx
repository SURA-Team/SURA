// Indicador de enviada, entregue e lida no balão (SPEC-025, T024; CHAT 25.01 e
// 25.02): pelo `deliveryStatus` que o servidor devolve, só nas mensagens
// próprias já confirmadas (cenários 1.1, 1.2 e 1.3); antes da confirmação
// continuam "Enviando…", "Esperando a internet" e "Não enviada" da SPEC-024,
// sem indicador (cenário 1.4).
//
// O `eslint.config.js` dá os globais do Jest só aos testes `.js`; o caminho
// `.jsx` é o do `tasks.md` (T024).
//
// SPEC-025, T053 (DEC-085 q1; CHAT 25.04): o resumo "Lida por X de Y · toque
// para ver" abaixo da mensagem própria no grupo. T057 (CHAT 25.08 e 25.09;
// cenários 3.1 e 3.2), com o mock de cliente: no canal não há indicador, e na
// conversa em Solicitações o balão para em "entregue". O aviso do CHAT 25.09
// é da T061, que espera o merge do #160.
/* global afterEach, beforeEach, describe, expect, it, jest */
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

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

describe("resumo de leitura no grupo (T053, DEC-085 q1; CHAT 25.04)", () => {
  const SUMMARY = "Lida por 2 de 4 · toque para ver";
  const summaryButtons = () =>
    renderer.root.findAll((node) => node.props.accessibilityLabel === SUMMARY && typeof node.props.onPress === "function" && typeof node.type !== "string");

  it("abaixo da mensagem própria, com o olho; o toque abre as informações", () => {
    const onOpenInfo = jest.fn();
    renderBubble({ message: message({ deliveryStatus: "delivered", readCount: 2, recipientsCount: 4 }), onOpenInfo });

    expect(texts()).toContain(SUMMARY);
    const eye = renderer.root.findAll((node) => node.type === Icon && node.props.name === "eye");
    expect(eye).toHaveLength(1);
    expect(summaryButtons()).toHaveLength(1);

    act(() => summaryButtons()[0].props.onPress());
    expect(onOpenInfo).toHaveBeenCalledTimes(1);
  });

  it("as contagens novas trocam o texto", () => {
    const onOpenInfo = jest.fn();
    renderBubble({ message: message({ deliveryStatus: "delivered", readCount: 2, recipientsCount: 4 }), onOpenInfo });

    act(() => {
      renderer.update(
        React.createElement(MessageBubble, {
          isOwn: true,
          onOpenInfo,
          message: message({ deliveryStatus: "read", readCount: 4, recipientsCount: 4 }),
        }),
      );
    });

    expect(texts()).toContain("Lida por 4 de 4 · toque para ver");
  });

  it.each([
    ["sem as contagens (conversa 1 pra 1, canal)", { message: message({ deliveryStatus: "read" }), onOpenInfo: jest.fn() }],
    [
      "sem quem abra as informações (prévia da folha, a própria tela)",
      { message: message({ deliveryStatus: "delivered", readCount: 2, recipientsCount: 4 }) },
    ],
    [
      "na mensagem de outra pessoa",
      {
        isOwn: false,
        message: message({ author: ANA, deliveryStatus: "delivered", readCount: 2, recipientsCount: 4 }),
        onOpenInfo: jest.fn(),
      },
    ],
    [
      "antes da confirmação do servidor",
      {
        message: message({ deliveryStatus: "sent", readCount: 0, recipientsCount: 4 }),
        status: MESSAGE_STATUS.SENDING,
        onOpenInfo: jest.fn(),
      },
    ],
    [
      "sem ninguém que conte no envio",
      { message: message({ deliveryStatus: "sent", readCount: 0, recipientsCount: 0 }), onOpenInfo: jest.fn() },
    ],
  ])("não aparece %s", (_, props) => {
    renderBubble(props);

    expect(texts().some((text) => typeof text === "string" && text.startsWith("Lida por"))).toBe(false);
  });
});

describe("com o mock: canal e Solicitações (T057; cenários 3.1 e 3.2)", () => {
  const chatMock = require("@/services/chat/chat-service.mock");
  const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
  const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
  const adminAccount = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
  const ADMIN = { roles: [...adminAccount.roles], userId: adminAccount.id };
  const CARLOS = "user-2";
  const summaries = () => texts().filter((text) => typeof text === "string" && text.startsWith("Lida por"));

  beforeEach(() => chatMock.resetChatMock());

  let clientSequence = 0;

  async function sentAs(conversationId, body) {
    clientSequence += 1;
    const clientMessageId = `00000000-0000-4000-8000-${String(clientSequence).padStart(12, "0")}`;
    const sent = await chatMock.sendMessage(conversationId, { clientMessageId, body }, ADMIN);
    const { items } = await chatMock.listConversationMessages(conversationId, {}, ADMIN);

    return items.find((item) => item.id === sent.id);
  }

  it("no canal, a mensagem própria vem sem status e sem contagens: sem indicador nem resumo (CHAT 25.08)", async () => {
    const own = await sentAs(IDS.manualChannel, "Bom dia, equipe!");

    expect(own).not.toHaveProperty("deliveryStatus");
    expect(own).not.toHaveProperty("readCount");
    renderBubble({ message: own, showAuthor: true, onOpenInfo: jest.fn() });

    expect(indicators()).toHaveLength(0);
    expect(summaries()).toEqual([]);
  });

  it("em Solicitações, o colega abre sem aceitar e o balão fica em 'entregue' (CHAT 25.09)", async () => {
    chatMock.setMockConversationRequestPending(IDS.direct, CARLOS, true);
    const { id } = await sentAs(IDS.direct, "Olá, Mariana! Sou gerente do Hotel Batel.");

    chatMock.simulateRecipientRead(IDS.direct, CARLOS);
    const { items } = await chatMock.listConversationMessages(IDS.direct, {}, ADMIN);
    const own = items.find((item) => item.id === id);

    expect(own.deliveryStatus).toBe("delivered");
    expect(own).not.toHaveProperty("readCount");
    renderBubble({ message: own });
    expect(indicators()[0].props.color).toBe(DELIVERY_INDICATORS.delivered.color);
    expect(bubbleLabel()).toMatch(/, entregue$/);
  });

  it("no grupo, o mock devolve as contagens ao autor e as atualiza pela leitura (DEC-085 q1)", async () => {
    const { id } = await sentAs(IDS.group, "Pode liberar até as 14h. Já avisei a governança.");
    let own = (await chatMock.listConversationMessages(IDS.group, {}, ADMIN)).items.find((item) => item.id === id);
    expect(own).toMatchObject({ deliveryStatus: "sent", readCount: 0, recipientsCount: 3 });

    chatMock.simulateRecipientRead(IDS.group, CARLOS);
    own = (await chatMock.listConversationMessages(IDS.group, {}, ADMIN)).items.find((item) => item.id === id);
    expect(own).toMatchObject({ readCount: 1, recipientsCount: 3 });

    // Quem não é o autor não recebe as contagens (FR-007).
    const forCarlos = (
      await chatMock.listConversationMessages(IDS.group, {}, { roles: ["employee"], userId: CARLOS })
    ).items.find((item) => item.id === id);
    expect(forCarlos).not.toHaveProperty("readCount");
    expect(forCarlos).not.toHaveProperty("recipientsCount");
  });
});
