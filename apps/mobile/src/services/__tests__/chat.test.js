// Cliente e mock do Serviço de Chat (SPEC-022, T030 e T031), pelo contrato
// `chat.openapi.yaml`: rotas, query e corpo das 12 operações públicas; envelope
// `{ success, data }` e `{ success: false, error }`; paginação por cursor; e os
// erros `CONVERSATION_*` do mock de cliente.
//
// SPEC-024 (T025): as operações de mensagens e o ticket da conexão em tempo
// real, os formatos `Message` e `MessagePreview`, a idempotência por
// `clientMessageId` e as recusas 400, 403, 404 e 409 do mock de cliente.
//
// SPEC-023 (T003 e T004): as seis operações de Solicitações e do perfil
// restrito, `excludeRestricted`, `contactRestricted` e os campos novos de
// `viewer`, no cliente e no mock.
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
const { resetChatMock, simulateIncomingMessage } = require("../chat/chat-service.mock");
const { MockRealtimeSocket } = require("../chat/realtime/realtime-client.mock");
const { ApiRequestError } = require("../http/errors");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
const {
  MOCK_CHAT_CONVERSATION_IDS: IDS,
  propertyChannelIdOf,
} = require("../mocks/fixtures/chat-fixtures");
const { ROLES } = require("../permissions/roles");

const { CHANNEL_KIND, CHAT_ERROR_CODES, CONVERSATION_TYPE, HISTORY_ACTION } = chat;

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return { roles: [...account.roles], userId: account.id };
}

const ADMIN = contextOf("admin@sura.test");
const HR = contextOf("rh@sura.test");
const MANAGER = contextOf("gestor@sura.test");
const SECTOR_MANAGER = contextOf("gestor-setor@sura.test");
const INACTIVE_ACCOUNT = contextOf("inativo@sura.test");
// Colaboradores das fixtures de Usuários, sem conta de login.
const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const FERNANDA = { roles: [ROLES.EMPLOYEE], userId: "user-3" };
const JOAO_INACTIVE = "user-4";
const PATRICIA = "user-5";

async function expectApiError(promise, { status, code }) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject({ status, code });

  return error;
}

describe("chat-service pela API", () => {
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

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    calls = [];
  });

  afterEach(() => {
    delete global.fetch;
  });

  const url = (path) => `${API_BASE_URL}/api/v1${path}`;

  it("abre o envelope de sucesso e manda o token e o limite na lista", async () => {
    const data = { items: [{ id: "conv-1" }], nextCursor: "abc" };
    respond(200, { success: true, data });

    await expect(chat.listConversations({}, ADMIN)).resolves.toEqual(data);

    expect(calls[0].url).toBe(url("/chat/conversations?limit=30"));
    expect(calls[0].method).toBe("GET");
    expect(calls[0].headers.Authorization).toBe("Bearer access-1");
  });

  it("repassa o cursor e o limite em lista e histórico", async () => {
    respond(200, { success: true, data: { items: [], nextCursor: null } });

    await chat.listConversations({ cursor: "c/1", limit: 10 });
    await chat.listConversationHistory("conv 1", { cursor: "x" });

    expect(calls.map((call) => call.url)).toEqual([
      url("/chat/conversations?cursor=c%2F1&limit=10"),
      url("/chat/conversations/conv%201/history?cursor=x&limit=30"),
    ]);
  });

  it("monta rota, método e corpo de cada operação", async () => {
    respond(200, { success: true, data: { id: "conv-1" } });

    await chat.getConversation("conv-1");
    await chat.openDirectConversation({ userId: "user-2" });
    await chat.createGroup({ name: "Turno", participantIds: ["user-2"] });
    await chat.createChannel({ name: "Avisos", participantIds: ["user-2"] });
    await chat.createChannel({ name: "Avisos", participantIds: ["user-2"], publisherIds: ["user-2"] });
    await chat.listConversationParticipants("conv-1", { page: 2 });
    await chat.searchChatDirectory({ search: "  ana " });
    await chat.searchChatDirectory({ search: "   " });

    expect(calls.map(({ url: path, method, body }) => [path, method, body])).toEqual([
      [url("/chat/conversations/conv-1"), "GET", undefined],
      [url("/chat/direct-conversations"), "POST", { userId: "user-2" }],
      [url("/chat/groups"), "POST", { name: "Turno", participantIds: ["user-2"] }],
      [url("/chat/channels"), "POST", { name: "Avisos", participantIds: ["user-2"] }],
      [
        url("/chat/channels"),
        "POST",
        { name: "Avisos", participantIds: ["user-2"], publisherIds: ["user-2"] },
      ],
      [url("/chat/conversations/conv-1/participants?page=2&pageSize=20"), "GET", undefined],
      [url("/chat/directory?search=ana&page=1&pageSize=20"), "GET", undefined],
      [url("/chat/directory?page=1&pageSize=20"), "GET", undefined],
    ]);
  });

  it("devolve null nas operações sem corpo (HTTP 204)", async () => {
    respond(204);

    await expect(
      chat.addConversationParticipants("conv-1", { userIds: ["user-8"], canPublish: true }),
    ).resolves.toBeNull();
    await expect(
      chat.updateConversationParticipant("conv-1", "user-8", { canPublish: false }),
    ).resolves.toBeNull();
    await expect(chat.removeConversationParticipant("conv-1", "user-8")).resolves.toBeNull();
    await expect(chat.leaveConversation("conv-1")).resolves.toBeNull();
    await expect(chat.leaveConversation("conv-1", { newOwnerId: "user-3" })).resolves.toBeNull();

    expect(calls.map(({ url: path, method, body }) => [path, method, body])).toEqual([
      [
        url("/chat/conversations/conv-1/participants"),
        "POST",
        { userIds: ["user-8"], canPublish: true },
      ],
      [url("/chat/conversations/conv-1/participants/user-8"), "PATCH", { canPublish: false }],
      [url("/chat/conversations/conv-1/participants/user-8"), "DELETE", undefined],
      [url("/chat/conversations/conv-1/leave"), "POST", undefined],
      [url("/chat/conversations/conv-1/leave"), "POST", { newOwnerId: "user-3" }],
    ]);
  });

  it.each([
    [404, CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND, undefined],
    [409, CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED, undefined],
    [409, CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE, { unavailableUserIds: ["user-9"] }],
    [409, CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED, undefined],
  ])("transforma o envelope de erro %i %s em ApiRequestError", async (status, code, details) => {
    respond(status, { success: false, error: { code, message: "Recusado.", details } });

    const error = await expectApiError(chat.getConversation("conv-1"), { status, code });
    expect(error.message).toBe("Recusado.");
    expect(error.details).toEqual(details);
  });

  describe("mensagens (SPEC-024)", () => {
    const CLIENT_ID = "3f1c2b7e-8a4d-4c55-9a51-7d2f0e6b1a90";

    it("envia a mensagem com o clientMessageId e devolve o Message", async () => {
      const message = {
        id: "msg-1",
        conversationId: "conv-1",
        seq: 42,
        author: { id: "user-1", name: "Ana Lima", status: "active" },
        body: "Bom dia! 😊\nO quarto 204 já está liberado.",
        createdAt: "2026-12-04T12:00:00Z",
        clientMessageId: CLIENT_ID,
      };
      respond(201, { success: true, data: message });

      await expect(
        chat.sendMessage("conv 1", { clientMessageId: CLIENT_ID, body: message.body }),
      ).resolves.toEqual(message);

      expect(calls[0]).toMatchObject({
        url: url("/chat/conversations/conv%201/messages"),
        method: "POST",
        body: { clientMessageId: CLIENT_ID, body: message.body },
      });
      expect(calls[0].headers.Authorization).toBe("Bearer access-1");
    });

    it("lista as mensagens com o limite padrão e com afterSeq", async () => {
      respond(200, { success: true, data: { items: [], hasMore: false } });

      await expect(chat.listConversationMessages("conv-1")).resolves.toEqual({
        items: [],
        hasMore: false,
      });
      await chat.listConversationMessages("conv-1", { afterSeq: 41, limit: 100 });

      expect(calls.map((call) => [call.url, call.method])).toEqual([
        [url("/chat/conversations/conv-1/messages?limit=50"), "GET"],
        [url("/chat/conversations/conv-1/messages?afterSeq=41&limit=100"), "GET"],
      ]);
    });

    it("marca a leitura (HTTP 204) e pede o ticket da conexão", async () => {
      respond(204);
      await expect(chat.markConversationRead("conv-1", { lastReadSeq: 42 })).resolves.toBeNull();

      const ticket = {
        ticket: "abc",
        url: "wss://sura.example/api/v1/chat/realtime?ticket=abc",
        expiresAt: "2026-12-04T12:01:00Z",
        connectionExpiresAt: "2026-12-04T12:15:00Z",
      };
      respond(201, { success: true, data: ticket });
      await expect(chat.createRealtimeTicket()).resolves.toEqual(ticket);

      expect(calls.map(({ url: path, method, body }) => [path, method, body])).toEqual([
        [url("/chat/conversations/conv-1/read"), "POST", { lastReadSeq: 42 }],
        [url("/chat/realtime/tickets"), "POST", undefined],
      ]);
    });

    it("transforma o 409 MESSAGE_CLIENT_ID_CONFLICT em ApiRequestError", async () => {
      respond(409, {
        success: false,
        error: { code: CHAT_ERROR_CODES.MESSAGE_CLIENT_ID_CONFLICT, message: "Recusado." },
      });

      await expectApiError(chat.sendMessage("conv-1", { clientMessageId: CLIENT_ID, body: "oi" }), {
        status: 409,
        code: CHAT_ERROR_CODES.MESSAGE_CLIENT_ID_CONFLICT,
      });
    });
  });
});

