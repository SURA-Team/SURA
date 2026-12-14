// SPEC-026 (T013): `beforeSeq` e `aroundSeq` em `listConversationMessages` no
// cliente e no mock, a janela da pesquisa R2 (`hasMoreBefore` e
// `hasMoreAfter`), os períodos por `seq` (pesquisa R1) e as conversas de que a
// pessoa fixa de teste (`gestor-setor@sura.test`) não participa mais, com
// `viewer.joinedAt`, `lastReadSeq`, `leftAt` e `leftReason` (pesquisa R3;
// DEC-086 q1).
jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const chat = require("../chat/chat-service");
const { resetChatMock } = require("../chat/chat-service.mock");
const {
  MESSAGE_WINDOW_MODE: MODE,
  messageWindowOf,
  readMessageWindowMode,
} = require("../chat/chat-message-window.mock");
const { ApiRequestError } = require("../http/errors");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
const {
  MOCK_CHAT_CONVERSATION_IDS: IDS,
  MOCK_CHAT_HISTORY_FIXTURE: FIXTURE,
  propertyChannelIdOf,
} = require("../mocks/fixtures/chat-fixtures");

const { CHAT_ERROR_CODES, HISTORY_ACTION } = chat;

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return { roles: [...account.roles], userId: account.id };
}

const ADMIN = contextOf("admin@sura.test");
const PERSON = contextOf("gestor-setor@sura.test");
const OLD_CHANNEL = propertyChannelIdOf(FIXTURE.oldPropertyId);
const INACTIVE_CHANNEL = propertyChannelIdOf(FIXTURE.inactivePropertyId);
const NOT_FOUND = { status: 404, code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND };

const range = (from, to) => Array.from({ length: to - from + 1 }, (_, index) => from + index);
const seqsOf = (page) => page.items.map((item) => item.seq);

async function expectApiError(promise, { status, code }) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject({ status, code });

  return error;
}

describe("listConversationMessages pela API (SPEC-026)", () => {
  let calls;

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    calls = [];
    global.fetch = jest.fn(async (url) => {
      calls.push(url);

      return {
        ok: true,
        status: 200,
        text: async () =>
          JSON.stringify({
            success: true,
            data: { items: [], hasMore: false, hasMoreBefore: false, hasMoreAfter: false },
          }),
      };
    });
  });

  afterEach(() => {
    delete global.fetch;
  });

  it("manda beforeSeq e aroundSeq na query e devolve hasMoreBefore e hasMoreAfter", async () => {
    await expect(chat.listConversationMessages("conv-1", { beforeSeq: 120 })).resolves.toEqual({
      items: [],
      hasMore: false,
      hasMoreBefore: false,
      hasMoreAfter: false,
    });
    await chat.listConversationMessages("conv-1", { aroundSeq: 43, limit: 40 });

    expect(calls).toEqual([
      `${API_BASE_URL}/api/v1/chat/conversations/conv-1/messages?beforeSeq=120&limit=50`,
      `${API_BASE_URL}/api/v1/chat/conversations/conv-1/messages?aroundSeq=43&limit=40`,
    ]);
  });
});

