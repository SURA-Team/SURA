// Mock de cliente e mock da conexão do Chat para os recibos (SPEC-025, T003 e
// T004), pelo Contrato OpenAPI de Chat 0.5.0 e pelo Contrato WebSocket do
// Chat: `deliveryStatus` só nas mensagens do autor, fora dos canais;
// `getMessageInfo` com 200, 404, 409, 503 e a demora; a leitura escondida em
// Solicitações com `viewer.awaitingCounterpartAcceptance` (DEC-015 q6);
// `confirmDelivery` pela conexão e `receipt.updated` só ao autor, em lotes de
// até 100.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const chatMock = require("../chat/chat-service.mock");
const { CHAT_ERROR_CODES } = require("../chat/chat-types");
const {
  MockRealtimeSocket,
  publishMockReceiptUpdated,
  RECEIPT_ITEMS_PER_EVENT,
} = require("../chat/realtime/realtime-client.mock");
const { ApiRequestError } = require("../http/errors");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("../mocks/fixtures/chat-fixtures");

const adminAccount = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = { roles: [...adminAccount.roles], userId: adminAccount.id };
const CARLOS = { roles: ["employee"], userId: "user-2" };
const FERNANDA = { roles: ["employee"], userId: "user-3" };

let uuid = 0;
const sockets = [];
const nextUuid = () => {
  uuid += 1;
  return `00000000-0000-4000-8000-${String(uuid).padStart(12, "0")}`;
};

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

async function expectApiError(promise, { status, code }) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject({ status, code });
}

/** Abre uma conexão do mock e guarda os eventos recebidos. */
async function connect(context) {
  const ticket = await chatMock.createRealtimeTicket(context);
  const socket = new MockRealtimeSocket(ticket.url);
  socket.events = [];
  socket.onmessage = (message) => socket.events.push(JSON.parse(message.data));
  sockets.push(socket);
  await flush();

  return socket;
}

const send = (context, conversationId, body) =>
  chatMock.sendMessage(conversationId, { clientMessageId: nextUuid(), body }, context);

beforeEach(() => {
  chatMock.resetChatMock();
});

afterEach(() => {
  for (const socket of sockets.splice(0)) socket.close();
});

describe("deliveryStatus em Message (T003)", () => {
  it("só nas mensagens do autor, na conversa 1 pra 1 e no grupo", async () => {
    const direct = await chatMock.listConversationMessages(IDS.direct, {}, ADMIN);
    const own = direct.items.find((item) => item.author.id === ADMIN.userId);
    const others = direct.items.filter((item) => item.author.id !== ADMIN.userId);

    expect(own.deliveryStatus).toBe("read");
    for (const item of others) expect(item).not.toHaveProperty("deliveryStatus");

    const group = await chatMock.listConversationMessages(IDS.group, {}, ADMIN);
    expect(group.items.find((item) => item.author.id === ADMIN.userId).deliveryStatus).toBe("read");
  });

  it("nunca no canal (DEC-006 q1)", async () => {
    const channel = await chatMock.listConversationMessages(IDS.manualChannel, {}, ADMIN);

    expect(channel.items[0].author.id).toBe(ADMIN.userId);
    expect(channel.items[0]).not.toHaveProperty("deliveryStatus");
  });

  it("o envio devolve 'sent'; a entrega e a leitura do colega mudam o status", async () => {
    const message = await send(ADMIN, IDS.direct, "Te mandei a escala.");
    expect(message.deliveryStatus).toBe("sent");

    await chatMock.listConversations({}, CARLOS);
    let [info] = (await chatMock.listConversationMessages(IDS.direct, {}, ADMIN)).items.slice(-1);
    expect(info.deliveryStatus).toBe("delivered");

    await chatMock.markConversationRead(IDS.direct, { lastReadSeq: message.seq }, CARLOS);
    [info] = (await chatMock.listConversationMessages(IDS.direct, {}, ADMIN)).items.slice(-1);
    expect(info.deliveryStatus).toBe("read");
  });

  it("no grupo, 'lida' só quando todos os participantes leram (FR-008)", async () => {
    const message = await send(ADMIN, IDS.group, "Aviso para todos.");
    let info = await chatMock.getMessageInfo(IDS.group, message.id, ADMIN);
    const [last, ...others] = info.recipients.map((item) => item.profile.id);
    expect(others.length).toBeGreaterThan(0);

    for (const userId of others) chatMock.simulateRecipientRead(IDS.group, userId);
    info = await chatMock.getMessageInfo(IDS.group, message.id, ADMIN);
    expect(info.deliveryStatus).toBe("sent");

    chatMock.simulateRecipientDelivery(IDS.group, last);
    info = await chatMock.getMessageInfo(IDS.group, message.id, ADMIN);
    expect(info.deliveryStatus).toBe("delivered");

    chatMock.simulateRecipientRead(IDS.group, last);
    info = await chatMock.getMessageInfo(IDS.group, message.id, ADMIN);
    expect(info.deliveryStatus).toBe("read");
  });
});

