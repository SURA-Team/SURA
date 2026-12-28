// Cliente e mock da edição e da exclusão de mensagens (SPEC-031, T019), pelo
// Contrato OpenAPI de Chat 0.3.0 e pelo Contrato WebSocket do Chat 0.2.0:
// rotas e corpo de `editMessage` e `deleteMessage`; no mock de cliente, o
// prazo por `editableUntil` (DEC-004 q1), a moderação por
// `viewer.canModerateMessages` (DEC-004 q4), o aviso da excluída por lista
// fechada de campos (pesquisa, R1), os códigos do contrato e o evento
// `message.updated`. A mensagem já excluída segue a D-031-1 (Tech Lead,
// 2026-12-14): editar responde 404 `MESSAGE_NOT_FOUND`; excluir de novo, 200.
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
const { MESSAGE_CHANGE_ERROR_CODES } = require("../chat/message-change-types");
const { MockRealtimeSocket } = require("../chat/realtime/realtime-client.mock");
const { ApiRequestError } = require("../http/errors");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("../mocks/fixtures/chat-fixtures");
const { ROLES } = require("../permissions/roles");

const { CHAT_ERROR_CODES } = chat;
const MINUTE = 60 * 1000;

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return { roles: [...account.roles], userId: account.id };
}

const ADMIN = contextOf("admin@sura.test");
const HR = contextOf("rh@sura.test");
const MANAGER = contextOf("gestor@sura.test");
const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const FERNANDA = { roles: [ROLES.EMPLOYEE], userId: "user-3" };
const RAFAEL = "user-6";

async function expectApiError(promise, { status, code }) {
  const error = await promise.catch((caught) => caught);

  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject({ status, code });

  return error;
}

describe("edição e exclusão pela API", () => {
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

  it("editMessage manda PATCH com o texto e devolve o Message", async () => {
    const message = {
      id: "msg 1",
      conversationId: "conv-1",
      seq: 42,
      author: { id: "user-1", name: "Ana Lima", status: "active" },
      kind: "text",
      body: "Texto novo",
      createdAt: "2026-12-04T12:00:00Z",
      editedAt: "2026-12-04T12:03:10Z",
      editableUntil: "2026-12-04T12:15:00Z",
    };
    respond(200, { success: true, data: message });

    await expect(chat.editMessage("conv 1", "msg 1", { body: "Texto novo" })).resolves.toEqual(message);
    expect(calls[0]).toMatchObject({
      url: url("/chat/conversations/conv%201/messages/msg%201"),
      method: "PATCH",
      body: { body: "Texto novo" },
    });
    expect(calls[0].headers.Authorization).toBe("Bearer access-1");
  });

  it("deleteMessage manda DELETE sem corpo e devolve o aviso", async () => {
    const notice = {
      id: "msg-1",
      conversationId: "conv-1",
      seq: 42,
      author: { id: "user-1", name: "Ana Lima", status: "active" },
      kind: "text",
      createdAt: "2026-12-04T12:00:00Z",
      deletion: { by: "author", deletedAt: "2026-12-04T12:05:00Z" },
    };
    respond(200, { success: true, data: notice });

    await expect(chat.deleteMessage("conv-1", "msg-1")).resolves.toEqual(notice);
    expect(calls[0]).toMatchObject({
      url: url("/chat/conversations/conv-1/messages/msg-1"),
      method: "DELETE",
      body: undefined,
    });
  });

  it("transforma o 409 MESSAGE_WINDOW_EXPIRED em ApiRequestError", async () => {
    respond(409, {
      success: false,
      error: { code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED, message: "Recusado." },
    });

    await expectApiError(chat.editMessage("conv-1", "msg-1", { body: "oi" }), {
      status: 409,
      code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED,
    });
  });
});

