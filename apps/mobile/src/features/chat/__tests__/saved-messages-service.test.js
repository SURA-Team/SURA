// Fachada e mock de cliente das mensagens fixadas, favoritas e categorias
// (SPEC-034, T013), pelo contrato `chat.openapi.yaml` 0.3.0: rota, método e
// corpo das 11 operações pela API; e, no mock, `viewer.canPinMessages` e
// `pinnedMessages` na conversa, o limite de 3, o prazo, quem vê cada fixada
// (DEC-017 q3), o evento `conversation.pinnedMessagesUpdated`, as favoritas,
// as categorias pessoais e as recusas 400, 403, 404 e 409.
jest.mock("@/services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("@/services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const saved = require("@/services/chat/saved-messages-service");
const chat = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { MockRealtimeSocket } = require("@/services/chat/realtime/realtime-client.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { ROLES } = require("@/services/permissions/roles");

const { PIN_DURATION, SAVED_MESSAGES_ERROR_CODES: CODES } = saved;

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return { roles: [...account.roles], userId: account.id };
}

const ADMIN = contextOf("admin@sura.test");
const HR = contextOf("rh@sura.test");
const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const RAFAEL = { roles: [ROLES.EMPLOYEE], userId: "user-6" };
const HOUR_MS = 60 * 60 * 1000;

async function expectApiError(promise, { status, code }) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject({ status, code });

  return error;
}

describe("saved-messages-service pela API", () => {
  let calls;

  function respond(status, body) {
    global.fetch = jest.fn(async (url, init) => {
      calls.push({ url, ...init, body: init.body === undefined ? undefined : JSON.parse(init.body) });

      return {
        ok: status >= 200 && status < 300,
        status,
        text: async () => (body === undefined ? "" : JSON.stringify(body)),
      };
    });
  }

  const url = (path) => `${API_BASE_URL}/api/v1${path}`;

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    calls = [];
  });

  afterEach(() => {
    delete global.fetch;
  });

  it("monta rota, método e corpo das 11 operações", async () => {
    respond(200, { success: true, data: { items: [] } });

    await saved.pinMessage("conv 1", "msg/1", { duration: "sevenDays" });
    await saved.unpinMessage("conv-1", "msg-1");
    await saved.favoriteMessage("conv-1", "msg-1");
    await saved.unfavoriteMessage("conv-1", "msg-1");
    await saved.setMessageCategories("conv-1", "msg-1", { categoryIds: ["cat-1"] });
    await saved.listFavoriteMessages();
    await saved.listFavoriteMessages({ cursor: "c/1", limit: 10 });
    await saved.listMessageCategories();
    await saved.createMessageCategory({ name: "Escalas" });
    await saved.renameMessageCategory("cat-1", { name: "Escalas da semana" });
    await saved.deleteMessageCategory("cat-1");
    await saved.listCategoryMessages("cat-1", { cursor: "x" });

    const message = "/chat/conversations/conv-1/messages/msg-1";
    expect(calls.map(({ url: path, method, body }) => [path, method, body])).toEqual([
      [url("/chat/conversations/conv%201/messages/msg%2F1/pin"), "PUT", { duration: "sevenDays" }],
      [url(`${message}/pin`), "DELETE", undefined],
      [url(`${message}/favorite`), "PUT", undefined],
      [url(`${message}/favorite`), "DELETE", undefined],
      [url(`${message}/categories`), "PUT", { categoryIds: ["cat-1"] }],
      [url("/chat/favorites?limit=30"), "GET", undefined],
      [url("/chat/favorites?cursor=c%2F1&limit=10"), "GET", undefined],
      [url("/chat/categories"), "GET", undefined],
      [url("/chat/categories"), "POST", { name: "Escalas" }],
      [url("/chat/categories/cat-1"), "PATCH", { name: "Escalas da semana" }],
      [url("/chat/categories/cat-1"), "DELETE", undefined],
      [url("/chat/categories/cat-1/messages?cursor=x&limit=30"), "GET", undefined],
    ]);
    expect(calls[0].headers.Authorization).toBe("Bearer access-1");
  });

  it("devolve null no HTTP 204 e o código do contrato no erro", async () => {
    respond(204);
    await expect(saved.favoriteMessage("conv-1", "msg-1")).resolves.toBeNull();

    respond(409, {
      success: false,
      error: { code: CODES.PINNED_MESSAGES_LIMIT_REACHED, message: "Limite." },
    });
    await expectApiError(saved.pinMessage("conv-1", "msg-1", { duration: "always" }), {
      status: 409,
      code: CODES.PINNED_MESSAGES_LIMIT_REACHED,
    });
  });
});