describe("getMessageInfo (T003)", () => {
  it("200: participantes do envio, primeiro os que leram, depois os que receberam, por fim os que não receberam", async () => {
    const message = await send(ADMIN, IDS.group, "Quem leu?");
    chatMock.simulateRecipientDelivery(IDS.group, FERNANDA.userId);
    chatMock.simulateRecipientRead(IDS.group, CARLOS.userId);

    const info = await chatMock.getMessageInfo(IDS.group, message.id, ADMIN);

    expect(info).toMatchObject({ messageId: message.id, conversationId: IDS.group, seq: message.seq });
    const ids = info.recipients.map((item) => item.profile.id);
    expect(ids.slice(0, 2)).toEqual([CARLOS.userId, FERNANDA.userId]);
    expect(ids).not.toContain(ADMIN.userId);
    for (const pending of info.recipients.slice(2)) expect(pending).not.toHaveProperty("deliveredAt");
    expect(info.recipients[0]).toEqual({
      profile: expect.objectContaining({ id: CARLOS.userId }),
      deliveredAt: expect.any(String),
      readAt: expect.any(String),
    });
    expect(info.recipients[1]).not.toHaveProperty("readAt");
  });

  it("404 MESSAGE_NOT_FOUND para mensagem inexistente e para a excluída", async () => {
    await expectApiError(chatMock.getMessageInfo(IDS.group, "msg-nao-existe", ADMIN), {
      status: 404,
      code: "MESSAGE_NOT_FOUND",
    });

    const message = await send(ADMIN, IDS.group, "Vou apagar.");
    await chatMock.deleteMessage(IDS.group, message.id, ADMIN);
    await expectApiError(chatMock.getMessageInfo(IDS.group, message.id, ADMIN), {
      status: 404,
      code: "MESSAGE_NOT_FOUND",
    });
  });

  it("404 CONVERSATION_NOT_FOUND para quem não participa", async () => {
    await expectApiError(chatMock.getMessageInfo("conv-nao-existe", "msg-group-2", ADMIN), {
      status: 404,
      code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
    });
  });

  it("409 para mensagem de outro autor (FR-007) e para canal", async () => {
    await expectApiError(chatMock.getMessageInfo(IDS.group, "msg-group-1", ADMIN), {
      status: 409,
      code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
    });
    await expectApiError(chatMock.getMessageInfo(IDS.manualChannel, "msg-channel-1", ADMIN), {
      status: 409,
      code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
    });
  });

  it("503 com a variação 'error' e, com 'slow', a resposta demora", async () => {
    chatMock.setChatMessageInfoMockScenario(chatMock.CHAT_MESSAGE_INFO_MOCK_SCENARIOS.ERROR);
    await expectApiError(chatMock.getMessageInfo(IDS.group, "msg-group-2", ADMIN), {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });

    chatMock.setChatMessageInfoMockScenario(chatMock.CHAT_MESSAGE_INFO_MOCK_SCENARIOS.SLOW);
    await expect(chatMock.getMessageInfo(IDS.group, "msg-group-2", ADMIN)).resolves.toMatchObject({
      deliveryStatus: "read",
    });
  });
});