describe("janela de mensagens do mock (pesquisa, R2)", () => {
  const visible = [1, 2, 3, 6, 7, 8, 9, 10].map((seq) => ({ seq }));
  const windowOf = (mode, point, limit) => messageWindowOf(visible, { mode, point, limit });

  it("lê um modo só e recusa o segundo, na ordem afterSeq, beforeSeq, aroundSeq", () => {
    expect(readMessageWindowMode({})).toEqual({ mode: MODE.LATEST, point: null });
    expect(readMessageWindowMode({ afterSeq: 0 })).toEqual({ mode: MODE.AFTER, point: 0 });
    expect(readMessageWindowMode({ beforeSeq: "7" })).toEqual({ mode: MODE.BEFORE, point: 7 });
    expect(readMessageWindowMode({ aroundSeq: 4, afterSeq: null })).toEqual({
      mode: MODE.AROUND,
      point: 4,
    });

    expect(readMessageWindowMode({ afterSeq: 1, beforeSeq: 2 })).toEqual({ invalidField: "beforeSeq" });
    expect(readMessageWindowMode({ beforeSeq: 2, aroundSeq: 3 })).toEqual({ invalidField: "aroundSeq" });
    expect(readMessageWindowMode({ afterSeq: 1, aroundSeq: 3 })).toEqual({ invalidField: "aroundSeq" });
    expect(readMessageWindowMode({ afterSeq: 1, beforeSeq: 2, aroundSeq: 3 })).toEqual({
      invalidField: "beforeSeq",
    });
    expect(readMessageWindowMode({ afterSeq: -1 })).toEqual({ invalidField: "afterSeq" });
    expect(readMessageWindowMode({ beforeSeq: 0 })).toEqual({ invalidField: "beforeSeq" });
    expect(readMessageWindowMode({ aroundSeq: 1.5 })).toEqual({ invalidField: "aroundSeq" });
  });

  it("sem modo, as mais recentes; afterSeq e beforeSeq exclusivos", () => {
    expect(windowOf(MODE.LATEST, null, 3)).toEqual({
      items: [{ seq: 8 }, { seq: 9 }, { seq: 10 }],
      hasMore: true,
      hasMoreBefore: true,
      hasMoreAfter: false,
    });
    expect(windowOf(MODE.AFTER, 3, 2)).toEqual({
      items: [{ seq: 6 }, { seq: 7 }],
      hasMore: true,
      hasMoreBefore: true,
      hasMoreAfter: true,
    });
    expect(windowOf(MODE.BEFORE, 6, 50)).toEqual({
      items: [{ seq: 1 }, { seq: 2 }, { seq: 3 }],
      hasMore: false,
      hasMoreBefore: false,
      hasMoreAfter: true,
    });
  });

  it("aroundSeq inclusivo: floor(limit / 2) antes e o resto a partir dele, sem completar um lado", () => {
    expect(seqsOf(windowOf(MODE.AROUND, 7, 4))).toEqual([3, 6, 7, 8]);
    expect(seqsOf(windowOf(MODE.AROUND, 7, 5))).toEqual([3, 6, 7, 8, 9]);
    expect(seqsOf(windowOf(MODE.AROUND, 7, 1))).toEqual([7]);
    // Lado curto: só 1 antes do 2, e o lado de depois não passa de 3.
    expect(seqsOf(windowOf(MODE.AROUND, 2, 6))).toEqual([1, 2, 3, 6]);
    // Um seq que a pessoa não vê vale como posição.
    expect(windowOf(MODE.AROUND, 5, 4)).toEqual({
      items: [{ seq: 2 }, { seq: 3 }, { seq: 6 }, { seq: 7 }],
      hasMore: true,
      hasMoreBefore: true,
      hasMoreAfter: true,
    });
  });

  it("com items vazio, diz se há mensagem de cada lado do ponto pedido", () => {
    expect(windowOf(MODE.AROUND, 11, 4)).toEqual({
      items: [{ seq: 9 }, { seq: 10 }],
      hasMore: true,
      hasMoreBefore: true,
      hasMoreAfter: false,
    });
    expect(windowOf(MODE.AFTER, 10, 4)).toEqual({
      items: [],
      hasMore: false,
      hasMoreBefore: true,
      hasMoreAfter: false,
    });
    expect(windowOf(MODE.BEFORE, 1, 4)).toEqual({
      items: [],
      hasMore: false,
      hasMoreBefore: false,
      hasMoreAfter: true,
    });
    expect(messageWindowOf([], { mode: MODE.LATEST, point: null, limit: 50 })).toEqual({
      items: [],
      hasMore: false,
      hasMoreBefore: false,
      hasMoreAfter: false,
    });
  });
});