describe("chat-service pelo mock", () => {
  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetChatMock();
  });

  async function allConversations(context, limit = 100) {
    const items = [];
    let cursor;

    do {
      const page = await chat.listConversations({ cursor, limit }, context);
      items.push(...page.items);
      cursor = page.nextCursor ?? undefined;
    } while (cursor);

    return items;
  }

  /**
   * O `resetChatMock` cria os canais das propriedades com o horário do momento.
   * Uma mensagem gravada no mesmo milissegundo empata com eles, e o desempate
   * pelo `id` põe o canal na frente. Esperar o relógio andar evita o empate.
   */
  function waitNextMillisecond() {
    const start = Date.now();
    while (Date.now() <= start);
  }

  describe("lista de conversas", () => {
    it("traz os cinco tipos de exemplo, da atividade mais recente para a mais antiga", async () => {
      const items = await allConversations(ADMIN);
      const byId = new Map(items.map((item) => [item.id, item]));

      expect(byId.get(IDS.general)).toMatchObject({
        type: CONVERSATION_TYPE.CHANNEL,
        channelKind: CHANNEL_KIND.GENERAL,
        readOnly: false,
        viewer: { role: "member", canPublish: true, canManageParticipants: false, canLeave: false },
      });
      expect(byId.get(propertyChannelIdOf("property-1"))).toMatchObject({
        channelKind: CHANNEL_KIND.PROPERTY,
        property: { id: "property-1", status: "active" },
        viewer: { canPublish: true, canLeave: false },
      });
      expect(byId.get(IDS.direct)).toMatchObject({
        type: CONVERSATION_TYPE.DIRECT,
        counterpart: { id: "user-2", name: "Carlos Menezes", status: "active" },
        readOnly: false,
      });
      expect(byId.get(IDS.group)).toMatchObject({
        type: CONVERSATION_TYPE.GROUP,
        name: "Turno da noite",
        viewer: { role: "owner", canPublish: true, canManageParticipants: true, canLeave: true },
      });
      expect(byId.get(IDS.manualChannel)).toMatchObject({
        channelKind: CHANNEL_KIND.MANUAL,
        name: "Gerentes regionais",
        viewer: { role: "owner", canPublish: true, canManageParticipants: true, canLeave: true },
      });

      const dates = items.map((item) => item.lastActivityAt);
      expect([...dates].sort().reverse()).toEqual(dates);
    });

    it("nunca expõe telefone nem e-mail do colega", async () => {
      const items = await allConversations(ADMIN);
      const counterpart = items.find((item) => item.id === IDS.direct).counterpart;

      expect(Object.keys(counterpart).sort()).toEqual(["id", "jobTitle", "name", "property", "status"]);
    });

    it("marca só leitura a conversa 1 pra 1 com o colega inativo (DEC-007 q2)", async () => {
      const items = await allConversations(ADMIN);

      expect(items.find((item) => item.id === IDS.directInactive)).toMatchObject({
        counterpart: { id: JOAO_INACTIVE, status: "inactive" },
        readOnly: true,
        viewer: { canPublish: false },
      });
    });

    it("sem a permissão, não publica no canal geral, mas publica no da propriedade", async () => {
      const items = await allConversations(CARLOS);

      expect(items.find((item) => item.id === IDS.general).viewer.canPublish).toBe(false);
      expect(
        items.find((item) => item.id === propertyChannelIdOf("property-4")).viewer.canPublish,
      ).toBe(true);
    });

    it("no grupo de outro dono e no canal manual sem liberação, não gerencia nem publica", async () => {
      const adminItems = await allConversations(ADMIN);
      const sectorItems = await allConversations(SECTOR_MANAGER);

      // SPEC-026: `joinedAt` e `lastReadSeq` também vêm no `viewer`.
      expect(adminItems.find((item) => item.id === IDS.otherOwnerGroup).viewer).toEqual({
        role: "member",
        canPublish: true,
        canManageParticipants: false,
        canLeave: true,
        joinedAt: expect.any(String),
        lastReadSeq: 0,
        // SPEC-031: o admin tem `chat.messages.moderate` (ADR-063, item 1).
        canModerateMessages: true,
        // SPEC-034: só o dono do grupo e, no canal manual, o dono ou `chat.channels.manage` fixam.
        canPinMessages: false,
      });
      expect(sectorItems.find((item) => item.id === IDS.manualChannel).viewer).toEqual({
        role: "member",
        canPublish: false,
        canManageParticipants: false,
        canLeave: true,
        joinedAt: expect.any(String),
        lastReadSeq: 1,
        canModerateMessages: false,
        // SPEC-034: só o dono do grupo e, no canal manual, o dono ou `chat.channels.manage` fixam.
        canPinMessages: false,
      });
    });

    it("a conversa 1 pra 1 nova aparece só para quem a abriu", async () => {
      const opened = await chat.openDirectConversation({ userId: FERNANDA.userId }, CARLOS);

      expect((await allConversations(CARLOS)).map((item) => item.id)).toContain(opened.id);
      expect((await allConversations(FERNANDA)).map((item) => item.id)).not.toContain(opened.id);
    });

    it("colaborador que não está ativo recebe a lista vazia", async () => {
      await expect(chat.listConversations({}, INACTIVE_ACCOUNT)).resolves.toEqual({
        items: [],
        nextCursor: null,
      });
    });

    it("pagina por cursor sem repetir nem pular itens", async () => {
      const expected = (await chat.listConversations({ limit: 100 }, ADMIN)).items.map(
        (item) => item.id,
      );
      const first = await chat.listConversations({ limit: 2 }, ADMIN);
      const ids = await allConversations(ADMIN, 2);

      expect(first.items).toHaveLength(2);
      expect(first.nextCursor).toEqual(expect.any(String));
      expect(ids.map((item) => item.id)).toEqual(expected);
    });

    it("recusa cursor de outro limite, cursor inválido e limite fora da faixa", async () => {
      const { nextCursor } = await chat.listConversations({ limit: 2 }, ADMIN);

      for (const params of [
        { cursor: nextCursor, limit: 3 },
        { cursor: "lixo" },
        { limit: 0 },
        { limit: 101 },
      ]) {
        const error = await expectApiError(chat.listConversations(params, ADMIN), {
          status: 400,
          code: "VALIDATION_ERROR",
        });
        expect(["cursor", "limit"]).toContain(error.details.field);
      }
    });
  });

  describe("detalhe e participantes", () => {
    it("devolve o detalhe com o dono e a quantidade de participantes", async () => {
      await expect(chat.getConversation(IDS.group, CARLOS)).resolves.toMatchObject({
        id: IDS.group,
        participantsCount: 4,
        owner: { id: ADMIN.userId, name: "Administrador SURA" },
        createdAt: expect.any(String),
        viewer: { role: "member", canManageParticipants: false },
      });
    });

    it("responde 404 CONVERSATION_NOT_FOUND para inexistente e para quem não participa", async () => {
      await expectApiError(chat.getConversation("conv-inexistente", ADMIN), {
        status: 404,
        code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
      });
      await expectApiError(chat.getConversation(IDS.group, HR), {
        status: 404,
        code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
      });
      await expectApiError(chat.listConversationHistory(IDS.group, {}, HR), {
        status: 404,
        code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
      });
    });

    it("lista o dono primeiro, com paginação por página", async () => {
      const result = await chat.listConversationParticipants(IDS.manualChannel, { pageSize: 2 }, ADMIN);

      expect(result.pagination).toEqual({ page: 1, pageSize: 2, totalItems: 4, totalPages: 2 });
      expect(result.items[0]).toMatchObject({
        profile: { id: ADMIN.userId },
        role: "owner",
        canPublish: true,
        joinedAt: expect.any(String),
      });

      const all = await chat.listConversationParticipants(IDS.manualChannel, {}, ADMIN);
      const publishers = all.items.filter((item) => item.canPublish).map((item) => item.profile.id);
      expect(publishers.sort()).toEqual([ADMIN.userId, HR.userId].sort());
    });
  });

  describe("conversa 1 pra 1", () => {
    it("devolve a conversa existente em vez de criar outra", async () => {
      const first = await chat.openDirectConversation({ userId: "user-2" }, ADMIN);

      expect(first.id).toBe(IDS.direct);
    });

    it("cria uma só conversa por par", async () => {
      const first = await chat.openDirectConversation({ userId: PATRICIA }, ADMIN);
      const second = await chat.openDirectConversation({ userId: PATRICIA }, ADMIN);

      expect(second.id).toBe(first.id);
      expect(first).toMatchObject({ type: CONVERSATION_TYPE.DIRECT, participantsCount: 2 });
    });

    it("recusa o próprio colaborador com VALIDATION_ERROR", async () => {
      await expectApiError(chat.openDirectConversation({ userId: ADMIN.userId }, ADMIN), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
    });

    it("recusa colega inativo sem conversa, mas devolve a existente só leitura", async () => {
      const error = await expectApiError(
        chat.openDirectConversation({ userId: JOAO_INACTIVE }, CARLOS),
        { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE },
      );
      expect(error.details).toEqual({ unavailableUserIds: [JOAO_INACTIVE] });

      await expect(
        chat.openDirectConversation({ userId: JOAO_INACTIVE }, ADMIN),
      ).resolves.toMatchObject({ id: IDS.directInactive, readOnly: true });
    });

    it("recusa quem não está ativo com CONVERSATION_ACTION_NOT_ALLOWED", async () => {
      await expectApiError(chat.openDirectConversation({ userId: "user-2" }, INACTIVE_ACCOUNT), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
      });
    });
  });

  describe("grupos e canais manuais", () => {
    it("cria o grupo com quem cria como dono, e o grupo aparece aos participantes", async () => {
      const group = await chat.createGroup(
        { name: "  Equipe  ", participantIds: [CARLOS.userId, ADMIN.userId] },
        ADMIN,
      );

      expect(group).toMatchObject({
        type: CONVERSATION_TYPE.GROUP,
        name: "Equipe",
        participantsCount: 2,
        owner: { id: ADMIN.userId },
      });
      expect((await allConversations(CARLOS)).map((item) => item.id)).toContain(group.id);

      // DEC-027 q6: a criação e, logo depois, um `participantAdded` por participante inicial.
      const history = await chat.listConversationHistory(group.id, {}, CARLOS);
      expect(history.items).toHaveLength(2);
      expect(history.items[0]).toMatchObject({
        action: HISTORY_ACTION.PARTICIPANT_ADDED,
        actor: { id: ADMIN.userId },
        subject: { id: CARLOS.userId },
      });
      expect(history.items[1]).toMatchObject({
        action: HISTORY_ACTION.CONVERSATION_CREATED,
        actor: { id: ADMIN.userId },
      });
    });

    it("recusa grupo só com quem cria e com nome vazio", async () => {
      await expectApiError(chat.createGroup({ name: "X", participantIds: [ADMIN.userId] }, ADMIN), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
      await expectApiError(chat.createGroup({ name: " ", participantIds: ["user-2"] }, ADMIN), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
    });

    it("recusa participante inativo, listando os recusados, e não cria nada", async () => {
      const before = (await allConversations(ADMIN)).length;
      const error = await expectApiError(
        chat.createGroup({ name: "Grupo", participantIds: ["user-2", JOAO_INACTIVE, "user-x"] }, ADMIN),
        { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE },
      );

      expect(error.details.unavailableUserIds).toEqual([JOAO_INACTIVE, "user-x"]);
      expect(await allConversations(ADMIN)).toHaveLength(before);
    });

    it("canal manual exige chat.channels.create", async () => {
      const error = await expectApiError(
        chat.createChannel({ name: "Avisos", participantIds: ["user-2"] }, CARLOS),
        { status: 403, code: "FORBIDDEN" },
      );
      expect(error.details).toEqual({ requiredPermission: "chat.channels.create" });

      const channel = await chat.createChannel(
        { name: "Avisos", participantIds: ["user-2", "user-3"], publisherIds: ["user-2"] },
        MANAGER,
      );
      expect(channel).toMatchObject({
        channelKind: CHANNEL_KIND.MANUAL,
        viewer: { role: "owner", canPublish: true },
      });
      expect((await chat.getConversation(channel.id, CARLOS)).viewer.canPublish).toBe(true);
      expect((await chat.getConversation(channel.id, FERNANDA)).viewer.canPublish).toBe(false);
    });

    it("recusa publicador fora dos participantes", async () => {
      await expectApiError(
        chat.createChannel({ name: "Avisos", participantIds: ["user-2"], publisherIds: ["user-3"] }, ADMIN),
        { status: 400, code: "VALIDATION_ERROR" },
      );
    });
  });

  describe("gestão de participantes", () => {
    it("o dono adiciona e remove; quem já participa é ignorado", async () => {
      await expect(
        chat.addConversationParticipants(IDS.group, { userIds: [PATRICIA, "user-2"] }, ADMIN),
      ).resolves.toBeNull();
      expect((await chat.getConversation(IDS.group, ADMIN)).participantsCount).toBe(5);

      await expect(chat.removeConversationParticipant(IDS.group, PATRICIA, ADMIN)).resolves.toBeNull();
      await expect(chat.removeConversationParticipant(IDS.group, PATRICIA, ADMIN)).resolves.toBeNull();
      // SPEC-026: quem foi removido lê a conversa, só para leitura.
      expect((await chat.getConversation(IDS.group, { userId: PATRICIA })).viewer).toMatchObject({
        canPublish: false,
        leftReason: "removed",
      });
    });

    it("quem entra não vê o histórico anterior à entrada (DEC-017 q3)", async () => {
      await chat.addConversationParticipants(IDS.group, { userIds: [PATRICIA] }, ADMIN);
      const { items } = await chat.listConversationHistory(IDS.group, {}, { userId: PATRICIA });

      expect(items.map((item) => item.action)).toEqual([HISTORY_ACTION.PARTICIPANT_ADDED]);
    });

    it("recusa gestão no grupo sem ser dono, na conversa 1 pra 1 e no canal automático", async () => {
      for (const [conversationId, context] of [
        [IDS.group, CARLOS],
        [IDS.direct, ADMIN],
        [IDS.general, ADMIN],
      ]) {
        await expectApiError(
          chat.addConversationParticipants(conversationId, { userIds: [PATRICIA] }, context),
          { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED },
        );
      }
    });

    it("no canal manual, quem não é dono e não tem chat.channels.manage recebe 403", async () => {
      const error = await expectApiError(
        chat.addConversationParticipants(IDS.manualChannel, { userIds: [PATRICIA] }, HR),
        { status: 403, code: "FORBIDDEN" },
      );
      expect(error.details).toEqual({ requiredPermission: "chat.channels.manage" });
    });

    it("recusa canPublish no grupo e remoção do dono ou de si mesmo", async () => {
      await expectApiError(
        chat.addConversationParticipants(IDS.group, { userIds: [PATRICIA], canPublish: true }, ADMIN),
        { status: 400, code: "VALIDATION_ERROR" },
      );
      await expectApiError(chat.removeConversationParticipant(IDS.group, ADMIN.userId, ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
      });
      await expectApiError(
        chat.removeConversationParticipant(IDS.otherOwnerGroup, MANAGER.userId, MANAGER),
        { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED },
      );
    });

    it("libera e retira a publicação no canal manual", async () => {
      await chat.updateConversationParticipant(
        IDS.manualChannel,
        SECTOR_MANAGER.userId,
        { canPublish: true },
        ADMIN,
      );
      expect((await chat.getConversation(IDS.manualChannel, SECTOR_MANAGER)).viewer.canPublish).toBe(
        true,
      );

      const { items } = await chat.listConversationHistory(IDS.manualChannel, {}, ADMIN);
      expect(items[0]).toMatchObject({
        action: HISTORY_ACTION.PUBLISHER_GRANTED,
        subject: { id: SECTOR_MANAGER.userId },
      });
    });

    it("recusa liberar o dono, quem não participa e fora do canal manual", async () => {
      await expectApiError(
        chat.updateConversationParticipant(IDS.manualChannel, ADMIN.userId, { canPublish: false }, ADMIN),
        { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED },
      );
      const error = await expectApiError(
        chat.updateConversationParticipant(IDS.manualChannel, PATRICIA, { canPublish: true }, ADMIN),
        { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE },
      );
      expect(error.details).toEqual({ unavailableUserIds: [PATRICIA] });
      await expectApiError(
        chat.updateConversationParticipant(IDS.group, "user-2", { canPublish: true }, ADMIN),
        { status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED },
      );
    });
  });

  describe("saída", () => {
    it("recusa sair do canal geral, do canal da propriedade e da conversa 1 pra 1", async () => {
      for (const conversationId of [IDS.general, propertyChannelIdOf("property-1"), IDS.direct]) {
        await expectApiError(chat.leaveConversation(conversationId, {}, ADMIN), {
          status: 409,
          code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
        });
      }
    });

    it("o dono precisa indicar o sucessor entre os participantes", async () => {
      await expectApiError(chat.leaveConversation(IDS.group, {}, ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED,
      });
      await expectApiError(chat.leaveConversation(IDS.group, { newOwnerId: PATRICIA }, ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED,
      });

      await expect(
        chat.leaveConversation(IDS.group, { newOwnerId: CARLOS.userId }, ADMIN),
      ).resolves.toBeNull();

      expect((await chat.getConversation(IDS.group, CARLOS)).owner.id).toBe(CARLOS.userId);
      // DEC-086 q1 (SPEC-026): a conversa continua na lista, só para leitura.
      const left = (await allConversations(ADMIN)).find((item) => item.id === IDS.group);
      expect(left.viewer).toMatchObject({ canPublish: false, canLeave: false, leftReason: "left" });

      const { items } = await chat.listConversationHistory(IDS.group, {}, CARLOS);
      expect(items.slice(0, 2).map((item) => item.action).sort()).toEqual(
        [HISTORY_ACTION.OWNER_CHANGED, HISTORY_ACTION.PARTICIPANT_LEFT].sort(),
      );
    });

    it("quem não é dono sai sem indicar ninguém", async () => {
      await expect(chat.leaveConversation(IDS.otherOwnerGroup, {}, ADMIN)).resolves.toBeNull();
      // SPEC-026: quem saiu lê a conversa, só para leitura.
      expect((await chat.getConversation(IDS.otherOwnerGroup, ADMIN)).viewer).toMatchObject({
        canLeave: false,
        leftReason: "left",
      });
    });
  });

  describe("histórico", () => {
    it("pagina por cursor", async () => {
      const first = await chat.listConversationHistory(IDS.manualChannel, { limit: 1 }, ADMIN);
      const second = await chat.listConversationHistory(
        IDS.manualChannel,
        { cursor: first.nextCursor, limit: 1 },
        ADMIN,
      );

      expect(first.items).toHaveLength(1);
      expect(second.items).toHaveLength(1);
      expect(second.items[0].id).not.toBe(first.items[0].id);
      expect(second.items[0].occurredAt <= first.items[0].occurredAt).toBe(true);
    });
  });

  describe("diretório", () => {
    it("busca colegas ativos pelo nome, sem acento e sem o próprio colaborador", async () => {
      const result = await chat.searchChatDirectory({ search: "patricia" }, ADMIN);

      expect(result.items).toEqual([
        expect.objectContaining({ id: PATRICIA, name: "Patrícia Alves", status: "active" }),
      ]);
      expect(result.items[0]).not.toHaveProperty("email");
      expect(result.items[0]).not.toHaveProperty("phone");

      const all = await chat.searchChatDirectory({ pageSize: 100 }, ADMIN);
      const ids = all.items.map((item) => item.id);
      expect(ids).not.toContain(ADMIN.userId);
      expect(ids).not.toContain(JOAO_INACTIVE);
      expect(all.pagination.totalItems).toBe(all.items.length);
    });

    it("sem resultado, devolve lista vazia; busca curta é VALIDATION_ERROR", async () => {
      await expect(chat.searchChatDirectory({ search: "zzzz" }, ADMIN)).resolves.toMatchObject({
        items: [],
        pagination: { totalItems: 0 },
      });
      await expectApiError(chat.searchChatDirectory({ search: "a" }, ADMIN), {
        status: 400,
        code: "VALIDATION_ERROR",
      });
    });
  });

  describe("mensagens (SPEC-024)", () => {
    let uuidSequence = 0;
    const nextClientId = () => {
      uuidSequence += 1;

      return `00000000-0000-4000-8000-${String(uuidSequence).padStart(12, "0")}`;
    };
    const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

    async function summaryOf(conversationId, context) {
      return (await allConversations(context)).find((item) => item.id === conversationId);
    }

    async function openSocket(context) {
      const { url } = await chat.createRealtimeTicket(context);
      const socket = new MockRealtimeSocket(url);
      const events = [];
      socket.onmessage = (event) => events.push(JSON.parse(event.data));
      await flush();

      return { socket, events };
    }

    it("a lista traz a prévia, o último seq e a marca de não lida", async () => {
      const direct = await summaryOf(IDS.direct, ADMIN);

      expect(direct).toMatchObject({
        lastSeq: 3,
        hasUnread: true,
        lastMessage: {
          seq: 3,
          authorId: CARLOS.userId,
          authorName: "Carlos Menezes",
          body: "Pode me mandar a escala de amanhã?",
        },
      });
      expect(Object.keys(direct.lastMessage).sort()).toEqual(
        ["authorId", "authorName", "body", "createdAt", "id", "kind", "seq"].sort(),
      );
      expect((await summaryOf(IDS.group, ADMIN)).hasUnread).toBe(false);
      expect(await summaryOf(IDS.general, ADMIN)).toMatchObject({ lastSeq: 0, hasUnread: false });
      expect(await summaryOf(IDS.general, ADMIN)).not.toHaveProperty("lastMessage");
      await expect(chat.getConversation(IDS.direct, ADMIN)).resolves.toMatchObject({
        lastSeq: 3,
        hasUnread: true,
        lastMessage: { seq: 3 },
      });
    });

    it("lista as mensagens em ordem crescente de seq, com o autor, e pagina com hasMore", async () => {
      const all = await chat.listConversationMessages(IDS.group, {}, ADMIN);

      expect(all.hasMore).toBe(false);
      expect(all.items.map((item) => item.seq)).toEqual([1, 2, 3]);
      expect(all.items[0]).toEqual({
        id: "msg-group-1",
        conversationId: IDS.group,
        seq: 1,
        author: expect.objectContaining({ id: CARLOS.userId, name: "Carlos Menezes" }),
        kind: "text",
        body: "Pessoal, o hóspede do 304 pediu late checkout.",
        createdAt: expect.any(String),
        // SPEC-034: as mensagens lidas pela própria pessoa trazem as marcas dela.
        viewerMarks: { favorite: false, categories: [] },
      });

      const latest = await chat.listConversationMessages(IDS.group, { limit: 2 }, ADMIN);
      expect(latest.items.map((item) => item.seq)).toEqual([2, 3]);
      expect(latest.hasMore).toBe(true);

      const after = await chat.listConversationMessages(IDS.group, { afterSeq: 1, limit: 1 }, ADMIN);
      expect(after.items.map((item) => item.seq)).toEqual([2]);
      expect(after.hasMore).toBe(true);

      for (const params of [{ limit: 0 }, { limit: 101 }, { afterSeq: -1 }]) {
        await expectApiError(chat.listConversationMessages(IDS.group, params, ADMIN), {
          status: 400,
          code: "VALIDATION_ERROR",
        });
      }
    });

    it("quem entra depois só vê as mensagens dali em diante (DEC-017 q3)", async () => {
      await chat.addConversationParticipants(
        IDS.otherOwnerGroup,
        { userIds: [FERNANDA.userId] },
        MANAGER,
      );

      await expect(
        chat.listConversationMessages(IDS.otherOwnerGroup, {}, FERNANDA),
      ).resolves.toEqual({ items: [], hasMore: false, hasMoreBefore: false, hasMoreAfter: false });
      const summary = await summaryOf(IDS.otherOwnerGroup, FERNANDA);
      expect(summary.hasUnread).toBe(false);
      expect(summary).not.toHaveProperty("lastMessage");

      await chat.sendMessage(
        IDS.otherOwnerGroup,
        { clientMessageId: nextClientId(), body: "Bem-vinda, Fernanda!" },
        MANAGER,
      );

      const { items } = await chat.listConversationMessages(IDS.otherOwnerGroup, {}, FERNANDA);
      expect(items.map((item) => item.body)).toEqual(["Bem-vinda, Fernanda!"]);
      expect((await summaryOf(IDS.otherOwnerGroup, FERNANDA)).hasUnread).toBe(true);
    });

    it("grava com o seq seguinte, sobe a conversa e marca não lida só para os outros", async () => {
      const clientMessageId = nextClientId();
      const body = "Bom dia! 😊\nO quarto 204 já está liberado.";

      waitNextMillisecond();
      const sent = await chat.sendMessage(IDS.group, { clientMessageId, body }, CARLOS);

      expect(sent).toEqual({
        id: expect.any(String),
        conversationId: IDS.group,
        seq: 4,
        author: expect.objectContaining({ id: CARLOS.userId }),
        kind: "text",
        body,
        createdAt: expect.any(String),
        clientMessageId,
        // SPEC-031: o prazo para editar e excluir, só ao autor.
        editableUntil: expect.any(String),
        // SPEC-025: o status, só ao autor, e no grupo as contagens (DEC-085 q1).
        deliveryStatus: "sent",
        readCount: 0,
        recipientsCount: 3,
      });

      const adminList = await allConversations(ADMIN);
      expect(adminList[0]).toMatchObject({
        id: IDS.group,
        lastSeq: 4,
        hasUnread: true,
        lastMessage: { id: sent.id, authorName: "Carlos Menezes", body },
      });
      expect((await summaryOf(IDS.group, CARLOS)).hasUnread).toBe(false);

      const forAdmin = await chat.listConversationMessages(IDS.group, { afterSeq: 3 }, ADMIN);
      expect(forAdmin.items).toHaveLength(1);
      expect(forAdmin.items[0]).not.toHaveProperty("clientMessageId");
    });

    it("corta a prévia em 200 pontos de código e aceita 4.000 emoji", async () => {
      const body = "😀".repeat(4000);

      await chat.sendMessage(IDS.group, { clientMessageId: nextClientId(), body }, ADMIN);

      const { lastMessage } = await summaryOf(IDS.group, CARLOS);
      expect(Array.from(lastMessage.body)).toHaveLength(200);
      expect(body.startsWith(lastMessage.body)).toBe(true);
    });

    it("a primeira mensagem faz a conversa 1 pra 1 aparecer para o colega em Solicitações", async () => {
      const opened = await chat.openDirectConversation({ userId: FERNANDA.userId }, CARLOS);
      expect((await allConversations(FERNANDA)).map((item) => item.id)).not.toContain(opened.id);

      await chat.sendMessage(opened.id, { clientMessageId: nextClientId(), body: "Oi!" }, CARLOS);

      // SPEC-023: a conversa nova chega em Solicitações, fora da lista principal.
      expect((await allConversations(FERNANDA)).map((item) => item.id)).not.toContain(opened.id);
      const requests = await chat.listConversationRequests({}, FERNANDA);
      expect(requests.items).toEqual([
        expect.objectContaining({ conversationId: opened.id, status: "pending", excerpt: "Oi!" }),
      ]);

      await chat.acceptConversationRequest(opened.id, FERNANDA);

      expect(await summaryOf(opened.id, FERNANDA)).toMatchObject({
        hasUnread: true,
        lastMessage: { body: "Oi!" },
      });
    });

    describe("idempotência por clientMessageId", () => {
      it("o mesmo id com o mesmo texto devolve a mensagem gravada, sem gravar de novo", async () => {
        const input = { clientMessageId: nextClientId(), body: "Uma vez só" };

        const first = await chat.sendMessage(IDS.group, input, ADMIN);
        const second = await chat.sendMessage(IDS.group, input, ADMIN);

        expect(second).toEqual(first);
        expect((await summaryOf(IDS.group, ADMIN)).lastSeq).toBe(4);
      });

      it("o mesmo id com texto ou conversa diferente é MESSAGE_CLIENT_ID_CONFLICT", async () => {
        const clientMessageId = nextClientId();
        await chat.sendMessage(IDS.group, { clientMessageId, body: "Original" }, ADMIN);

        await expectApiError(
          chat.sendMessage(IDS.group, { clientMessageId, body: "Outro texto" }, ADMIN),
          { status: 409, code: CHAT_ERROR_CODES.MESSAGE_CLIENT_ID_CONFLICT },
        );
        await expectApiError(
          chat.sendMessage(IDS.direct, { clientMessageId, body: "Original" }, ADMIN),
          { status: 409, code: CHAT_ERROR_CODES.MESSAGE_CLIENT_ID_CONFLICT },
        );
        expect((await summaryOf(IDS.group, ADMIN)).lastSeq).toBe(4);
        expect((await summaryOf(IDS.direct, ADMIN)).lastSeq).toBe(3);
      });

      it("o id é de cada autor: outro colaborador pode repetir o valor", async () => {
        const clientMessageId = nextClientId();
        await chat.sendMessage(IDS.group, { clientMessageId, body: "De um" }, ADMIN);

        await expect(
          chat.sendMessage(IDS.group, { clientMessageId, body: "De outro" }, CARLOS),
        ).resolves.toMatchObject({ seq: 5 });
      });
    });

    describe("recusas", () => {
      it.each([
        ["vazio", ""],
        ["só espaços", "   \n\t "],
        ["acima de 4.000 pontos de código", "😀".repeat(4001)],
        ["com caractere de controle", "oi\u0007"],
        ["que não é texto", 42],
      ])("texto %s é VALIDATION_ERROR em body", async (_label, body) => {
        const error = await expectApiError(
          chat.sendMessage(IDS.group, { clientMessageId: nextClientId(), body }, ADMIN),
          { status: 400, code: "VALIDATION_ERROR" },
        );

        expect(error.details.field).toBe("body");
      });

      it("clientMessageId que não é UUID é VALIDATION_ERROR", async () => {
        const error = await expectApiError(
          chat.sendMessage(IDS.group, { clientMessageId: "abc", body: "oi" }, ADMIN),
          { status: 400, code: "VALIDATION_ERROR" },
        );

        expect(error.details.field).toBe("clientMessageId");
      });

      it("quem não participa, ou saiu, recebe 404 no envio e na leitura marcada; na lista, só quem nunca participou (SPEC-026)", async () => {
        await chat.leaveConversation(IDS.otherOwnerGroup, {}, ADMIN);

        const notFound = { status: 404, code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND };
        for (const [conversationId, context] of [
          [IDS.otherOwnerGroup, ADMIN],
          [IDS.direct, FERNANDA],
        ]) {
          await expectApiError(
            chat.sendMessage(conversationId, { clientMessageId: nextClientId(), body: "oi" }, context),
            notFound,
          );
          await expectApiError(
            chat.markConversationRead(conversationId, { lastReadSeq: 1 }, context),
            notFound,
          );
        }
        await expectApiError(chat.listConversationMessages(IDS.direct, {}, FERNANDA), notFound);
        await expect(
          chat.listConversationMessages(IDS.otherOwnerGroup, {}, ADMIN),
        ).resolves.toMatchObject({ hasMoreAfter: false });
      });

      it("canal geral sem chat.generalChannel.publish é 403 FORBIDDEN (ADR-019)", async () => {
        const error = await expectApiError(
          chat.sendMessage(IDS.general, { clientMessageId: nextClientId(), body: "oi" }, CARLOS),
          { status: 403, code: "FORBIDDEN" },
        );

        expect(error.details).toEqual({ requiredPermission: "chat.generalChannel.publish" });
        await expect(
          chat.sendMessage(IDS.general, { clientMessageId: nextClientId(), body: "Aviso" }, ADMIN),
        ).resolves.toMatchObject({ seq: 1 });
      });

      it("conversa só leitura e canal manual sem liberação são 409 (DEC-007 q2)", async () => {
        const notAllowed = {
          status: 409,
          code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
        };

        await expectApiError(
          chat.sendMessage(IDS.directInactive, { clientMessageId: nextClientId(), body: "oi" }, ADMIN),
          notAllowed,
        );
        await expectApiError(
          chat.sendMessage(
            IDS.manualChannel,
            { clientMessageId: nextClientId(), body: "oi" },
            SECTOR_MANAGER,
          ),
          notAllowed,
        );
        await expect(
          chat.sendMessage(IDS.manualChannel, { clientMessageId: nextClientId(), body: "oi" }, HR),
        ).resolves.toMatchObject({ seq: 2 });
      });
    });

    describe("marca de leitura", () => {
      it("só avança, fica limitada ao último seq e tira a marca de não lida", async () => {
        await expect(
          chat.markConversationRead(IDS.direct, { lastReadSeq: 99 }, ADMIN),
        ).resolves.toBeNull();
        expect((await summaryOf(IDS.direct, ADMIN)).hasUnread).toBe(false);

        // A marca ficou em 3, não em 99: a mensagem 4 volta a ser não lida.
        simulateIncomingMessage(IDS.direct, CARLOS.userId, "Mais uma");
        expect((await summaryOf(IDS.direct, ADMIN)).hasUnread).toBe(true);

        await chat.markConversationRead(IDS.direct, { lastReadSeq: 1 }, ADMIN);
        expect((await summaryOf(IDS.direct, ADMIN)).hasUnread).toBe(true);
        await chat.markConversationRead(IDS.direct, { lastReadSeq: 4 }, ADMIN);
        expect((await summaryOf(IDS.direct, ADMIN)).hasUnread).toBe(false);
      });

      it("recusa lastReadSeq negativo ou que não é inteiro", async () => {
        for (const lastReadSeq of [-1, 1.5, "3"]) {
          await expectApiError(chat.markConversationRead(IDS.direct, { lastReadSeq }, ADMIN), {
            status: 400,
            code: "VALIDATION_ERROR",
          });
        }
      });
    });

    describe("ticket e entrega em tempo real", () => {
      it("emite o ticket no formato do contrato, com validade de 60 segundos", async () => {
        const before = Date.now();
        const ticket = await chat.createRealtimeTicket(ADMIN);

        expect(Object.keys(ticket).sort()).toEqual(
          ["connectionExpiresAt", "expiresAt", "ticket", "url"].sort(),
        );
        expect(ticket.url).toContain(`ticket=${encodeURIComponent(ticket.ticket)}`);
        expect(Date.parse(ticket.expiresAt) - before).toBeLessThanOrEqual(60 * 1000 + 50);
        expect(Date.parse(ticket.connectionExpiresAt)).toBeGreaterThan(Date.parse(ticket.expiresAt));
      });

      it("colaborador que não está ativo no Chat recebe 409", async () => {
        await expectApiError(chat.createRealtimeTicket(INACTIVE_ACCOUNT), {
          status: 409,
          code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
        });
      });

      it("o ticket vale um uso só", async () => {
        const { url } = await chat.createRealtimeTicket(ADMIN);
        const first = new MockRealtimeSocket(url);
        const second = new MockRealtimeSocket(url);
        const opened = [];
        first.onopen = () => opened.push("primeira");
        second.onopen = () => opened.push("segunda");
        second.onclose = () => opened.push("segunda recusada");
        await flush();

        expect(opened).toEqual(["primeira", "segunda recusada"]);
        first.close();
      });

      it("entrega message.created aos participantes, com clientMessageId só ao autor", async () => {
        const author = await openSocket(ADMIN);
        const colleague = await openSocket(CARLOS);
        const outsider = await openSocket(HR);
        const clientMessageId = nextClientId();

        const sent = await chat.sendMessage(IDS.group, { clientMessageId, body: "Ao vivo" }, ADMIN);
        await flush();

        expect(author.events).toEqual([
          {
            type: "message.created",
            eventId: expect.any(String),
            occurredAt: expect.any(String),
            data: { message: sent },
          },
        ]);
        expect(colleague.events).toHaveLength(1);
        expect(colleague.events[0].data.message).toEqual({
          ...sent,
          clientMessageId: undefined,
          editableUntil: undefined,
          deliveryStatus: undefined,
          readCount: undefined,
          recipientsCount: undefined,
        });
        expect(colleague.events[0].data.message).not.toHaveProperty("clientMessageId");
        expect(outsider.events).toEqual([]);

        // A repetição com o mesmo id não reenvia o evento.
        await chat.sendMessage(IDS.group, { clientMessageId, body: "Ao vivo" }, ADMIN);
        await flush();
        expect(author.events).toHaveLength(1);

        for (const { socket } of [author, colleague, outsider]) socket.close();
      });
    });
  });
});