describe("Solicitações (DEC-015 q6; decisões D4 e D10)", () => {
  it("o autor vê só 'entregue' até o aceite, e o aceite grava a leitura", async () => {
    chatMock.setMockConversationRequestPending(IDS.direct, CARLOS.userId, true);
    const conversation = await chatMock.getConversation(IDS.direct, ADMIN);
    expect(conversation.viewer.awaitingCounterpartAcceptance).toBe(true);
    // Só para quem enviou: o colega não vê o campo.
    expect((await chatMock.getConversation(IDS.direct, CARLOS)).viewer).not.toHaveProperty(
      "awaitingCounterpartAcceptance",
    );

    const message = await send(ADMIN, IDS.direct, "Oi, Carlos.");
    chatMock.simulateRecipientRead(IDS.direct, CARLOS.userId);
    let info = await chatMock.getMessageInfo(IDS.direct, message.id, ADMIN);
    expect(info.deliveryStatus).toBe("delivered");
    expect(info.recipients[0]).not.toHaveProperty("readAt");

    chatMock.setMockConversationRequestPending(IDS.direct, CARLOS.userId, false);
    info = await chatMock.getMessageInfo(IDS.direct, message.id, ADMIN);
    expect(info.deliveryStatus).toBe("read");
    expect((await chatMock.getConversation(IDS.direct, ADMIN)).viewer).not.toHaveProperty(
      "awaitingCounterpartAcceptance",
    );
  });
});

describe("conexão em tempo real (T004)", () => {
  it("confirmDelivery grava a entrega e manda receipt.updated só ao autor", async () => {
    const adminSocket = await connect(ADMIN);
    const carlosSocket = await connect(CARLOS);
    const message = await send(ADMIN, IDS.direct, "Chegou?");
    await flush();

    carlosSocket.send(JSON.stringify({ action: "confirmDelivery", messageId: message.id }));
    await flush();
    await flush();

    const receipts = adminSocket.events.filter(
      (event) => event.type === "receipt.updated" && event.data.recipientId === CARLOS.userId,
    );
    expect(receipts).toHaveLength(1);
    expect(receipts[0].data).toEqual({
      conversationId: IDS.direct,
      recipientId: CARLOS.userId,
      items: [
        {
          messageId: message.id,
          seq: message.seq,
          deliveryStatus: "delivered",
          deliveredAt: expect.any(String),
        },
      ],
    });
    // O recibo de Carlos não vai às conexões dele, só às do autor (FR-007).
    expect(
      carlosSocket.events.some(
        (event) => event.type === "receipt.updated" && event.data.recipientId === CARLOS.userId,
      ),
    ).toBe(false);
  });

  it("ignora a confirmação inválida, repetida ou da própria mensagem, sem fechar a conexão", async () => {
    const adminSocket = await connect(ADMIN);
    const message = await send(ADMIN, IDS.direct, "Minha.");
    await flush();

    adminSocket.send(JSON.stringify({ action: "confirmDelivery", messageId: message.id }));
    adminSocket.send(JSON.stringify({ action: "confirmDelivery" }));
    adminSocket.send(JSON.stringify({ action: "confirmDelivery", messageId: "x".repeat(65) }));
    await flush();
    await flush();

    expect(adminSocket.readyState).toBe(1);
    expect(adminSocket.events.some((event) => event.type === "receipt.updated")).toBe(false);
    expect((await chatMock.getMessageInfo(IDS.direct, message.id, ADMIN)).deliveryStatus).toBe("sent");
  });

  it("divide o recibo em eventos de até 100 mensagens", async () => {
    const adminSocket = await connect(ADMIN);
    const items = Array.from({ length: RECEIPT_ITEMS_PER_EVENT + 1 }, (_, index) => ({
      messageId: `msg-${index + 1}`,
      seq: index + 1,
      deliveryStatus: "read",
      deliveredAt: "2026-12-16T13:00:00Z",
      readAt: "2026-12-16T13:01:00Z",
    }));

    publishMockReceiptUpdated(ADMIN.userId, { conversationId: IDS.direct, recipientId: CARLOS.userId, items });
    await flush();

    const receipts = adminSocket.events.filter((event) => event.type === "receipt.updated");
    expect(receipts.map((event) => event.data.items.length)).toEqual([100, 1]);
  });
});