describe("histórico por períodos no mock (SPEC-026)", () => {
  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetChatMock();
  });

  // `formerLeftGroup`: seq 1 a 3 no primeiro período, 4 e 5 no intervalo, 6 a
  // 65 no segundo período e 66 e 67 depois da saída.
  const SECOND_PERIOD_END = 5 + FIXTURE.formerLeftGroupLongPeriodMessages;
  const VISIBLE = [...range(1, 3), ...range(6, SECOND_PERIOD_END)];

  it("rola até a primeira com beforeSeq, sem faltar nem repetir, só dentro dos períodos", async () => {
    const pages = [await chat.listConversationMessages(IDS.formerLeftGroup, {}, PERSON)];

    while (pages[0].hasMoreBefore) {
      pages.unshift(
        await chat.listConversationMessages(
          IDS.formerLeftGroup,
          { beforeSeq: pages[0].items[0].seq },
          PERSON,
        ),
      );
    }

    expect(pages).toHaveLength(2);
    expect(pages.flatMap(seqsOf)).toEqual(VISIBLE);
    expect(pages[1]).toMatchObject({ hasMore: true, hasMoreBefore: true, hasMoreAfter: false });
    expect(pages[0]).toMatchObject({ hasMore: false, hasMoreBefore: false, hasMoreAfter: true });
  });

  it("aroundSeq no intervalo entre os períodos vale como posição e não traz a mensagem", async () => {
    const page = await chat.listConversationMessages(
      IDS.formerLeftGroup,
      { aroundSeq: 5, limit: 10 },
      PERSON,
    );

    expect(seqsOf(page)).toEqual([1, 2, 3, ...range(6, 10)]);
    expect(page).toMatchObject({ hasMore: true, hasMoreBefore: false, hasMoreAfter: true });

    const after = await chat.listConversationMessages(
      IDS.formerLeftGroup,
      { afterSeq: SECOND_PERIOD_END },
      PERSON,
    );
    expect(after).toEqual({ items: [], hasMore: false, hasMoreBefore: true, hasMoreAfter: false });
  });

  it("recusa dois modos com o segundo campo e valores abaixo do mínimo (HTTP 400)", async () => {
    for (const [params, field] of [
      [{ afterSeq: 1, beforeSeq: 2 }, "beforeSeq"],
      [{ beforeSeq: 2, aroundSeq: 3 }, "aroundSeq"],
      [{ afterSeq: 1, beforeSeq: 2, aroundSeq: 3 }, "beforeSeq"],
      [{ beforeSeq: 0 }, "beforeSeq"],
      [{ aroundSeq: 0 }, "aroundSeq"],
    ]) {
      const error = await expectApiError(
        chat.listConversationMessages(IDS.group, params, ADMIN),
        { status: 400, code: "VALIDATION_ERROR" },
      );

      expect(error.details.field).toBe(field);
    }
  });

  it("traz na lista as quatro conversas de que a pessoa não participa mais, só para leitura", async () => {
    const { items } = await chat.listConversations({ limit: 100 }, PERSON);
    const byId = new Map(items.map((item) => [item.id, item]));
    const former = [IDS.formerRemovedGroup, IDS.formerLeftGroup, OLD_CHANNEL, INACTIVE_CHANNEL];

    expect(items.map((item) => item.id).filter((id) => former.includes(id))).toEqual(former);
    expect(byId.get(IDS.formerLeftGroup).viewer.leftReason).toBe("left");
    expect(byId.get(IDS.formerRemovedGroup).viewer.leftReason).toBe("removed");
    expect(byId.get(OLD_CHANNEL).viewer.leftReason).toBe("transferred");
    expect(byId.get(INACTIVE_CHANNEL)).toMatchObject({
      readOnly: true,
      property: { id: FIXTURE.inactivePropertyId, status: "inactive" },
      viewer: { leftReason: "transferred" },
    });

    for (const id of former) {
      const item = byId.get(id);

      expect(item.viewer).toEqual({
        role: "member",
        canPublish: false,
        canManageParticipants: false,
        canLeave: false,
        joinedAt: expect.any(String),
        leftAt: expect.any(String),
        leftReason: expect.any(String),
      });
      expect(item.hasUnread).toBe(false);
      expect(item.lastSeq).toBe(item.lastMessage.seq);
      expect(item.lastActivityAt).toBe(item.lastMessage.createdAt);
    }
  });

  it("recorta lastSeq e lastMessage pela saída no detalhe da conversa", async () => {
    const conversation = await chat.getConversation(IDS.formerLeftGroup, PERSON);

    expect(conversation).toMatchObject({
      lastSeq: SECOND_PERIOD_END,
      lastMessage: { seq: SECOND_PERIOD_END },
      hasUnread: false,
      participantsCount: 2,
      viewer: { leftReason: "left", canPublish: false },
    });
    expect(Date.parse(conversation.viewer.joinedAt)).toBeLessThan(
      Date.parse(conversation.viewer.leftAt),
    );
  });

  it("canal antigo: só as mensagens entre a entrada e a transferência", async () => {
    const page = await chat.listConversationMessages(OLD_CHANNEL, {}, PERSON);

    expect(seqsOf(page)).toEqual([2, 3]);
  });

  it("histórico: destino da transferência só para o transferido e o aviso de inativação", async () => {
    const { items } = await chat.listConversationHistory(INACTIVE_CHANNEL, {}, PERSON);

    expect(items.map((item) => item.action)).toEqual([
      HISTORY_ACTION.PROPERTY_INACTIVATED,
      HISTORY_ACTION.PARTICIPANT_DEPARTED,
    ]);
    expect(items[0]).toEqual({
      id: expect.any(String),
      action: HISTORY_ACTION.PROPERTY_INACTIVATED,
      occurredAt: expect.any(String),
    });
    expect(items[1]).toMatchObject({
      reason: "transfer",
      subject: { id: PERSON.userId },
      toProperty: { id: FIXTURE.oldPropertyId, status: "active" },
    });

    const removed = await chat.listConversationHistory(IDS.formerRemovedGroup, {}, PERSON);
    expect(removed.items.map((item) => item.action)).toEqual([
      HISTORY_ACTION.PARTICIPANT_REMOVED,
      HISTORY_ACTION.CONVERSATION_CREATED,
    ]);
  });

  it("quem saiu não envia nem marca leitura; quem nunca participou recebe 404 nas três leituras", async () => {
    await expectApiError(
      chat.sendMessage(
        IDS.formerLeftGroup,
        { clientMessageId: "0f8fad5b-d9cb-469f-a165-70867728950e", body: "oi" },
        PERSON,
      ),
      NOT_FOUND,
    );
    await expectApiError(
      chat.markConversationRead(IDS.formerLeftGroup, { lastReadSeq: 1 }, PERSON),
      NOT_FOUND,
    );

    await expectApiError(chat.getConversation(IDS.formerLeftGroup, ADMIN), NOT_FOUND);
    await expectApiError(chat.listConversationMessages(IDS.formerLeftGroup, {}, ADMIN), NOT_FOUND);
    await expectApiError(chat.listConversationHistory(IDS.formerLeftGroup, {}, ADMIN), NOT_FOUND);
  });

  it("quem participa recebe viewer.joinedAt e viewer.lastReadSeq", async () => {
    const conversation = await chat.getConversation(IDS.direct, ADMIN);

    expect(conversation.viewer).toMatchObject({ joinedAt: expect.any(String), lastReadSeq: 2 });
    expect(conversation.viewer).not.toHaveProperty("leftAt");
    expect(conversation).toMatchObject({ lastSeq: 3, hasUnread: true });

    const around = await chat.listConversationMessages(
      IDS.direct,
      { aroundSeq: conversation.viewer.lastReadSeq + 1 },
      ADMIN,
    );
    expect(seqsOf(around)).toEqual([1, 2, 3]);
  });

  it("quem é removido e volta vê os dois períodos, sem o intervalo", async () => {
    const send = (clientMessageId, body) =>
      chat.sendMessage(IDS.group, { clientMessageId, body }, ADMIN);
    const CARLOS = { roles: [], userId: "user-2" };

    await chat.removeConversationParticipant(IDS.group, CARLOS.userId, ADMIN);
    await send("7c9e6679-7425-40de-944b-e07fc1f90ae7", "No intervalo.");
    await chat.addConversationParticipants(IDS.group, { userIds: [CARLOS.userId] }, ADMIN);
    await send("550e8400-e29b-41d4-a716-446655440000", "De volta ao grupo!");

    const page = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    expect(seqsOf(page)).toEqual([1, 2, 3, 5]);
  });
});