describe("edição e exclusão pelo mock", () => {
  let uuidSequence = 0;
  const nextClientId = () => {
    uuidSequence += 1;

    return `00000000-0000-4000-9000-${String(uuidSequence).padStart(12, "0")}`;
  };
  const flush = () => new Promise((resolve) => setTimeout(resolve, 0));
  const sockets = [];

  async function openSocket(context) {
    const { url } = await chat.createRealtimeTicket(context);
    const socket = new MockRealtimeSocket(url);
    const events = [];
    socket.onmessage = (event) => events.push(JSON.parse(event.data));
    sockets.push(socket);
    await flush();

    return { socket, events };
  }

  const send = (conversationId, body, context) =>
    chat.sendMessage(conversationId, { clientMessageId: nextClientId(), body }, context);

  /** Faz o relógio do mock andar, para passar do prazo. */
  function advanceClock(ms) {
    const realNow = Date.now.bind(Date);
    jest.spyOn(Date, "now").mockImplementation(() => realNow() + ms);
  }

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    resetChatMock();
  });

  afterEach(() => {
    jest.restoreAllMocks();
    for (const socket of sockets.splice(0)) socket.close();
  });

  describe("viewer.canModerateMessages", () => {
    it.each([
      ["o dono do grupo", IDS.group, ADMIN, true],
      ["um participante comum do grupo", IDS.group, CARLOS, false],
      ["o dono de outro grupo, sem a permissão", IDS.otherOwnerGroup, MANAGER, true],
      ["quem tem chat.messages.moderate no grupo de outro dono", IDS.otherOwnerGroup, ADMIN, true],
      ["quem não é dono nem tem a permissão", IDS.group, MANAGER, false],
      ["a conversa 1 pra 1, mesmo com a permissão", IDS.direct, ADMIN, false],
      ["o canal manual, sem ser dono e sem a permissão", IDS.manualChannel, HR, false],
    ])("%s", async (_label, conversationId, context, expected) => {
      const conversation = await chat.getConversation(conversationId, context);

      expect(conversation.viewer.canModerateMessages).toBe(expected);
    });
  });

  describe("editMessage", () => {
    it("(cenário 1.1) o autor edita no prazo: texto novo, editedAt e editableUntil", async () => {
      const sent = await send(IDS.group, "Quarto 206 liberado", ADMIN);
      expect(Date.parse(sent.editableUntil) - Date.parse(sent.createdAt)).toBe(15 * MINUTE);

      const edited = await chat.editMessage(IDS.group, sent.id, { body: "Quarto 208 liberado" }, ADMIN);

      expect(edited).toMatchObject({
        id: sent.id,
        kind: "text",
        body: "Quarto 208 liberado",
        editedAt: expect.any(String),
        editableUntil: sent.editableUntil,
        clientMessageId: sent.clientMessageId,
      });
      const { items } = await chat.listConversationMessages(IDS.group, {}, CARLOS);
      const seen = items.find((item) => item.id === sent.id);
      // (cenário 1.2) o participante vê só o texto novo, sem a versão anterior nem o prazo.
      expect(seen).toMatchObject({ body: "Quarto 208 liberado", editedAt: edited.editedAt });
      expect(seen).not.toHaveProperty("editableUntil");
      expect(JSON.stringify(items)).not.toContain("Quarto 206");
    });

    it("o mesmo texto devolve a mensagem como está, sem evento (N8)", async () => {
      const sent = await send(IDS.group, "Sem mudança", ADMIN);
      const colleague = await openSocket(CARLOS);

      const same = await chat.editMessage(IDS.group, sent.id, { body: "Sem mudança" }, ADMIN);
      await flush();

      expect(same).not.toHaveProperty("editedAt");
      expect(colleague.events).toEqual([]);
    });

    it("(cenário 1.3) depois de editableUntil, 409 MESSAGE_WINDOW_EXPIRED, sem gravar", async () => {
      const sent = await send(IDS.group, "Antes do prazo", ADMIN);
      advanceClock(15 * MINUTE + 1000);

      await expectApiError(chat.editMessage(IDS.group, sent.id, { body: "Tarde" }, ADMIN), {
        status: 409,
        code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED,
      });
      const { items } = await chat.listConversationMessages(IDS.group, {}, ADMIN);
      expect(items.find((item) => item.id === sent.id).body).toBe("Antes do prazo");
    });

    it("(cenário 1.4) a mensagem de outra pessoa: 409 CONVERSATION_ACTION_NOT_ALLOWED", async () => {
      await expectApiError(chat.editMessage(IDS.group, "msg-group-1", { body: "Outro" }, ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
      });
    });

    it("(cenário 1.6) texto vazio ou só com espaços: 400 no campo body", async () => {
      const sent = await send(IDS.group, "Com texto", ADMIN);

      for (const body of ["", "   \n "]) {
        const error = await expectApiError(chat.editMessage(IDS.group, sent.id, { body }, ADMIN), {
          status: 400,
          code: "VALIDATION_ERROR",
        });
        expect(error.details).toEqual({ field: "body" });
      }
    });

    it("mensagem ou conversa que não existe: 404 com o código de cada uma", async () => {
      await expectApiError(chat.editMessage(IDS.group, "msg-nenhuma", { body: "oi" }, ADMIN), {
        status: 404,
        code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND,
      });
      // De outra conversa.
      await expectApiError(chat.editMessage(IDS.group, "msg-direct-1", { body: "oi" }, ADMIN), {
        status: 404,
        code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND,
      });
      await expectApiError(chat.editMessage("conv-nenhuma", "msg-group-1", { body: "oi" }, ADMIN), {
        status: 404,
        code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND,
      });
    });

    it("a mensagem já excluída: 404 MESSAGE_NOT_FOUND (D-031-1)", async () => {
      const sent = await send(IDS.group, "Vai sumir", ADMIN);
      await chat.deleteMessage(IDS.group, sent.id, ADMIN);

      await expectApiError(chat.editMessage(IDS.group, sent.id, { body: "Volta" }, ADMIN), {
        status: 404,
        code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND,
      });
    });
  });

  describe("deleteMessage", () => {
    it("(cenário 2.1) o autor exclui no prazo: fica só o aviso, com autor e hora", async () => {
      const sent = await send(IDS.group, "Mandei na conversa errada", ADMIN);

      const notice = await chat.deleteMessage(IDS.group, sent.id, ADMIN);

      expect(notice).toEqual({
        id: sent.id,
        conversationId: IDS.group,
        seq: sent.seq,
        author: sent.author,
        kind: "text",
        createdAt: sent.createdAt,
        clientMessageId: sent.clientMessageId,
        deletion: { by: "author", deletedAt: expect.any(String) },
      });
      const { items } = await chat.listConversationMessages(IDS.group, {}, CARLOS);
      const seen = items.find((item) => item.id === sent.id);
      expect(Object.keys(seen).sort()).toEqual(
        ["author", "conversationId", "createdAt", "deletion", "id", "kind", "seq"].sort(),
      );
      // A prévia da lista também não leva o texto.
      const summary = await chat.getConversation(IDS.group, CARLOS);
      expect(summary.lastMessage).toMatchObject({ id: sent.id, deletion: notice.deletion });
      expect(summary.lastMessage).not.toHaveProperty("body");
    });

    it("a repetição devolve o aviso como está, sem novo evento", async () => {
      const sent = await send(IDS.group, "Duas vezes", ADMIN);
      const first = await chat.deleteMessage(IDS.group, sent.id, ADMIN);
      const colleague = await openSocket(CARLOS);

      await expect(chat.deleteMessage(IDS.group, sent.id, ADMIN)).resolves.toEqual(first);
      await flush();
      expect(colleague.events).toEqual([]);
    });

    it("(cenário 2.2) depois do prazo, 409 MESSAGE_WINDOW_EXPIRED, também para o dono (N4)", async () => {
      const sent = await send(IDS.group, "Antiga", ADMIN);
      advanceClock(16 * MINUTE);

      await expectApiError(chat.deleteMessage(IDS.group, sent.id, ADMIN), {
        status: 409,
        code: MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED,
      });
    });

    it("(cenários 3.1 e 3.6) o dono do grupo remove a mensagem de outro, a qualquer tempo", async () => {
      const fromRafael = simulateIncomingMessage(IDS.otherOwnerGroup, RAFAEL, "Conteúdo indevido");
      advanceClock(60 * MINUTE);

      const notice = await chat.deleteMessage(IDS.otherOwnerGroup, fromRafael.id, MANAGER);

      expect(notice.deletion).toEqual({ by: "moderation", deletedAt: expect.any(String) });
      expect(notice).not.toHaveProperty("body");
    });

    it("(cenário 3.2) quem tem chat.messages.moderate remove sem ser dono", async () => {
      const notice = await chat.deleteMessage(IDS.otherOwnerGroup, "msg-manaus-1", ADMIN);

      expect(notice.deletion.by).toBe("moderation");
    });

    it("(cenário 3.3) o participante comum recebe 403 com a permissão que faltou", async () => {
      const error = await expectApiError(chat.deleteMessage(IDS.group, "msg-group-3", CARLOS), {
        status: 403,
        code: "FORBIDDEN",
      });
      expect(error.details).toEqual({ requiredPermission: "chat.messages.moderate" });
    });

    it("(cenário 3.4) na conversa 1 pra 1, ninguém exclui a mensagem do outro", async () => {
      await expectApiError(chat.deleteMessage(IDS.direct, "msg-direct-3", ADMIN), {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
      });
    });
  });

  describe("message.updated", () => {
    it("chega aos participantes, com editableUntil só ao autor e sem quem entrou depois (N10)", async () => {
      const sent = await send(IDS.otherOwnerGroup, "Reunião às 10h", MANAGER);
      // Entra depois do envio, não no mesmo milissegundo.
      await new Promise((resolve) => setTimeout(resolve, 5));
      await chat.addConversationParticipants(
        IDS.otherOwnerGroup,
        { userIds: [FERNANDA.userId] },
        MANAGER,
      );
      const author = await openSocket(MANAGER);
      const colleague = await openSocket(ADMIN);
      const latecomer = await openSocket(FERNANDA);

      const edited = await chat.editMessage(
        IDS.otherOwnerGroup,
        sent.id,
        { body: "Reunião às 11h" },
        MANAGER,
      );
      await flush();

      expect(author.events).toEqual([
        {
          type: "message.updated",
          eventId: expect.any(String),
          occurredAt: expect.any(String),
          // SPEC-025: o evento não traz o status nem as contagens, nem ao autor.
          data: { message: { ...edited, deliveryStatus: undefined, readCount: undefined, recipientsCount: undefined } },
        },
      ]);
      expect(colleague.events).toHaveLength(1);
      expect(colleague.events[0].data.message).toEqual({
        ...edited,
        clientMessageId: undefined,
        editableUntil: undefined,
        deliveryStatus: undefined,
        readCount: undefined,
        recipientsCount: undefined,
      });
      expect(colleague.events[0].data.message).not.toHaveProperty("editableUntil");
      expect(latecomer.events).toEqual([]);

      await chat.deleteMessage(IDS.otherOwnerGroup, sent.id, MANAGER);
      await flush();
      expect(colleague.events[1].data.message).toMatchObject({
        id: sent.id,
        deletion: { by: "author" },
      });
      expect(colleague.events[1].data.message).not.toHaveProperty("body");
    });
  });
});