describe("saved-messages-service no mock de cliente", () => {
  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetChatMock();
    resetSavedMessagesMock();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  const pin = (conversationId, messageId, duration = PIN_DURATION.ALWAYS, context = ADMIN) =>
    saved.pinMessage(conversationId, messageId, { duration }, context);
  const pinnedIdsOf = async (conversationId, context = ADMIN) =>
    (await chat.getConversation(conversationId, context)).pinnedMessages.map(
      (item) => item.message.id,
    );

  describe("canPinMessages e pinnedMessages na conversa", () => {
    it("segue quem fixa em cada tipo de conversa, também na lista de conversas", async () => {
      const canPin = async (id, context) =>
        (await chat.getConversation(id, context)).viewer.canPinMessages;

      await expect(canPin(IDS.direct, ADMIN)).resolves.toBe(true);
      await expect(canPin(IDS.direct, CARLOS)).resolves.toBe(true);
      await expect(canPin(IDS.directInactive, ADMIN)).resolves.toBe(false);
      await expect(canPin(IDS.group, ADMIN)).resolves.toBe(true);
      await expect(canPin(IDS.group, CARLOS)).resolves.toBe(false);
      await expect(canPin(IDS.otherOwnerGroup, ADMIN)).resolves.toBe(false);
      await expect(canPin(IDS.manualChannel, ADMIN)).resolves.toBe(true);
      await expect(canPin(IDS.manualChannel, HR)).resolves.toBe(false);
      await expect(canPin(IDS.general, ADMIN)).resolves.toBe(true);
      await expect(canPin(IDS.general, HR)).resolves.toBe(false);

      const list = await chat.listConversations({ limit: 100 }, ADMIN);
      const group = list.items.find((item) => item.id === IDS.group);
      expect(group.viewer.canPinMessages).toBe(true);
      expect(group).not.toHaveProperty("pinnedMessages");
    });

    it("traz a lista vazia sem fixadas", async () => {
      await expect(chat.getConversation(IDS.group, ADMIN)).resolves.toMatchObject({
        pinnedMessages: [],
      });
    });
  });

  describe("fixar e desafixar", () => {
    it("fixa, devolve as fixadas da mais recente para a mais antiga e mostra a todos", async () => {
      await pin(IDS.group, "msg-group-1", PIN_DURATION.ALWAYS);
      const result = await pin(IDS.group, "msg-group-2", PIN_DURATION.ONE_DAY);

      expect(result.items.map((item) => item.message.id)).toEqual(["msg-group-2", "msg-group-1"]);
      const [oneDay, always] = result.items;
      expect(always).not.toHaveProperty("expiresAt");
      expect(always.duration).toBe("always");
      expect(Date.parse(oneDay.expiresAt) - Date.parse(oneDay.pinnedAt)).toBe(24 * HOUR_MS);
      expect(oneDay.message).toMatchObject({
        id: "msg-group-2",
        conversationId: IDS.group,
        author: { id: ADMIN.userId },
      });
      expect(oneDay.message).not.toHaveProperty("clientMessageId");
      expect(oneDay.message).not.toHaveProperty("viewerMarks");

      await expect(pinnedIdsOf(IDS.group, CARLOS)).resolves.toEqual(["msg-group-2", "msg-group-1"]);
    });

    it("fixar de novo troca o tempo sem ocupar vaga; a quarta recebe 409", async () => {
      await pin(IDS.group, "msg-group-1", PIN_DURATION.ONE_DAY);
      await pin(IDS.group, "msg-group-2");
      await pin(IDS.group, "msg-group-3");

      const again = await pin(IDS.group, "msg-group-1", PIN_DURATION.SEVEN_DAYS);
      expect(again.items).toHaveLength(3);
      expect(again.items[0]).toMatchObject({ message: { id: "msg-group-1" }, duration: "sevenDays" });

      const sent = await chat.sendMessage(
        IDS.group,
        { clientMessageId: "00000000-0000-4000-8000-000000000001", body: "Quarta" },
        ADMIN,
      );
      await expectApiError(pin(IDS.group, sent.id), {
        status: 409,
        code: CODES.PINNED_MESSAGES_LIMIT_REACHED,
      });
      await expect(pinnedIdsOf(IDS.group)).resolves.not.toContain(sent.id);
    });

    it("a fixada vencida sai da conversa e não conta no limite", async () => {
      const start = Date.now();
      await pin(IDS.group, "msg-group-1", PIN_DURATION.ONE_DAY);
      await pin(IDS.group, "msg-group-2", PIN_DURATION.SEVEN_DAYS);
      await pin(IDS.group, "msg-group-3", PIN_DURATION.ALWAYS);

      jest.spyOn(Date, "now").mockReturnValue(start + 25 * HOUR_MS);
      await expect(pinnedIdsOf(IDS.group)).resolves.toEqual(["msg-group-3", "msg-group-2"]);

      const sent = await chat.sendMessage(
        IDS.group,
        { clientMessageId: "00000000-0000-4000-8000-000000000002", body: "Nova" },
        ADMIN,
      );
      await expect(pin(IDS.group, sent.id)).resolves.toMatchObject({
        items: expect.arrayContaining([expect.objectContaining({ duration: "always" })]),
      });
    });

    it("recusa quem não fixa: 403 no canal, 409 no grupo e na conversa só leitura", async () => {
      const error = await expectApiError(pin(IDS.general, "msg-x", PIN_DURATION.ALWAYS, HR), {
        status: 403,
        code: "FORBIDDEN",
      });
      expect(error.details).toEqual({ requiredPermission: "chat.channels.manage" });

      await expectApiError(pin(IDS.otherOwnerGroup, "msg-manaus-1"), {
        status: 409,
        code: "CONVERSATION_ACTION_NOT_ALLOWED",
      });
      await expectApiError(pin(IDS.directInactive, "msg-joao-1"), {
        status: 409,
        code: "CONVERSATION_ACTION_NOT_ALLOWED",
      });
      await expectApiError(saved.unpinMessage(IDS.group, "msg-group-1", CARLOS), {
        status: 409,
        code: "CONVERSATION_ACTION_NOT_ALLOWED",
      });
    });

    it("responde 404 à conversa e à mensagem que não vê, e 400 ao tempo inválido", async () => {
      await expectApiError(pin("conv-inexistente", "msg-group-1"), {
        status: 404,
        code: "CONVERSATION_NOT_FOUND",
      });
      await expectApiError(pin(IDS.group, "msg-direct-1"), {
        status: 404,
        code: CODES.MESSAGE_NOT_FOUND,
      });
      const error = await expectApiError(pin(IDS.group, "msg-group-1", "forever"), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
      expect(error.details).toEqual({ field: "duration" });
    });

    it("quem entrou depois da mensagem fixada não a vê, e ela continua no limite", async () => {
      await chat.addConversationParticipants(IDS.group, { userIds: [RAFAEL.userId] }, ADMIN);
      await pin(IDS.group, "msg-group-1");
      await pin(IDS.group, "msg-group-2");
      await pin(IDS.group, "msg-group-3");

      await expect(pinnedIdsOf(IDS.group, RAFAEL)).resolves.toEqual([]);
      const sent = await chat.sendMessage(
        IDS.group,
        { clientMessageId: "00000000-0000-4000-8000-000000000003", body: "Depois" },
        RAFAEL,
      );
      await expectApiError(pin(IDS.group, sent.id), {
        status: 409,
        code: CODES.PINNED_MESSAGES_LIMIT_REACHED,
      });
    });

    const sendAs = async (context, body, n) =>
      (
        await chat.sendMessage(
          IDS.group,
          { clientMessageId: `00000000-0000-4000-8000-00000000010${n}`, body },
          context,
        )
      ).id;
    // Rafael entra depois das fixadas antigas e recebe o grupo do dono.
    const rafaelTakesOver = () =>
      chat.leaveConversation(IDS.group, { newOwnerId: RAFAEL.userId }, ADMIN);

    it("quem entrou depois e não vê as 3 fixa, e sai a fixada há mais tempo", async () => {
      await pin(IDS.group, "msg-group-2");
      await pin(IDS.group, "msg-group-1");
      await pin(IDS.group, "msg-group-3");
      await chat.addConversationParticipants(IDS.group, { userIds: [RAFAEL.userId] }, ADMIN);
      await rafaelTakesOver();
      const sent = await sendAs(RAFAEL, "Nova", 1);

      const ticket = await chat.createRealtimeTicket(CARLOS);
      const socket = new MockRealtimeSocket(ticket.url);
      const received = [];
      socket.onmessage = ({ data }) => received.push(JSON.parse(data));
      await Promise.resolve();
      await Promise.resolve();

      const result = await pin(IDS.group, sent, PIN_DURATION.ALWAYS, RAFAEL);
      await new Promise((resolve) => setTimeout(resolve, 0));

      expect(result.items.map((item) => item.message.id)).toEqual([sent]);
      await expect(pinnedIdsOf(IDS.group, CARLOS)).resolves.toEqual([
        sent,
        "msg-group-3",
        "msg-group-1",
      ]);
      const pinnedEvents = received.filter(
        (event) => event.type === "conversation.pinnedMessagesUpdated",
      );
      expect(pinnedEvents).toHaveLength(1);
      expect(pinnedEvents[0].data.pinnedMessages).toHaveLength(3);
      socket.close();
    });

    it("quem vê só parte das fixadas tira a mais antiga das que não vê", async () => {
      await pin(IDS.group, "msg-group-2");
      await pin(IDS.group, "msg-group-1");
      await chat.addConversationParticipants(IDS.group, { userIds: [RAFAEL.userId] }, ADMIN);
      const seen = await sendAs(CARLOS, "Vista", 2);
      await pin(IDS.group, seen);
      await rafaelTakesOver();
      const sent = await sendAs(RAFAEL, "Nova", 3);

      await pin(IDS.group, sent, PIN_DURATION.ALWAYS, RAFAEL);

      await expect(pinnedIdsOf(IDS.group, RAFAEL)).resolves.toEqual([sent, seen]);
      await expect(pinnedIdsOf(IDS.group, CARLOS)).resolves.toEqual([sent, seen, "msg-group-1"]);
    });

    it("quem vê as 3 fixadas recebe 409 e nada muda", async () => {
      await chat.addConversationParticipants(IDS.group, { userIds: [RAFAEL.userId] }, ADMIN);
      await rafaelTakesOver();
      const ids = [];
      for (const n of [4, 5, 6, 7]) ids.push(await sendAs(CARLOS, `Vista ${n}`, n));
      for (const id of ids.slice(0, 3)) await pin(IDS.group, id, PIN_DURATION.ALWAYS, RAFAEL);

      await expectApiError(pin(IDS.group, ids[3], PIN_DURATION.ALWAYS, RAFAEL), {
        status: 409,
        code: CODES.PINNED_MESSAGES_LIMIT_REACHED,
      });
      await expect(pinnedIdsOf(IDS.group, RAFAEL)).resolves.toEqual(ids.slice(0, 3).reverse());
    });

    it("desafixa sem corpo, também sem fixação", async () => {
      await pin(IDS.group, "msg-group-1");

      await expect(saved.unpinMessage(IDS.group, "msg-group-1", ADMIN)).resolves.toBeNull();
      await expect(saved.unpinMessage(IDS.group, "msg-group-1", ADMIN)).resolves.toBeNull();
      await expect(pinnedIdsOf(IDS.group)).resolves.toEqual([]);
    });

    it("entrega conversation.pinnedMessagesUpdated aos participantes conectados", async () => {
      const ticket = await chat.createRealtimeTicket(CARLOS);
      const socket = new MockRealtimeSocket(ticket.url);
      const received = [];
      socket.onmessage = ({ data }) => received.push(JSON.parse(data));
      await Promise.resolve();
      await Promise.resolve();

      await pin(IDS.group, "msg-group-1");
      await saved.unpinMessage(IDS.group, "msg-group-1", ADMIN);
      await saved.unpinMessage(IDS.group, "msg-group-1", ADMIN);
      await new Promise((resolve) => setTimeout(resolve, 0));

      const pinnedEvents = received.filter(
        (event) => event.type === "conversation.pinnedMessagesUpdated",
      );
      expect(pinnedEvents.map((event) => event.data.pinnedMessages.length)).toEqual([1, 0]);
      expect(pinnedEvents[0].data).toMatchObject({
        conversationId: IDS.group,
        pinnedMessages: [{ message: { id: "msg-group-1" }, duration: "always" }],
      });
      socket.close();
    });
  });

  describe("favoritas", () => {
    it("favorita, lista com a conversa e viewerMarks, e só para quem marcou", async () => {
      await saved.favoriteMessage(IDS.direct, "msg-direct-1", ADMIN);
      await saved.favoriteMessage(IDS.group, "msg-group-3", ADMIN);
      await saved.favoriteMessage(IDS.group, "msg-group-3", ADMIN);

      const page = await saved.listFavoriteMessages({}, ADMIN);
      expect(page.totalCount).toBe(2);
      expect(page.nextCursor).toBeNull();
      expect(page.items.map((item) => item.message.id)).toEqual(["msg-group-3", "msg-direct-1"]);
      expect(page.items[0]).toMatchObject({
        message: { viewerMarks: { favorite: true, categories: [] } },
        conversation: { id: IDS.group, type: "group", name: "Turno da noite" },
      });
      expect(page.items[1].conversation).toMatchObject({
        id: IDS.direct,
        type: "direct",
        counterpart: { id: CARLOS.userId },
      });

      await expect(saved.listFavoriteMessages({}, CARLOS)).resolves.toMatchObject({
        items: [],
        totalCount: 0,
      });
    });

    it("pagina por cursor, que só vale com o mesmo limite", async () => {
      for (const id of ["msg-group-1", "msg-group-2", "msg-group-3"]) {
        await saved.favoriteMessage(IDS.group, id, ADMIN);
      }

      const first = await saved.listFavoriteMessages({ limit: 2 }, ADMIN);
      const second = await saved.listFavoriteMessages({ limit: 2, cursor: first.nextCursor }, ADMIN);

      expect(first.items.map((item) => item.message.id)).toEqual(["msg-group-3", "msg-group-2"]);
      expect(second.items.map((item) => item.message.id)).toEqual(["msg-group-1"]);
      expect(second).toMatchObject({ nextCursor: null, totalCount: 3 });
      await expectApiError(saved.listFavoriteMessages({ limit: 3, cursor: first.nextCursor }, ADMIN), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
    });

    it("desfavorita sem conferir a conversa, e responde 404 à mensagem que não vê", async () => {
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);

      await expect(saved.unfavoriteMessage(IDS.group, "msg-group-1", ADMIN)).resolves.toBeNull();
      await expect(saved.unfavoriteMessage("conv-x", "msg-x", ADMIN)).resolves.toBeNull();
      await expect(saved.listFavoriteMessages({}, ADMIN)).resolves.toMatchObject({ totalCount: 0 });

      await expectApiError(saved.favoriteMessage("conv-x", "msg-group-1", ADMIN), {
        status: 404,
        code: "CONVERSATION_NOT_FOUND",
      });
      await expectApiError(saved.favoriteMessage(IDS.group, "msg-inexistente", ADMIN), {
        status: 404,
        code: CODES.MESSAGE_NOT_FOUND,
      });
    });
  });

  describe("categorias", () => {
    it("cria, lista com a contagem e o limite, e recusa nome repetido sem diferenciar maiúsculas", async () => {
      const escalas = await saved.createMessageCategory({ name: "  Escalas  " }, ADMIN);
      expect(escalas).toMatchObject({ name: "Escalas", messagesCount: 0 });

      await expectApiError(saved.createMessageCategory({ name: "ESCALAS" }, ADMIN), {
        status: 409,
        code: CODES.MESSAGE_CATEGORY_NAME_TAKEN,
      });
      await expect(saved.createMessageCategory({ name: "Escalás" }, ADMIN)).resolves.toMatchObject({
        name: "Escalás",
      });
      await expect(saved.createMessageCategory({ name: "Escalas" }, CARLOS)).resolves.toBeTruthy();

      const list = await saved.listMessageCategories(ADMIN);
      expect(list.maxCategories).toBe(20);
      expect(list.items.map((item) => item.name)).toEqual(["Escalas", "Escalás"]);
    });

    it("recusa nome inválido (400) e a 21ª categoria (409)", async () => {
      for (const name of ["   ", "x".repeat(41), "a\u0007b", undefined]) {
        const error = await expectApiError(saved.createMessageCategory({ name }, ADMIN), {
          status: 400,
          code: "VALIDATION_ERROR",
        });
        expect(error.details).toEqual({ field: "name" });
      }
      await expect(saved.createMessageCategory({ name: "😊".repeat(40) }, ADMIN)).resolves.toBeTruthy();

      for (let index = 2; index <= 20; index += 1) {
        await saved.createMessageCategory({ name: `Categoria ${index}` }, ADMIN);
      }
      await expectApiError(saved.createMessageCategory({ name: "Mais uma" }, ADMIN), {
        status: 409,
        code: CODES.MESSAGE_CATEGORY_LIMIT_REACHED,
      });
    });

    it("renomeia, aceita só mudar maiúsculas e esconde a categoria de outra pessoa", async () => {
      const category = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      await saved.createMessageCategory({ name: "Avisos" }, ADMIN);

      await expect(
        saved.renameMessageCategory(category.id, { name: "ESCALAS" }, ADMIN),
      ).resolves.toMatchObject({ id: category.id, name: "ESCALAS" });
      await expectApiError(saved.renameMessageCategory(category.id, { name: "avisos" }, ADMIN), {
        status: 409,
        code: CODES.MESSAGE_CATEGORY_NAME_TAKEN,
      });
      await expectApiError(saved.renameMessageCategory(category.id, { name: "Minha" }, CARLOS), {
        status: 404,
        code: CODES.MESSAGE_CATEGORY_NOT_FOUND,
      });
      await expectApiError(saved.deleteMessageCategory(category.id, CARLOS), {
        status: 404,
        code: CODES.MESSAGE_CATEGORY_NOT_FOUND,
      });
      await expectApiError(saved.listCategoryMessages(category.id, {}, CARLOS), {
        status: 404,
        code: CODES.MESSAGE_CATEGORY_NOT_FOUND,
      });
    });

    it("define as categorias da mensagem, lista a categoria e exclui sem apagar a mensagem", async () => {
      const escalas = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      const avisos = await saved.createMessageCategory({ name: "Avisos" }, ADMIN);
      await saved.favoriteMessage(IDS.group, "msg-group-1", ADMIN);

      await saved.setMessageCategories(
        IDS.group,
        "msg-group-1",
        { categoryIds: [avisos.id, escalas.id] },
        ADMIN,
      );
      await saved.setMessageCategories(IDS.direct, "msg-direct-3", { categoryIds: [escalas.id] }, ADMIN);

      const page = await saved.listCategoryMessages(escalas.id, {}, ADMIN);
      expect(page.totalCount).toBe(2);
      expect(page.items.map((item) => item.message.id)).toEqual(["msg-direct-3", "msg-group-1"]);
      expect(page.items[1].message.viewerMarks).toEqual({
        favorite: true,
        categories: [
          { id: escalas.id, name: "Escalas" },
          { id: avisos.id, name: "Avisos" },
        ],
      });
      const counts = (await saved.listMessageCategories(ADMIN)).items.map((item) => item.messagesCount);
      expect(counts).toEqual([2, 1]);

      await saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [avisos.id] }, ADMIN);
      await expect(saved.listCategoryMessages(escalas.id, {}, ADMIN)).resolves.toMatchObject({
        totalCount: 1,
      });

      await expect(saved.deleteMessageCategory(avisos.id, ADMIN)).resolves.toBeNull();
      const favorites = await saved.listFavoriteMessages({}, ADMIN);
      expect(favorites.items[0].message.viewerMarks).toEqual({ favorite: true, categories: [] });
    });

    it("recusa categoria de outra pessoa (404), repetida ou acima de 20 (400)", async () => {
      const mine = await saved.createMessageCategory({ name: "Escalas" }, ADMIN);
      const other = await saved.createMessageCategory({ name: "Escalas" }, CARLOS);

      await expectApiError(
        saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds: [mine.id, other.id] }, ADMIN),
        { status: 404, code: CODES.MESSAGE_CATEGORY_NOT_FOUND },
      );
      await expect(saved.listCategoryMessages(mine.id, {}, ADMIN)).resolves.toMatchObject({
        totalCount: 0,
      });

      for (const categoryIds of [[mine.id, mine.id], Array.from({ length: 21 }, (_, i) => `c${i}`)]) {
        const error = await expectApiError(
          saved.setMessageCategories(IDS.group, "msg-group-1", { categoryIds }, ADMIN),
          { status: 400, code: "VALIDATION_ERROR" },
        );
        expect(error.details).toEqual({ field: "categoryIds" });
      }
      await expectApiError(
        saved.setMessageCategories(IDS.group, "msg-direct-1", { categoryIds: [mine.id] }, ADMIN),
        { status: 404, code: CODES.MESSAGE_NOT_FOUND },
      );
    });
  });
});