describe("SPEC-023 — Solicitações e perfil restrito", () => {
  describe("pela API", () => {
    let calls;

    beforeEach(() => {
      process.env.EXPO_PUBLIC_USE_MOCKS = "false";
      calls = [];
      global.fetch = jest.fn(async (url, init) => {
        calls.push({ url, method: init.method ?? "GET" });
        const body = String(url).includes("/summary")
          ? { success: true, data: { pendingCount: 2 } }
          : { success: true, data: { items: [], nextCursor: null } };

        return { ok: true, status: 200, text: async () => JSON.stringify(body) };
      });
    });

    it("monta rota e método das seis operações novas", async () => {
      await chat.listConversationRequests({
        folder: "archived",
        search: " ana ",
        propertyType: "hotel",
      });
      await chat.getConversationRequestsSummary();
      await chat.acceptConversationRequest("conv 1");
      await chat.archiveConversationRequest("conv-1");
      await chat.deleteConversationRequest("conv-1");
      await chat.authorizeConversationContinuation("conv-1");

      expect(calls).toEqual([
        {
          url: `${API_BASE_URL}/api/v1/chat/conversation-requests?folder=archived&search=ana&propertyType=hotel&limit=30`,
          method: "GET",
        },
        { url: `${API_BASE_URL}/api/v1/chat/conversation-requests/summary`, method: "GET" },
        {
          url: `${API_BASE_URL}/api/v1/chat/conversation-requests/conv%201/accept`,
          method: "POST",
        },
        { url: `${API_BASE_URL}/api/v1/chat/conversation-requests/conv-1/archive`, method: "POST" },
        { url: `${API_BASE_URL}/api/v1/chat/conversation-requests/conv-1`, method: "DELETE" },
        { url: `${API_BASE_URL}/api/v1/chat/conversations/conv-1/continuation`, method: "POST" },
      ]);
    });

    it("só manda excludeRestricted quando verdadeiro", async () => {
      await chat.searchChatDirectory({ search: "ana" });
      await chat.searchChatDirectory({ search: "ana", excludeRestricted: true });

      expect(calls.map((call) => call.url)).toEqual([
        `${API_BASE_URL}/api/v1/chat/directory?search=ana&page=1&pageSize=20`,
        `${API_BASE_URL}/api/v1/chat/directory?search=ana&page=1&pageSize=20&excludeRestricted=true`,
      ]);
    });
  });

  describe("pelo mock", () => {
    const CAMILA_RESTRICTED = "user-11";
    const MARINA = "user-1";
    let uuidSequence = 0;
    const nextClientId = () => {
      uuidSequence += 1;

      return `00000000-0000-4000-8023-${String(uuidSequence).padStart(12, "0")}`;
    };

    beforeEach(() => {
      process.env.EXPO_PUBLIC_USE_MOCKS = "true";
      resetChatMock();
    });

    async function inbox(context, params = {}) {
      return (await chat.listConversationRequests(params, context)).items;
    }

    it("traz as solicitações pendentes, o contador e as arquivadas", async () => {
      const pending = await inbox(ADMIN);

      expect(pending.map((item) => item.conversationId)).toEqual([
        IDS.requestHeadquarters,
        IDS.requestHotel,
        IDS.requestInactive,
      ]);
      expect(pending[2].sender.status).toBe("inactive");
      expect(pending[0].excerpt.length).toBeLessThanOrEqual(120);
      await expect(chat.getConversationRequestsSummary(ADMIN)).resolves.toEqual({
        pendingCount: 3,
      });
      expect(
        (await inbox(ADMIN, { folder: "archived" })).map((item) => item.conversationId),
      ).toEqual([IDS.requestArchived]);

      const listed = (await chat.listConversations({ limit: 100 }, ADMIN)).items.map(
        (item) => item.id,
      );
      expect(listed).not.toContain(IDS.requestHeadquarters);
      expect(listed).not.toContain(IDS.requestArchived);
    });

    it("filtra pelo tipo da propriedade e busca pelo nome sem acento", async () => {
      expect(
        (await inbox(ADMIN, { propertyType: "headquarters" })).map((item) => item.conversationId),
      ).toEqual([IDS.requestHeadquarters]);
      expect(
        (await inbox(ADMIN, { propertyType: "hotel" })).map((item) => item.conversationId),
      ).toEqual([IDS.requestHotel]);
      expect((await inbox(ADMIN, { search: "BEATRIZ" })).map((item) => item.conversationId)).toEqual(
        [IDS.requestHotel],
      );
      await expect(inbox(ADMIN, { search: "ninguém", propertyType: "hotel" })).resolves.toEqual([]);
    });

    it("aceitar leva à lista principal; excluir e arquivar tiram de Solicitações", async () => {
      await chat.acceptConversationRequest(IDS.requestHeadquarters, ADMIN);
      await chat.deleteConversationRequest(IDS.requestHotel, ADMIN);
      await chat.archiveConversationRequest(IDS.requestInactive, ADMIN);

      expect(await inbox(ADMIN)).toEqual([]);
      const summary = (await chat.listConversations({ limit: 100 }, ADMIN)).items.find(
        (item) => item.id === IDS.requestHeadquarters,
      );
      expect(summary.viewer).not.toHaveProperty("requestStatus");
      await expectApiError(chat.archiveConversationRequest(IDS.requestHeadquarters, ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
      });
      await expectApiError(chat.acceptConversationRequest(IDS.group, ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
      });
    });

    it("a mensagem do colega reabre a solicitação excluída", async () => {
      await chat.deleteConversationRequest(IDS.requestHotel, ADMIN);
      simulateIncomingMessage(IDS.requestHotel, "user-7", "Conseguiu ver?");

      const reopened = (await inbox(ADMIN)).find(
        (item) => item.conversationId === IDS.requestHotel,
      );
      expect(reopened.excerpt).toBe("Conseguiu ver?");
    });

    it("sem a permissão, a pessoa restrita aparece no diretório e recusa a conversa nova", async () => {
      const { items } = await chat.searchChatDirectory({ search: "camila" }, CARLOS);

      expect(items).toEqual([
        expect.objectContaining({ id: CAMILA_RESTRICTED, contactRestricted: true }),
      ]);
      await expectApiError(chat.openDirectConversation({ userId: CAMILA_RESTRICTED }, CARLOS), {
        status: 403,
        code: "FORBIDDEN",
      });
      await expect(
        chat.searchChatDirectory({ search: "camila", excludeRestricted: true }, CARLOS),
      ).resolves.toMatchObject({ items: [] });
      await expectApiError(
        chat.createGroup({ name: "Equipe", participantIds: [CAMILA_RESTRICTED] }, CARLOS),
        { status: 403, code: "FORBIDDEN" },
      );
    });

    it("no canal manual, vale a regra do grupo (DEC-121, ADR-064)", async () => {
      const input = { name: "Avisos", participantIds: [CAMILA_RESTRICTED] };
      const contact = { requiredPermission: "chat.restrictedProfiles.contact" };
      const created = await expectApiError(chat.createChannel(input, MANAGER), {
        status: 403,
        code: "FORBIDDEN",
      });
      expect(created.details).toEqual(contact);

      const own = await chat.createChannel({ ...input, participantIds: ["user-2"] }, MANAGER);
      const added = await expectApiError(
        chat.addConversationParticipants(own.id, { userIds: [CAMILA_RESTRICTED] }, MANAGER),
        { status: 403, code: "FORBIDDEN" },
      );
      expect(added.details).toEqual(contact);

      // Com a permissão, entra; e quem já participa não é recusado depois.
      const channel = await chat.createChannel(input, ADMIN);
      const ownerWithoutContact = { roles: MANAGER.roles, userId: ADMIN.userId };
      await expect(
        chat.addConversationParticipants(
          channel.id,
          { userIds: [CAMILA_RESTRICTED, "user-2"] },
          ownerWithoutContact,
        ),
      ).resolves.toBeNull();
    });

    it("com a permissão, a conversa chega em Solicitações da pessoa restrita", async () => {
      const { items } = await chat.searchChatDirectory({ search: "camila" }, ADMIN);
      expect(items[0].contactRestricted).toBe(false);

      const opened = await chat.openDirectConversation({ userId: CAMILA_RESTRICTED }, ADMIN);
      await chat.sendMessage(opened.id, { clientMessageId: nextClientId(), body: "Olá!" }, ADMIN);

      const camila = { roles: [ROLES.EMPLOYEE], userId: CAMILA_RESTRICTED };
      expect((await inbox(camila)).map((item) => item.conversationId)).toEqual([opened.id]);
    });

    it("conversa antiga fica só leitura até a pessoa restrita autorizar", async () => {
      // HR (restrita, sem contato) e Marina (comum): Marina abre antes de a regra valer.
      const opened = await chat.openDirectConversation({ userId: MARINA }, HR);
      const marina = { roles: [ROLES.EMPLOYEE], userId: MARINA };
      const asMarina = await chat.getConversation(opened.id, marina);

      // A pessoa restrita abriu, mas ainda não escreveu: Marina não escreve.
      expect(asMarina.viewer).toMatchObject({
        canPublish: false,
        publishRestriction: "restrictedCounterpart",
      });
      expect((await chat.getConversation(opened.id, HR)).viewer.canAuthorizeContinuation).toBe(
        true,
      );
      await expectApiError(
        chat.sendMessage(opened.id, { clientMessageId: nextClientId(), body: "Oi" }, marina),
        { status: 403, code: "FORBIDDEN" },
      );

      await chat.authorizeConversationContinuation(opened.id, HR);

      expect((await chat.getConversation(opened.id, marina)).viewer).toMatchObject({
        canPublish: true,
      });
      expect((await chat.getConversation(opened.id, HR)).viewer).not.toHaveProperty(
        "canAuthorizeContinuation",
      );
      await expectApiError(chat.authorizeConversationContinuation(opened.id, marina), {
        status: 403,
        code: "FORBIDDEN",
      });
    });
  });
});
