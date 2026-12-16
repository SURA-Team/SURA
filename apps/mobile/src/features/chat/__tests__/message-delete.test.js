// Exclusão da própria mensagem no aplicativo (SPEC-031, T059, T060 e T061), só a
// lógica: "Excluir" antes de `editableUntil` e não depois (CHAT 31.01 e 31.02,
// cenário 2.2); a confirmação antes de `deleteMessage` (CHAT 31.08, cenário
// 2.1); o aviso no lugar da mensagem, com autor e hora e sem o texto (CHAT
// 31.10, cenário 2.1); uma mensagem por vez, sem exclusão em massa (cenário
// 2.5); as recusas, o segundo toque com a chamada em curso e o estado sem
// conexão (CHAT 31.11). A remoção pela moderação (CHAT 31.09, história 3) usa o
// mesmo estado. As telas esperam o Figma (T022 e T062).
jest.mock("../../../services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../../../services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "00000000-0000-4000-8000-000000000999") }));

process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const chat = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { MESSAGE_CHANGE_ERROR_CODES } = require("@/services/chat/message-change-types");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { ROLES } = require("@/services/permissions/roles");
const {
  MESSAGE_NOTICE,
  messageChangeActionsOf,
  messageNoticeOf,
  removeMessageById,
} = require("../message-change-model");
const { SEND_REFUSAL } = require("../message-model");
const { createConversationMessagesStore, LOAD_STATUS } = require("../useConversationMessages");
const useMessageDeletion = require("../useMessageDeletion").default;
const {
  canConfirmDeletion,
  createMessageDeletionStore,
  DELETION_ERROR,
  DELETION_KIND,
  DELETION_STATUS,
  deletionFailureOf,
} = require("../useMessageDeletion");

const MINUTE = 60 * 1000;
const START = Date.parse("2026-12-04T12:00:00Z");
const ANA = { id: "user-1", name: "Ana Lima", status: "active" };
const BRUNO = { id: "user-2", name: "Bruno Costa", status: "active" };
const VIEWER = Object.freeze({ canPublish: true, canModerateMessages: false });
const CONTEXT = Object.freeze({ roles: [ROLES.EMPLOYEE], userId: ANA.id });

const message = (changes = {}) => ({
  id: "msg-1",
  conversationId: "conv-1",
  seq: 7,
  author: ANA,
  kind: "text",
  body: "Mandei na conversa errada",
  createdAt: new Date(START).toISOString(),
  editableUntil: new Date(START + 15 * MINUTE).toISOString(),
  ...changes,
});

const notice = (by = "author") => {
  const { body: _body, editableUntil: _until, ...rest } = message();
  return { ...rest, deletion: { by, deletedAt: new Date(START + MINUTE).toISOString() } };
};

const apiError = (status, code) => new ApiRequestError("recusa", { status, code });

const flush = () => new Promise((resolve) => setImmediate(resolve));

function createStore({ offline = false, now = START + MINUTE, deleteMessage, ...options } = {}) {
  const realtime = { isOffline: offline, listeners: new Set() };
  const store = createMessageDeletionStore("conv-1", CONTEXT, {
    deps: {
      now: () => now,
      deleteMessage: deleteMessage ?? jest.fn(async () => notice()),
      getRealtimeSnapshot: () => ({ isOffline: realtime.isOffline }),
      subscribeRealtimeStatus: (listener) => {
        realtime.listeners.add(listener);
        return () => realtime.listeners.delete(listener);
      },
    },
    ...options,
  });
  store.mount();
  realtime.setOffline = (value) => {
    realtime.isOffline = value;
    for (const listener of [...realtime.listeners]) listener();
  };

  return { store, realtime };
}

describe("'Excluir' nas ações da própria mensagem (CHAT 31.01 e 31.02, cenário 2.2)", () => {
  it("aparece antes de editableUntil, mesmo sem poder escrever (N3), e some depois", () => {
    const actionsAt = (now, viewer = VIEWER) =>
      messageChangeActionsOf(message(), { viewerId: ANA.id, viewer, now });

    expect(actionsAt(START + 14 * MINUTE).delete).toBe(true);
    expect(actionsAt(START + 14 * MINUTE, { ...VIEWER, canPublish: false }).delete).toBe(true);
    expect(actionsAt(START + 15 * MINUTE).delete).toBe(false);
    expect(actionsAt(START + 16 * MINUTE).delete).toBe(false);
  });

  it("depois do prazo, não há confirmação para pedir", () => {
    const { store } = createStore({ now: START + 16 * MINUTE });

    expect(store.request(message(), VIEWER)).toBe(false);
    expect(store.getSnapshot().status).toBe(DELETION_STATUS.IDLE);
  });

  it("não pede na mensagem de outra pessoa sem moderação, na já excluída nem em outra conversa", () => {
    const { store } = createStore();

    expect(store.request(message({ author: BRUNO, editableUntil: undefined }), VIEWER)).toBe(false);
    expect(store.request(notice(), VIEWER)).toBe(false);
    expect(store.request(message({ conversationId: "conv-2" }), VIEWER)).toBe(false);
  });
});

describe("confirmação antes de deleteMessage (CHAT 31.08, cenário 2.1)", () => {
  it("pedir abre a confirmação sem chamar deleteMessage; confirmar chama uma vez", async () => {
    const onDeleted = jest.fn();
    const deleteMessage = jest.fn(async () => notice());
    const { store } = createStore({ deleteMessage, onDeleted });

    expect(store.request(message(), VIEWER)).toBe(true);
    expect(store.getSnapshot()).toMatchObject({
      status: DELETION_STATUS.CONFIRMING,
      messageId: "msg-1",
      kind: DELETION_KIND.DELETE,
      error: null,
    });
    expect(canConfirmDeletion(store.getSnapshot())).toBe(true);
    expect(deleteMessage).not.toHaveBeenCalled();

    expect(store.confirm()).toBe(true);
    expect(store.getSnapshot().status).toBe(DELETION_STATUS.DELETING);
    await flush();

    expect(deleteMessage).toHaveBeenCalledTimes(1);
    expect(deleteMessage).toHaveBeenCalledWith("conv-1", "msg-1", CONTEXT);
    expect(onDeleted).toHaveBeenCalledWith(notice());
    expect(store.getSnapshot()).toMatchObject({ status: DELETION_STATUS.IDLE, messageId: null, error: null });
  });

  it("cancelar fecha sem chamar deleteMessage", () => {
    const deleteMessage = jest.fn();
    const { store } = createStore({ deleteMessage });
    store.request(message(), VIEWER);

    expect(store.cancel()).toBe(true);
    expect(store.getSnapshot().status).toBe(DELETION_STATUS.IDLE);
    expect(store.confirm()).toBe(false);
    expect(deleteMessage).not.toHaveBeenCalled();
  });

  it("com a chamada em curso, o segundo toque é ignorado", async () => {
    let resolve;
    const deleteMessage = jest.fn(
      () =>
        new Promise((resolveWith) => {
          resolve = resolveWith;
        }),
    );
    const onDeleted = jest.fn();
    const { store } = createStore({ deleteMessage, onDeleted });
    store.request(message(), VIEWER);
    store.confirm();

    expect(store.confirm()).toBe(false);
    expect(store.request(message({ id: "msg-2", seq: 8 }), VIEWER)).toBe(false);
    expect(store.cancel()).toBe(false);
    expect(store.getSnapshot()).toMatchObject({ status: DELETION_STATUS.DELETING, messageId: "msg-1" });

    resolve(notice());
    await flush();
    expect(deleteMessage).toHaveBeenCalledTimes(1);
    expect(onDeleted).toHaveBeenCalledTimes(1);
  });

  it("a resposta depois de fechar a tela não chama ninguém", async () => {
    let resolve;
    const onDeleted = jest.fn();
    const { store } = createStore({
      deleteMessage: () =>
        new Promise((resolveWith) => {
          resolve = resolveWith;
        }),
      onDeleted,
    });
    store.request(message(), VIEWER);
    store.confirm();
    store.dispose();
    resolve(notice());
    await flush();

    expect(onDeleted).not.toHaveBeenCalled();
  });
});

describe("sem exclusão em massa (cenário 2.5, FR-006)", () => {
  it("uma mensagem por vez: pedir outra troca a confirmação, e só ela é excluída", async () => {
    const deleteMessage = jest.fn(async () => notice());
    const { store } = createStore({ deleteMessage });
    store.request(message(), VIEWER);
    store.request(message({ id: "msg-2", seq: 8 }), VIEWER);
    store.confirm();
    await flush();

    expect(deleteMessage).toHaveBeenCalledTimes(1);
    expect(deleteMessage).toHaveBeenCalledWith("conv-1", "msg-2", CONTEXT);
  });

  it("o cliente do Chat não tem operação para apagar várias mensagens", () => {
    const deletions = Object.keys(chat).filter((name) => /delete|remove|clear|purge/i.test(name));

    expect(deletions.filter((name) => /message/i.test(name))).toEqual(["deleteMessage"]);
    expect(chat.deleteMessage.length).toBeLessThanOrEqual(3);
  });
});

describe("recusas da exclusão", () => {
  it("prazo vencido (409 MESSAGE_WINDOW_EXPIRED, cenário 2.2): fecha com o erro de prazo", async () => {
    const onDeleted = jest.fn();
    const { store } = createStore({
      deleteMessage: jest.fn(async () => {
        throw apiError(409, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED);
      }),
      onDeleted,
    });
    store.request(message(), VIEWER);
    store.confirm();
    await flush();

    expect(store.getSnapshot()).toMatchObject({
      status: DELETION_STATUS.IDLE,
      messageId: "msg-1",
      error: DELETION_ERROR.WINDOW_EXPIRED,
    });
    expect(onDeleted).not.toHaveBeenCalled();

    // Fechar o erro volta ao estado inicial.
    store.cancel();
    expect(store.getSnapshot()).toMatchObject({ status: DELETION_STATUS.IDLE, messageId: null, error: null });
  });

  it("confirmar não é bloqueado pelo relógio do aparelho: quem recusa o prazo é o servidor", async () => {
    let now = START + 14 * MINUTE;
    const deleteMessage = jest.fn(async () => notice());
    const late =createMessageDeletionStore("conv-1", CONTEXT, {
      deps: {
        now: () => now,
        deleteMessage,
        getRealtimeSnapshot: () => ({ isOffline: false }),
        subscribeRealtimeStatus: () => () => {},
      },
    });
    late.mount();
    late.request(message(), VIEWER);
    now = START + 16 * MINUTE;

    expect(late.confirm()).toBe(true);
    await flush();
    expect(deleteMessage).toHaveBeenCalledTimes(1);
  });

  it("mensagem que não existe mais (404 MESSAGE_NOT_FOUND): fecha e pede para tirá-la (R10)", async () => {
    const onMessageGone = jest.fn();
    const { store } = createStore({
      deleteMessage: jest.fn(async () => {
        throw apiError(404, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND);
      }),
      onMessageGone,
    });
    store.request(message(), VIEWER);
    store.confirm();
    await flush();

    expect(onMessageGone).toHaveBeenCalledWith("msg-1");
    expect(store.getSnapshot()).toMatchObject({ status: DELETION_STATUS.IDLE, error: null });
  });

  it("não participa mais (404 da conversa): fecha com a recusa do envio", async () => {
    const onRefusal = jest.fn();
    const { store } = createStore({
      deleteMessage: jest.fn(async () => {
        throw apiError(404, "CONVERSATION_NOT_FOUND");
      }),
      onRefusal,
    });
    store.request(message(), VIEWER);
    store.confirm();
    await flush();

    expect(onRefusal).toHaveBeenCalledWith(SEND_REFUSAL.REMOVED);
    expect(store.getSnapshot().status).toBe(DELETION_STATUS.IDLE);
  });

  it("moderação recusada (403 ou 409 CONVERSATION_ACTION_NOT_ALLOWED): fecha e pede a conversa de novo", async () => {
    for (const error of [apiError(403, "FORBIDDEN"), apiError(409, "CONVERSATION_ACTION_NOT_ALLOWED")]) {
      const onNotAllowed = jest.fn();
      const onRefusal = jest.fn();
      const { store } = createStore({
        deleteMessage: jest.fn(async () => Promise.reject(error)),
        onNotAllowed,
        onRefusal,
      });
      const other = message({ author: BRUNO, editableUntil: undefined });
      expect(store.request(other, { ...VIEWER, canModerateMessages: true })).toBe(true);
      expect(store.getSnapshot().kind).toBe(DELETION_KIND.REMOVE);
      store.confirm();
      await flush();

      expect(store.getSnapshot()).toMatchObject({
        status: DELETION_STATUS.IDLE,
        error: DELETION_ERROR.NOT_ALLOWED,
      });
      expect(onNotAllowed).toHaveBeenCalledWith("msg-1");
      // Não troca o campo de escrever: excluir não é escrever.
      expect(onRefusal).not.toHaveBeenCalled();
    }
  });

  it("falha de rede ou do servidor: a confirmação fica aberta para tentar de novo", async () => {
    const deleteMessage = jest
      .fn()
      .mockRejectedValueOnce(new ApiRequestError("sem rede", { status: 0 }))
      .mockResolvedValueOnce(notice());
    const onDeleted = jest.fn();
    const { store } = createStore({ deleteMessage, onDeleted });
    store.request(message(), VIEWER);
    store.confirm();
    await flush();

    expect(store.getSnapshot()).toMatchObject({
      status: DELETION_STATUS.CONFIRMING,
      error: DELETION_ERROR.CONNECTION,
    });
    expect(store.confirm()).toBe(true);
    await flush();
    expect(onDeleted).toHaveBeenCalledTimes(1);
  });

  it("classifica as respostas de deleteMessage", () => {
    expect(deletionFailureOf(apiError(500, "INTERNAL_ERROR"))).toMatchObject({
      keepOpen: true,
      error: DELETION_ERROR.CONNECTION,
    });
    expect(deletionFailureOf(apiError(401, "UNAUTHORIZED")).error).toBe(DELETION_ERROR.CONNECTION);
    expect(deletionFailureOf(apiError(400, "VALIDATION_ERROR"))).toEqual({ error: DELETION_ERROR.NOT_ALLOWED });
  });
});

describe("sem conexão (CHAT 31.11)", () => {
  it("não pede a confirmação sem conexão", () => {
    const { store } = createStore({ offline: true });

    expect(store.request(message(), VIEWER)).toBe(false);
    expect(store.getSnapshot()).toMatchObject({ status: DELETION_STATUS.IDLE, isOffline: true });
  });

  it("a conexão cai com a confirmação aberta: confirmar não faz nada até voltar", async () => {
    const deleteMessage = jest.fn(async () => notice());
    const { store, realtime } = createStore({ deleteMessage });
    store.request(message(), VIEWER);

    realtime.setOffline(true);
    expect(canConfirmDeletion(store.getSnapshot())).toBe(false);
    expect(store.confirm()).toBe(false);
    expect(deleteMessage).not.toHaveBeenCalled();
    expect(store.getSnapshot().status).toBe(DELETION_STATUS.CONFIRMING);

    realtime.setOffline(false);
    expect(store.confirm()).toBe(true);
    await flush();
    expect(deleteMessage).toHaveBeenCalledTimes(1);
  });
});

describe("sobre o mock de cliente do Chat", () => {
  function contextOf(email) {
    const account = MOCK_ACCOUNTS.find((item) => item.email === email);
    return { roles: [...account.roles], userId: account.id };
  }

  const ADMIN = contextOf("admin@sura.test");
  const MANAGER = contextOf("gestor@sura.test");
  const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
  const RAFAEL = "user-6";

  beforeEach(() => {
    resetChatMock();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  function realStore(conversationId, context, options) {
    const store = createMessageDeletionStore(conversationId, context, {
      deps: {
        getRealtimeSnapshot: () => ({ isOffline: false }),
        subscribeRealtimeStatus: () => () => {},
      },
      ...options,
    });
    store.mount();
    return store;
  }

  /** A conversa aberta, com `applyUpdated` e `removeMessage`, sobre o mock. */
  async function openConversation(conversationId, context) {
    const store = createConversationMessagesStore(conversationId, context, {
      deps: {
        markRead: jest.fn(async () => ({})),
        hasRecentInteraction: () => false,
        markInteraction: () => {},
        subscribeInteraction: () => () => {},
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
        subscribeMessageUpdated: () => () => {},
      },
    });
    store.start();
    for (let i = 0; i < 5 && store.getSnapshot().status !== LOAD_STATUS.READY; i += 1) await flush();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.READY);

    return store;
  }

  it("(cenário 2.1) o autor confirma: a mensagem vira 'mensagem apagada', com autor e hora, sem o texto", async () => {
    const sent = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000201", body: "Mandei na conversa errada" },
      ADMIN,
    );
    const conversation = await openConversation(IDS.group, ADMIN);
    const viewer = (await chat.getConversation(IDS.group, ADMIN)).viewer;
    const store = realStore(IDS.group, ADMIN, { onDeleted: conversation.applyUpdated });

    expect(store.request(sent, viewer)).toBe(true);
    expect(store.getSnapshot().kind).toBe(DELETION_KIND.DELETE);
    store.confirm();
    await flush();
    await flush();

    const shown = conversation.getSnapshot().messages.find((item) => item.id === sent.id);
    expect(shown).toMatchObject({
      author: sent.author,
      createdAt: sent.createdAt,
      deletion: { by: "author" },
    });
    expect(shown).not.toHaveProperty("body");
    expect(messageNoticeOf(shown)).toBe(MESSAGE_NOTICE.DELETED_BY_AUTHOR);
    // O aviso não tem ações (CHAT 31.10).
    expect(messageChangeActionsOf(shown, { viewerId: ADMIN.userId, viewer })).toMatchObject({
      edit: false,
      delete: false,
      remove: false,
    });
    // Os outros participantes também veem o aviso.
    const { items } = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    expect(messageNoticeOf(items.find((item) => item.id === sent.id))).toBe(MESSAGE_NOTICE.DELETED_BY_AUTHOR);
    conversation.dispose();
    store.dispose();
  });

  it("(cenário 2.2) a confirmação aberta até depois do prazo: o servidor recusa com o erro de prazo", async () => {
    const sent = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000202", body: "Antiga" },
      ADMIN,
    );
    const viewer = (await chat.getConversation(IDS.group, ADMIN)).viewer;
    const onDeleted = jest.fn();
    const store = realStore(IDS.group, ADMIN, { onDeleted });
    expect(store.request(sent, viewer)).toBe(true);

    const later = Date.parse(sent.editableUntil) + MINUTE;
    jest.spyOn(Date, "now").mockReturnValue(later);
    store.confirm();
    await flush();
    await flush();

    expect(store.getSnapshot().error).toBe(DELETION_ERROR.WINDOW_EXPIRED);
    expect(onDeleted).not.toHaveBeenCalled();
    store.dispose();
  });

  it("já excluída em outro aparelho: confirmar de novo devolve o aviso (D-031-1)", async () => {
    const sent = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000203", body: "Duas vezes" },
      ADMIN,
    );
    const viewer = (await chat.getConversation(IDS.group, ADMIN)).viewer;
    const onDeleted = jest.fn();
    const store = realStore(IDS.group, ADMIN, { onDeleted });
    store.request(sent, viewer);
    await chat.deleteMessage(IDS.group, sent.id, ADMIN);

    store.confirm();
    await flush();
    await flush();

    expect(onDeleted).toHaveBeenCalledTimes(1);
    expect(onDeleted.mock.calls[0][0].deletion.by).toBe("author");
    expect(store.getSnapshot().error).toBeNull();
    store.dispose();
  });

  it("a moderação remove a de outra pessoa com a confirmação de remover (história 3)", async () => {
    const fromRafael = simulateIncomingMessage(IDS.otherOwnerGroup, RAFAEL, "Conteúdo indevido");
    const viewer = (await chat.getConversation(IDS.otherOwnerGroup, MANAGER)).viewer;
    const onDeleted = jest.fn();
    const store = realStore(IDS.otherOwnerGroup, MANAGER, { onDeleted });

    expect(store.request(fromRafael, viewer)).toBe(true);
    expect(store.getSnapshot().kind).toBe(DELETION_KIND.REMOVE);
    store.confirm();
    await flush();
    await flush();

    expect(messageNoticeOf(onDeleted.mock.calls[0][0])).toBe(MESSAGE_NOTICE.REMOVED_BY_MODERATION);
    store.dispose();
  });

  it("o participante comum não pede; com o viewer desatualizado, o 403 vira 'sem permissão'", async () => {
    const { items } = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    const fromOther = items.find((item) => item.id === "msg-group-3");
    const viewer = (await chat.getConversation(IDS.group, CARLOS)).viewer;
    const onNotAllowed = jest.fn();
    const store = realStore(IDS.group, CARLOS, { onNotAllowed });

    expect(store.request(fromOther, viewer)).toBe(false);

    expect(store.request(fromOther, { ...viewer, canModerateMessages: true })).toBe(true);
    store.confirm();
    await flush();
    await flush();
    expect(store.getSnapshot().error).toBe(DELETION_ERROR.NOT_ALLOWED);
    expect(onNotAllowed).toHaveBeenCalledWith("msg-group-3");
    store.dispose();
  });

  it("removeMessage tira a mensagem da conversa aberta (404 MESSAGE_NOT_FOUND)", async () => {
    const conversation = await openConversation(IDS.group, ADMIN);
    const before = conversation.getSnapshot().messages;
    const target = before[before.length - 1];

    conversation.removeMessage(target.id);
    expect(conversation.getSnapshot().messages.map((item) => item.id)).not.toContain(target.id);
    expect(conversation.getSnapshot().messages).toHaveLength(before.length - 1);

    const same = conversation.getSnapshot().messages;
    conversation.removeMessage("nao-existe");
    expect(conversation.getSnapshot().messages).toBe(same);
    expect(removeMessageById(same, "nao-existe")).toBe(same);
    conversation.dispose();
  });
});

