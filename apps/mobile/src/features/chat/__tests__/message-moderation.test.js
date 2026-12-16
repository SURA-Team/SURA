// Moderação no aplicativo (SPEC-031, T070), só a lógica: "Remover" aparece na
// mensagem de outra pessoa com `viewer.canModerateMessages` (CHAT 31.03,
// cenários 3.1 e 3.2), não aparece sem ela (CHAT 31.04, cenário 3.3) nem na
// conversa 1 pra 1 (cenário 3.4); a confirmação do CHAT 31.09 vem antes de
// `deleteMessage`; a mensagem volta com `deletion.by: moderation`, o estado do
// aviso "removida pela moderação" (CHAT 31.10), a qualquer tempo (cenário
// 3.6). Quem modera é decidido no servidor (ADR-063, item 7): aqui, pelo mock
// do cliente do Chat. Os textos e a tela esperam o Figma (T071 a T073).
jest.mock("../../../services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../../../services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "00000000-0000-4000-8000-000000000998") }));

process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const chat = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { MESSAGE_DELETION_BY } = require("@/services/chat/message-change-types");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { ROLES } = require("@/services/permissions/roles");
const { MESSAGE_NOTICE, messageChangeActionsOf, messageNoticeOf } = require("../message-change-model");
const {
  createMessageDeletionStore,
  DELETION_ERROR,
  DELETION_KIND,
  DELETION_STATUS,
} = require("../useMessageDeletion");

const flush = () => new Promise((resolve) => setImmediate(resolve));

function contextOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);
  return { roles: [...account.roles], userId: account.id };
}

// Admin: tem `chat.messages.moderate`; dono do grupo "Turno da noite" e do
// canal manual, participante comum do grupo de Manaus.
const ADMIN = contextOf("admin@sura.test");
// Gestor: dono do grupo de Manaus, sem a permissão.
const MANAGER = contextOf("gestor@sura.test");
// Carlos: participante comum, sem a permissão.
const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
const RAFAEL = "user-6";

async function viewerOf(conversationId, context) {
  return (await chat.getConversation(conversationId, context)).viewer;
}

function deletionStore(conversationId, context, options = {}) {
  const deleteMessage = jest.fn((...args) => chat.deleteMessage(...args));
  const store = createMessageDeletionStore(conversationId, context, {
    deps: {
      deleteMessage,
      getRealtimeSnapshot: () => ({ isOffline: false }),
      subscribeRealtimeStatus: () => () => {},
    },
    ...options,
  });
  store.mount();

  return { store, deleteMessage };
}

async function confirmAndSettle(store) {
  store.confirm();
  await flush();
  await flush();
}

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.restoreAllMocks();
});

describe("'Remover' nas ações da mensagem de outra pessoa (CHAT 31.03 e 31.04)", () => {
  const other = {
    id: "msg-1",
    conversationId: "conv-1",
    seq: 3,
    author: { id: "user-9", name: "Rafael Costa", status: "active" },
    kind: "text",
    body: "Conteúdo indevido",
    createdAt: "2026-12-01T12:00:00Z",
  };

  it("aparece com canModerateMessages e não aparece sem ela", () => {
    const actionsWith = (canModerateMessages) =>
      messageChangeActionsOf(other, { viewerId: "user-1", viewer: { canPublish: true, canModerateMessages } });

    expect(actionsWith(true)).toMatchObject({ edit: false, delete: false, remove: true });
    expect(actionsWith(false).remove).toBe(false);
    expect(actionsWith(undefined).remove).toBe(false);
  });

  it("não depende do prazo do autor nem de poder escrever (cenário 3.6)", () => {
    const viewer = { canPublish: false, canModerateMessages: true };
    const later = Date.parse(other.createdAt) + 3 * 24 * 60 * 60 * 1000;

    expect(messageChangeActionsOf(other, { viewerId: "user-1", viewer, now: later }).remove).toBe(true);
  });
});

