// Fachada e mock de cliente das reações (SPEC-030, T025): rota, método e corpo
// das 3 operações pela API; e, no mock, uma reação por pessoa, a troca, o mesmo
// emoji sem mudança, a retirada, quem só lê o canal geral reagindo (cenário
// 1.4), a lista com o total por emoji, o evento `message.reactionsUpdated` e
// as recusas 400 e 404.
jest.mock("@/services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("@/services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const reactions = require("@/services/chat/reactions-service");
const chat = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { resetReactionsMock } = require("@/services/chat/reactions-service.mock");
const { MockRealtimeSocket } = require("@/services/chat/realtime/realtime-client.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { ROLES } = require("@/services/permissions/roles");

const THUMBS = "👍";
const HEART = "❤️";

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return { roles: [...account.roles], userId: account.id };
}

const ADMIN = contextOf("admin@sura.test");
const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };

async function expectApiError(promise, { status, code }) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject({ status, code });
}

describe("reactions-service pela API", () => {
  let calls;

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    calls = [];
    global.fetch = jest.fn(async (url, init) => {
      calls.push({ url, method: init.method, body: init.body === undefined ? undefined : JSON.parse(init.body) });
      return { ok: true, status: 200, text: async () => JSON.stringify({ success: true, data: { id: "m" } }) };
    });
  });

  afterEach(() => {
    delete global.fetch;
  });

  it("monta rota, método e corpo das 3 operações", async () => {
    await reactions.setMessageReaction("conv 1", "msg/1", THUMBS);
    await reactions.removeMessageReaction("conv-1", "msg-1");
    await reactions.listMessageReactions("conv-1", "msg-1");
    await reactions.listMessageReactions("conv-1", "msg-1", { emoji: THUMBS, cursor: "c/1", limit: 10 });

    const base = `${API_BASE_URL}/api/v1/chat/conversations`;
    expect(calls.map(({ url, method, body }) => [url, method, body])).toEqual([
      [`${base}/conv%201/messages/msg%2F1/reaction`, "PUT", { emoji: THUMBS }],
      [`${base}/conv-1/messages/msg-1/reaction`, "DELETE", undefined],
      [`${base}/conv-1/messages/msg-1/reactions`, "GET", undefined],
      [`${base}/conv-1/messages/msg-1/reactions?emoji=${encodeURIComponent(THUMBS)}&cursor=c%2F1&limit=10`, "GET", undefined],
    ]);
  });
});

describe("reactions-service no mock de cliente", () => {
  let messageId;

  beforeEach(async () => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetChatMock();
    resetSavedMessagesMock();
    resetReactionsMock();
    // Um aviso do RH no canal geral, que Carlos só lê.
    const sent = await chat.sendMessage(
      IDS.general,
      { clientMessageId: "00000000-0000-4000-8000-000000000301", body: "Aviso do turno" },
      ADMIN,
    );
    messageId = sent.id;
  });

  const reactionsOf = async (context) => {
    const page = await chat.listConversationMessages(IDS.general, {}, context);
    return page.items.find((item) => item.id === messageId).reactions;
  };

  it("quem só lê o canal geral reage, e a contagem aparece para todos (1.1 e 1.4)", async () => {
    const conversation = await chat.getConversation(IDS.general, CARLOS);
    expect(conversation.viewer.canPublish).toBe(false);

    const message = await reactions.setMessageReaction(IDS.general, messageId, THUMBS, CARLOS);
    await reactions.setMessageReaction(IDS.general, messageId, THUMBS, ADMIN);

    expect(message.reactions).toEqual([{ emoji: THUMBS, count: 1, reactedByMe: true }]);
    await expect(reactionsOf(CARLOS)).resolves.toEqual([{ emoji: THUMBS, count: 2, reactedByMe: true }]);
  });

  it("troca a reação, mantém a repetida e retira (1.2 e 1.5)", async () => {
    await reactions.setMessageReaction(IDS.general, messageId, THUMBS, CARLOS);
    await reactions.setMessageReaction(IDS.general, messageId, HEART, CARLOS);
    await reactions.setMessageReaction(IDS.general, messageId, HEART, CARLOS);
    await expect(reactionsOf(CARLOS)).resolves.toEqual([{ emoji: HEART, count: 1, reactedByMe: true }]);

    await expect(reactions.removeMessageReaction(IDS.general, messageId, CARLOS)).resolves.toBeNull();
    await expect(reactionsOf(CARLOS)).resolves.toBeUndefined();
  });

  it("lista quem reagiu, da mais recente, com o total por emoji (1.3)", async () => {
    await reactions.setMessageReaction(IDS.general, messageId, THUMBS, CARLOS);
    await reactions.setMessageReaction(IDS.general, messageId, HEART, ADMIN);

    const all = await reactions.listMessageReactions(IDS.general, messageId, {}, CARLOS);
    expect(all.items.map((item) => [item.user.id, item.emoji])).toEqual([
      [ADMIN.userId, HEART],
      [CARLOS.userId, THUMBS],
    ]);
    expect(all.summary).toHaveLength(2);
    expect(all.nextCursor).toBeNull();

    const onlyThumbs = await reactions.listMessageReactions(IDS.general, messageId, { emoji: THUMBS, limit: 1 }, CARLOS);
    expect(onlyThumbs.items.map((item) => item.user.id)).toEqual([CARLOS.userId]);
  });

  it("entrega message.reactionsUpdated, sem evento na repetição", async () => {
    const ticket = await chat.createRealtimeTicket(ADMIN);
    const socket = new MockRealtimeSocket(ticket.url);
    const received = [];
    socket.onmessage = ({ data }) => received.push(JSON.parse(data));
    await Promise.resolve();
    await Promise.resolve();

    await reactions.setMessageReaction(IDS.general, messageId, THUMBS, CARLOS);
    await reactions.setMessageReaction(IDS.general, messageId, THUMBS, CARLOS);
    await new Promise((resolve) => setTimeout(resolve, 0));

    const events = received.filter((event) => event.type === "message.reactionsUpdated");
    expect(events).toHaveLength(1);
    expect(events[0].data).toEqual({
      conversationId: IDS.general,
      messageId,
      reactions: [{ emoji: THUMBS, count: 1 }],
      actor: { userId: CARLOS.userId, emoji: THUMBS },
    });
    socket.close();
  });

  it("recusa emoji inválido (400) e mensagem inexistente (404)", async () => {
    for (const emoji of ["", "a", "1", " ", "👍".repeat(17)]) {
      await expectApiError(reactions.setMessageReaction(IDS.general, messageId, emoji, CARLOS), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
    }
    await expectApiError(reactions.setMessageReaction(IDS.general, "nao-existe", THUMBS, CARLOS), {
      status: 404,
      code: "MESSAGE_NOT_FOUND",
    });
  });
});