describe("hook useMessageDeletion", () => {
  it("expõe a confirmação e chama a função mais recente da tela", async () => {
    const deleteMessage = jest.spyOn(chat, "deleteMessage").mockResolvedValue(notice());
    let deletion;
    const first = jest.fn();
    const second = jest.fn();
    function Probe({ onDeleted }) {
      deletion = useMessageDeletion("conv-1", CONTEXT, { onDeleted });
      return null;
    }
    let renderer;
    await act(async () => {
      renderer = create(React.createElement(Probe, { onDeleted: first }));
    });
    expect(deletion).toMatchObject({ isConfirming: false, isDeleting: false, canConfirm: false });

    jest.spyOn(Date, "now").mockReturnValue(START + MINUTE);
    act(() => {
      deletion.request(message(), VIEWER);
    });
    expect(deletion).toMatchObject({ isConfirming: true, canConfirm: true, kind: DELETION_KIND.DELETE });

    await act(async () => {
      renderer.update(React.createElement(Probe, { onDeleted: second }));
    });
    await act(async () => {
      deletion.confirm();
      await flush();
    });

    expect(deleteMessage).toHaveBeenCalledWith("conv-1", "msg-1", CONTEXT);
    expect(first).not.toHaveBeenCalled();
    expect(second).toHaveBeenCalledWith(notice());
    expect(deletion.isConfirming).toBe(false);

    act(() => renderer.unmount());
    jest.restoreAllMocks();
  });
});
