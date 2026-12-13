// Cliente e mock do Serviço de Chat (SPEC-022, T030 e T031), pelo contrato
// `chat.openapi.yaml`: rotas, query e corpo das 12 operações públicas; envelope
// `{ success, data }` e `{ success: false, error }`; paginação por cursor; e os
// erros `CONVERSATION_*` do mock de cliente.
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

      expect(adminItems.find((item) => item.id === IDS.otherOwnerGroup).viewer).toEqual({
        role: "member",
        canPublish: true,
        canManageParticipants: false,
        canLeave: true,
      });
      expect(sectorItems.find((item) => item.id === IDS.manualChannel).viewer).toEqual({
        role: "member",
        canPublish: false,
        canManageParticipants: false,
        canLeave: true,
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
      await expectApiError(chat.getConversation(IDS.group, { userId: PATRICIA }), {
        status: 404,
        code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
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
      expect((await allConversations(ADMIN)).map((item) => item.id)).not.toContain(IDS.group);

      const { items } = await chat.listConversationHistory(IDS.group, {}, CARLOS);
      expect(items.slice(0, 2).map((item) => item.action).sort()).toEqual(
        [HISTORY_ACTION.OWNER_CHANGED, HISTORY_ACTION.PARTICIPANT_LEFT].sort(),
      );
    });

    it("quem não é dono sai sem indicar ninguém", async () => {
      await expect(chat.leaveConversation(IDS.otherOwnerGroup, {}, ADMIN)).resolves.toBeNull();
      await expectApiError(chat.getConversation(IDS.otherOwnerGroup, ADMIN), {
        status: 404,
        code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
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
});