describe("sobre o mock de cliente do Chat", () => {
  it("(cenário 3.1) o dono do grupo vê 'Remover', confirma e todos veem 'removida pela moderação'", async () => {
    const fromRafael = simulateIncomingMessage(IDS.otherOwnerGroup, RAFAEL, "Conteúdo indevido");
    const viewer = await viewerOf(IDS.otherOwnerGroup, MANAGER);
    expect(viewer.canModerateMessages).toBe(true);
    expect(messageChangeActionsOf(fromRafael, { viewerId: MANAGER.userId, viewer }).remove).toBe(true);

    const onDeleted = jest.fn();
    const { store, deleteMessage } = deletionStore(IDS.otherOwnerGroup, MANAGER, { onDeleted });

    // A confirmação do CHAT 31.09 vem antes da chamada.
    expect(store.request(fromRafael, viewer)).toBe(true);
    expect(store.getSnapshot()).toMatchObject({
      status: DELETION_STATUS.CONFIRMING,
      messageId: fromRafael.id,
      kind: DELETION_KIND.REMOVE,
    });
    expect(deleteMessage).not.toHaveBeenCalled();

    await confirmAndSettle(store);

    expect(deleteMessage).toHaveBeenCalledTimes(1);
    expect(deleteMessage).toHaveBeenCalledWith(IDS.otherOwnerGroup, fromRafael.id, MANAGER);
    const removed = onDeleted.mock.calls[0][0];
    expect(removed.deletion.by).toBe(MESSAGE_DELETION_BY.MODERATION);
    expect(removed).not.toHaveProperty("body");
    expect(messageNoticeOf(removed)).toBe(MESSAGE_NOTICE.REMOVED_BY_MODERATION);
    // O aviso não tem ações (CHAT 31.10).
    expect(messageChangeActionsOf(removed, { viewerId: MANAGER.userId, viewer })).toMatchObject({
      edit: false,
      delete: false,
      remove: false,
    });

    // O autor e os demais participantes veem o mesmo aviso, sem o texto.
    for (const context of [{ roles: [ROLES.EMPLOYEE], userId: RAFAEL }, ADMIN]) {
      const { items } = await chat.listConversationMessages(IDS.otherOwnerGroup, {}, context);
      const shown = items.find((item) => item.id === fromRafael.id);
      expect(messageNoticeOf(shown)).toBe(MESSAGE_NOTICE.REMOVED_BY_MODERATION);
      expect(shown).not.toHaveProperty("body");
    }
    store.dispose();
  });

  it("cancelar a confirmação de remover não chama deleteMessage", async () => {
    const fromRafael = simulateIncomingMessage(IDS.otherOwnerGroup, RAFAEL, "Conteúdo indevido");
    const viewer = await viewerOf(IDS.otherOwnerGroup, MANAGER);
    const { store, deleteMessage } = deletionStore(IDS.otherOwnerGroup, MANAGER);

    expect(store.request(fromRafael, viewer)).toBe(true);
    expect(store.cancel()).toBe(true);

    expect(store.getSnapshot().status).toBe(DELETION_STATUS.IDLE);
    expect(deleteMessage).not.toHaveBeenCalled();
    store.dispose();
  });

  it("(cenário 3.2) quem tem a permissão remove no grupo de outro dono e no canal geral", async () => {
    const inGroup = simulateIncomingMessage(IDS.otherOwnerGroup, RAFAEL, "Conteúdo indevido");
    const inGeneral = simulateIncomingMessage(IDS.general, CARLOS.userId, "Aviso indevido");

    for (const [conversationId, sent] of [
      [IDS.otherOwnerGroup, inGroup],
      [IDS.general, inGeneral],
    ]) {
      const viewer = await viewerOf(conversationId, ADMIN);
      expect(viewer).toMatchObject({ role: "member", canModerateMessages: true });

      const onDeleted = jest.fn();
      const { store } = deletionStore(conversationId, ADMIN, { onDeleted });
      expect(store.request(sent, viewer)).toBe(true);
      expect(store.getSnapshot().kind).toBe(DELETION_KIND.REMOVE);
      await confirmAndSettle(store);

      expect(onDeleted.mock.calls[0][0].deletion.by).toBe(MESSAGE_DELETION_BY.MODERATION);
      store.dispose();
    }
  });

  it("(cenário 3.3) o participante comum não vê 'Remover' nem pede a confirmação", async () => {
    const { items } = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    const fromFernanda = items.find((item) => item.id === "msg-group-3");
    const viewer = await viewerOf(IDS.group, CARLOS);
    expect(viewer.canModerateMessages).toBe(false);
    expect(messageChangeActionsOf(fromFernanda, { viewerId: CARLOS.userId, viewer }).remove).toBe(false);

    const { store, deleteMessage } = deletionStore(IDS.group, CARLOS);
    expect(store.request(fromFernanda, viewer)).toBe(false);
    expect(deleteMessage).not.toHaveBeenCalled();

    // Participante do canal manual sem ser o dono e sem a permissão.
    expect((await viewerOf(IDS.manualChannel, MANAGER)).canModerateMessages).toBe(false);
    store.dispose();
  });

  it("(cenário 3.4) na conversa 1 pra 1 não há 'Remover', nem para quem tem a permissão", async () => {
    const { items } = await chat.listConversationMessages(IDS.direct, {}, ADMIN);
    const fromCarlos = items.find((item) => item.id === "msg-direct-2");
    const viewer = await viewerOf(IDS.direct, ADMIN);
    expect(viewer.canModerateMessages).toBe(false);
    expect(messageChangeActionsOf(fromCarlos, { viewerId: ADMIN.userId, viewer }).remove).toBe(false);

    const { store } = deletionStore(IDS.direct, ADMIN);
    expect(store.request(fromCarlos, viewer)).toBe(false);
    store.dispose();
  });

  it("(cenário 3.4) com o viewer desatualizado na 1 pra 1, a recusa do servidor vira 'sem permissão'", async () => {
    const { items } = await chat.listConversationMessages(IDS.direct, {}, ADMIN);
    const fromCarlos = items.find((item) => item.id === "msg-direct-2");
    const onNotAllowed = jest.fn();
    const { store } = deletionStore(IDS.direct, ADMIN, { onNotAllowed });

    expect(store.request(fromCarlos, { canPublish: true, canModerateMessages: true })).toBe(true);
    await confirmAndSettle(store);

    expect(store.getSnapshot().error).toBe(DELETION_ERROR.NOT_ALLOWED);
    expect(onNotAllowed).toHaveBeenCalledWith("msg-direct-2");
    const { items: after } = await chat.listConversationMessages(IDS.direct, {}, ADMIN);
    expect(after.find((item) => item.id === "msg-direct-2").deletion).toBeUndefined();
    store.dispose();
  });

  it("(cenário 3.6) o dono remove uma mensagem antiga, fora do prazo do autor", async () => {
    // msg-group-1, de Carlos, foi enviada há 100 minutos.
    const { items } = await chat.listConversationMessages(IDS.group, {}, ADMIN);
    const old = items.find((item) => item.id === "msg-group-1");
    const viewer = await viewerOf(IDS.group, ADMIN);
    const onDeleted = jest.fn();
    const { store } = deletionStore(IDS.group, ADMIN, { onDeleted });

    expect(store.request(old, viewer)).toBe(true);
    expect(store.getSnapshot().kind).toBe(DELETION_KIND.REMOVE);
    await confirmAndSettle(store);

    expect(store.getSnapshot().error).toBeNull();
    expect(messageNoticeOf(onDeleted.mock.calls[0][0])).toBe(MESSAGE_NOTICE.REMOVED_BY_MODERATION);
    store.dispose();
  });

  it("a própria mensagem de quem modera segue a regra do autor: 'Excluir', com o aviso do autor (N4)", async () => {
    const own = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000301", body: "Minha mensagem" },
      ADMIN,
    );
    const viewer = await viewerOf(IDS.group, ADMIN);
    expect(viewer.canModerateMessages).toBe(true);
    expect(messageChangeActionsOf(own, { viewerId: ADMIN.userId, viewer })).toMatchObject({
      delete: true,
      remove: false,
    });

    const onDeleted = jest.fn();
    const { store } = deletionStore(IDS.group, ADMIN, { onDeleted });
    expect(store.request(own, viewer)).toBe(true);
    expect(store.getSnapshot().kind).toBe(DELETION_KIND.DELETE);
    await confirmAndSettle(store);

    expect(messageNoticeOf(onDeleted.mock.calls[0][0])).toBe(MESSAGE_NOTICE.DELETED_BY_AUTHOR);
    store.dispose();
  });
});
