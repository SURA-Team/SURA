// Edição da própria mensagem no aplicativo (SPEC-031, T040, T042, T044, T045 e
// T046), só a lógica: as ações e o tempo restante por `editableUntil` (CHAT
// 31.01, 31.02 e 31.04; cenários 1.3, 1.4 e 1.7; FR-008), o modo de edição com
// o texto atual (CHAT 31.05), o salvar desabilitado com o texto vazio, só com
// espaços ou igual (cenário 1.6, DEC-100 q1), a mensagem salva com "(editada)"
// (CHAT 31.06, cenário 1.1), a recusa do prazo com "Enviar como nova mensagem"
// (CHAT 31.07, cenário 1.8, FR-009), a excluída que responde 404 (D-031-1) e o
// estado sem conexão (CHAT 31.11). A tela espera o Figma (T022 e T047).
jest.mock("../../../services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../../../services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const chat = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MESSAGE_CHANGE_ERROR_CODES } = require("@/services/chat/message-change-types");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { ROLES } = require("@/services/permissions/roles");
const { isEditedMessage, messageChangeActionsOf } = require("../message-change-model");
const { SEND_REFUSAL } = require("../message-model");
const useEditWindowRemaining = require("../useEditWindowRemaining").default;
const { createEditWindowCountdown } = require("../useEditWindowRemaining");
const useMessageEditDraft = require("../useMessageEditDraft").default;
const {
  canSaveDraft,
  canSendDraftAsNew,
  createMessageEditDraftStore,
  EDIT_ERROR,
  EDIT_STATUS,
  editFailureOf,
} = require("../useMessageEditDraft");

const SECOND = 1000;
const MINUTE = 60 * SECOND;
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
  body: "Bom dia",
  createdAt: new Date(START).toISOString(),
  editableUntil: new Date(START + 15 * MINUTE).toISOString(),
  ...changes,
});

const apiError = (status, code) => new ApiRequestError("recusa", { status, code });

/** Relógio e agendador falsos, para a contagem andar sem esperar. */
function fakeClock(at = START) {
  const clock = { now: at, timers: new Map(), nextId: 1 };

  clock.deps = {
    now: () => clock.now,
    setTimer: (callback, ms) => {
      const id = clock.nextId;
      clock.nextId += 1;
      clock.timers.set(id, { callback, at: clock.now + ms });
      return id;
    },
    clearTimer: (id) => clock.timers.delete(id),
  };
  clock.advance = (ms) => {
    const until = clock.now + ms;
    for (;;) {
      const due = [...clock.timers.entries()]
        .filter(([, timer]) => timer.at <= until)
        .sort((a, b) => a[1].at - b[1].at)[0];
      if (!due) break;
      clock.timers.delete(due[0]);
      clock.now = due[1].at;
      due[1].callback();
    }
    clock.now = until;
  };

  return clock;
}

function createStore({ clock = fakeClock(), offline = false, editMessage, ...options } = {}) {
  const realtime = { isOffline: offline, listeners: new Set() };
  const store = createMessageEditDraftStore("conv-1", CONTEXT, {
    deps: {
      ...clock.deps,
      editMessage: editMessage ?? jest.fn(async (_c, id, { body }) => message({ id, body, editedAt: "x" })),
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

  return { store, clock, realtime };
}

const flush = () => new Promise((resolve) => setImmediate(resolve));

describe("ações e tempo restante (CHAT 31.01, 31.02 e 31.04)", () => {
  it("'Editar' aparece antes de editableUntil e some quando a contagem chega a zero", () => {
    const clock = fakeClock(START + 14 * MINUTE + 58 * SECOND);
    const countdown = createEditWindowCountdown(message().editableUntil, clock.deps);
    const seen = [];
    countdown.subscribe(() => seen.push(countdown.getSnapshot()));
    countdown.start();

    const actionsAt = () =>
      messageChangeActionsOf(message(), { viewerId: ANA.id, viewer: VIEWER, now: clock.now });

    expect(countdown.getSnapshot()).toBe(2 * SECOND);
    expect(actionsAt()).toMatchObject({ edit: true, delete: true });

    clock.advance(SECOND);
    expect(countdown.getSnapshot()).toBe(SECOND);
    clock.advance(SECOND);
    expect(countdown.getSnapshot()).toBe(0);
    expect(seen).toEqual([SECOND, 0]);
    expect(actionsAt()).toMatchObject({ edit: false, delete: false });
    // No zero, nada mais fica agendado.
    expect(clock.timers.size).toBe(0);
  });

  it("acompanha a virada de segundo do tempo restante, sem atrasar", () => {
    const clock = fakeClock(START + 14 * MINUTE + 58.5 * SECOND);
    const countdown = createEditWindowCountdown(message().editableUntil, clock.deps);
    countdown.start();

    expect(countdown.getSnapshot()).toBe(1.5 * SECOND);
    clock.advance(0.5 * SECOND);
    expect(countdown.getSnapshot()).toBe(SECOND);
  });

  it("dispose cancela o agendamento", () => {
    const clock = fakeClock();
    const countdown = createEditWindowCountdown(message().editableUntil, clock.deps);
    countdown.start();
    expect(clock.timers.size).toBe(1);

    countdown.dispose();
    expect(clock.timers.size).toBe(0);
  });

  it("sem editableUntil (mensagem de outra pessoa), fica em zero e não agenda", () => {
    const clock = fakeClock();
    const other = message({ author: BRUNO, editableUntil: undefined });
    const countdown = createEditWindowCountdown(other.editableUntil, clock.deps);
    countdown.start();

    expect(countdown.getSnapshot()).toBe(0);
    expect(clock.timers.size).toBe(0);
    expect(messageChangeActionsOf(other, { viewerId: ANA.id, viewer: VIEWER, now: clock.now }).edit).toBe(
      false,
    );
  });

  it("o hook conta o tempo com a tela aberta e limpa o agendamento ao fechar", () => {
    jest.useFakeTimers({ now: START + 14 * MINUTE + 57 * SECOND });
    try {
      let remaining;
      function Probe({ target }) {
        remaining = useEditWindowRemaining(target);
        return null;
      }
      let renderer;
      act(() => {
        renderer = create(React.createElement(Probe, { target: message() }));
      });
      expect(remaining).toBe(3 * SECOND);

      act(() => jest.advanceTimersByTime(SECOND));
      expect(remaining).toBe(2 * SECOND);
      act(() => jest.advanceTimersByTime(2 * SECOND));
      expect(remaining).toBe(0);

      act(() => renderer.unmount());
      expect(jest.getTimerCount()).toBe(0);
    } finally {
      jest.useRealTimers();
    }
  });
});

describe("modo de edição (CHAT 31.05 e 31.06)", () => {
  it("abre com o texto atual e conta o tempo restante", () => {
    const { store, clock } = createStore({ clock: fakeClock(START + 10 * MINUTE) });

    expect(store.start(message(), VIEWER)).toBe(true);
    expect(store.getSnapshot()).toMatchObject({
      status: EDIT_STATUS.EDITING,
      messageId: "msg-1",
      original: "Bom dia",
      draft: "Bom dia",
      remainingMs: 5 * MINUTE,
    });

    clock.advance(SECOND);
    expect(store.getSnapshot().remainingMs).toBe(5 * MINUTE - SECOND);
  });

  it("não abre na mensagem de outra pessoa, depois do prazo, sem poder escrever ou na excluída", () => {
    const { store } = createStore();
    const { body: _body, editableUntil: _until, ...rest } = message();

    expect(store.start(message({ author: BRUNO, editableUntil: undefined }), VIEWER)).toBe(false);
    expect(store.start(message({ editableUntil: new Date(START).toISOString() }), VIEWER)).toBe(false);
    expect(store.start(message(), { ...VIEWER, canPublish: false })).toBe(false);
    expect(store.start({ ...rest, deletion: { by: "author", deletedAt: "x" } }, VIEWER)).toBe(false);
    expect(store.getSnapshot().status).toBe(EDIT_STATUS.IDLE);
  });

  it("salvar fica desabilitado com o texto vazio, só com espaços ou igual (cenário 1.6)", () => {
    const { store } = createStore();
    const editMessage = jest.fn();
    const { store: other } = createStore({ editMessage });
    other.start(message(), VIEWER);

    store.start(message(), VIEWER);
    const canSave = () => canSaveDraft(store.getSnapshot());

    expect(canSave()).toBe(false);
    store.setDraft("");
    expect(canSave()).toBe(false);
    store.setDraft("   \n ");
    expect(canSave()).toBe(false);
    store.setDraft("Bom dia!");
    expect(canSave()).toBe(true);

    // Sem mensagem de erro, e nada é enviado.
    other.setDraft("  ");
    expect(other.save()).toBe(false);
    expect(other.getSnapshot().error).toBeNull();
    expect(editMessage).not.toHaveBeenCalled();
  });

  it("salva com editMessage, entrega a mensagem com '(editada)' e fecha (cenário 1.1)", async () => {
    const onSaved = jest.fn();
    const editMessage = jest.fn(async (_c, id, { body }) =>
      message({ id, body, editedAt: "2026-12-04T12:05:00Z" }),
    );
    const { store } = createStore({ editMessage, onSaved });
    store.start(message(), VIEWER);
    store.setDraft("Bom dia, pessoal");

    expect(store.save()).toBe(true);
    expect(store.getSnapshot().status).toBe(EDIT_STATUS.SAVING);
    // Durante o envio, não salva de novo.
    expect(store.save()).toBe(false);
    await flush();

    expect(editMessage).toHaveBeenCalledWith("conv-1", "msg-1", { body: "Bom dia, pessoal" }, CONTEXT);
    expect(onSaved).toHaveBeenCalledTimes(1);
    expect(onSaved.mock.calls[0][0].body).toBe("Bom dia, pessoal");
    expect(isEditedMessage(onSaved.mock.calls[0][0])).toBe(true);
    expect(store.getSnapshot().status).toBe(EDIT_STATUS.IDLE);
  });

  it("cancelar fecha sem salvar e limpa a contagem", () => {
    const { store, clock } = createStore();
    store.start(message(), VIEWER);
    store.setDraft("Outro texto");

    store.cancel();
    expect(store.getSnapshot()).toMatchObject({ status: EDIT_STATUS.IDLE, draft: "", messageId: null });
    expect(clock.timers.size).toBe(0);
  });
});

describe("recusas da edição", () => {
  it("prazo vencido: sai da edição, guarda o texto e oferece 'Enviar como nova mensagem' (CHAT 31.07, cenário 1.8)", async () => {
    const send = jest.fn(() => true);
    const editMessage = jest.fn(async () => {
      throw apiError(409, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED);
    });
    const { store } = createStore({ editMessage, send });
    store.start(message(), VIEWER);
    store.setDraft("Texto corrigido");
    store.save();
    await flush();

    // O campo sai do modo de edição; o aviso vai para o balão (plano, 2026-12-14).
    const state = store.getSnapshot();
    expect(state).toMatchObject({
      status: EDIT_STATUS.IDLE,
      error: null,
      expired: { messageId: "msg-1", draft: "Texto corrigido" },
    });
    expect(canSaveDraft(state)).toBe(false);
    expect(canSendDraftAsNew(state)).toBe(true);

    expect(store.sendAsNew()).toBe(true);
    expect(send).toHaveBeenCalledWith("Texto corrigido");
    expect(editMessage).toHaveBeenCalledTimes(1);
    expect(store.getSnapshot()).toMatchObject({ status: EDIT_STATUS.IDLE, expired: null });
  });

  it("o aviso do prazo some ao abrir outra edição ou ao cancelar", async () => {
    const editMessage = jest.fn(async () => {
      throw apiError(409, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED);
    });
    const { store } = createStore({ editMessage });
    store.start(message(), VIEWER);
    store.setDraft("Texto corrigido");
    store.save();
    await flush();
    expect(store.getSnapshot().expired).not.toBeNull();

    store.cancel();
    expect(store.getSnapshot().expired).toBeNull();
    expect(store.sendAsNew()).toBe(false);
  });

  it("(CHAT 31.07, 031-1) o 'x' do aviso descarta o texto da edição recusada", async () => {
    const send = jest.fn(() => true);
    const editMessage = jest.fn(async () => {
      throw apiError(409, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED);
    });
    const { store } = createStore({ editMessage, send });
    expect(store.dismissExpired()).toBe(false);
    store.start(message(), VIEWER);
    store.setDraft("Texto corrigido");
    store.save();
    await flush();

    expect(store.dismissExpired()).toBe(true);
    expect(store.getSnapshot()).toMatchObject({ status: EDIT_STATUS.IDLE, expired: null });
    expect(store.sendAsNew()).toBe(false);
    expect(send).not.toHaveBeenCalled();
  });

  it("'Enviar como nova mensagem' só existe depois da recusa do prazo", () => {
    const send = jest.fn(() => true);
    const { store } = createStore({ send });
    store.start(message(), VIEWER);
    store.setDraft("Texto novo");

    expect(store.sendAsNew()).toBe(false);
    expect(send).not.toHaveBeenCalled();
  });

  it("mensagem já excluída (404 MESSAGE_NOT_FOUND, D-031-1): fecha e pede a página mais recente", async () => {
    const onMessageGone = jest.fn();
    const onSaved = jest.fn();
    const editMessage = jest.fn(async () => {
      throw apiError(404, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND);
    });
    const { store } = createStore({ editMessage, onMessageGone, onSaved });
    store.start(message(), VIEWER);
    store.setDraft("Texto novo");
    store.save();
    await flush();

    expect(store.getSnapshot().status).toBe(EDIT_STATUS.IDLE);
    expect(onMessageGone).toHaveBeenCalledWith("msg-1");
    expect(onSaved).not.toHaveBeenCalled();
  });

  it("sem participar mais ou sem poder escrever: fecha com a recusa do envio", async () => {
    for (const [error, refusal] of [
      [apiError(404, "CONVERSATION_NOT_FOUND"), SEND_REFUSAL.REMOVED],
      [apiError(403, "FORBIDDEN"), SEND_REFUSAL.CANNOT_WRITE],
      [apiError(409, "CONVERSATION_ACTION_NOT_ALLOWED"), SEND_REFUSAL.CANNOT_WRITE],
    ]) {
      const onRefusal = jest.fn();
      const { store } = createStore({ editMessage: jest.fn(async () => Promise.reject(error)), onRefusal });
      store.start(message(), VIEWER);
      store.setDraft("Texto novo");
      store.save();
      await flush();

      expect(store.getSnapshot().status).toBe(EDIT_STATUS.IDLE);
      expect(onRefusal).toHaveBeenCalledWith(refusal);
    }
  });

  it("falha de rede ou do servidor: mantém o rascunho e deixa salvar de novo", async () => {
    const editMessage = jest
      .fn()
      .mockRejectedValueOnce(new ApiRequestError("sem rede", { status: 0 }))
      .mockResolvedValueOnce(message({ body: "Texto novo", editedAt: "x" }));
    const onSaved = jest.fn();
    const { store } = createStore({ editMessage, onSaved });
    store.start(message(), VIEWER);
    store.setDraft("Texto novo");
    store.save();
    await flush();

    expect(store.getSnapshot()).toMatchObject({
      status: EDIT_STATUS.EDITING,
      error: EDIT_ERROR.CONNECTION,
      draft: "Texto novo",
    });
    expect(store.save()).toBe(true);
    await flush();
    expect(onSaved).toHaveBeenCalledTimes(1);
  });

  it("classifica as respostas de editMessage", () => {
    expect(editFailureOf(apiError(500, "INTERNAL_ERROR"))).toEqual({ error: EDIT_ERROR.CONNECTION });
    expect(editFailureOf(apiError(401, "UNAUTHORIZED"))).toEqual({ error: EDIT_ERROR.CONNECTION });
    expect(editFailureOf(apiError(400, "VALIDATION_ERROR"))).toEqual({ error: EDIT_ERROR.INVALID });
  });

  it("a resposta de uma edição cancelada não reabre o modo de edição", async () => {
    let reject;
    const editMessage = jest.fn(
      () =>
        new Promise((_resolve, rejectWith) => {
          reject = rejectWith;
        }),
    );
    const { store } = createStore({ editMessage });
    store.start(message(), VIEWER);
    store.setDraft("Texto novo");
    store.save();
    store.cancel();
    reject(apiError(409, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED));
    await flush();

    expect(store.getSnapshot()).toMatchObject({ status: EDIT_STATUS.IDLE, error: null });
  });
});

describe("sem conexão (CHAT 31.11)", () => {
  it("não abre a edição sem conexão", () => {
    const { store } = createStore({ offline: true });

    expect(store.start(message(), VIEWER)).toBe(false);
  });

  it("a conexão cai durante a edição: não salva até voltar", async () => {
    const editMessage = jest.fn(async (_c, id, { body }) => message({ id, body, editedAt: "x" }));
    const { store, realtime } = createStore({ editMessage });
    store.start(message(), VIEWER);
    store.setDraft("Texto novo");

    realtime.setOffline(true);
    expect(store.getSnapshot().isOffline).toBe(true);
    expect(store.save()).toBe(false);
    expect(editMessage).not.toHaveBeenCalled();
    expect(store.getSnapshot().draft).toBe("Texto novo");

    realtime.setOffline(false);
    expect(store.save()).toBe(true);
    await flush();
    expect(editMessage).toHaveBeenCalledTimes(1);
  });
});

describe("sobre o mock de cliente do Chat", () => {
  const CARLOS = { roles: [ROLES.EMPLOYEE], userId: "user-2" };
  const viewerOf = async () => (await chat.getConversation(IDS.group, CARLOS)).viewer;

  beforeEach(() => {
    resetChatMock();
  });

  afterEach(() => {
    jest.restoreAllMocks();
  });

  function realStore(options) {
    return createMessageEditDraftStore(IDS.group, CARLOS, {
      deps: {
        getRealtimeSnapshot: () => ({ isOffline: false }),
        subscribeRealtimeStatus: () => () => {},
      },
      ...options,
    });
  }

  it("salva e devolve a mensagem com editedAt (cenário 1.1)", async () => {
    const sent = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000101", body: "Reunião às 9h" },
      CARLOS,
    );
    const onSaved = jest.fn();
    const store = realStore({ onSaved });
    store.mount();

    expect(store.start(sent, await viewerOf())).toBe(true);
    expect(store.getSnapshot().draft).toBe("Reunião às 9h");
    store.setDraft("Reunião às 10h");
    store.save();
    await flush();
    await flush();

    expect(onSaved).toHaveBeenCalledTimes(1);
    const saved = onSaved.mock.calls[0][0];
    expect(saved).toMatchObject({ id: sent.id, body: "Reunião às 10h" });
    expect(isEditedMessage(saved)).toBe(true);
    store.dispose();
  });

  it("depois do prazo, 'Enviar como nova mensagem' envia o texto e a original fica como estava (cenário 1.8)", async () => {
    const sent = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000102", body: "Original" },
      CARLOS,
    );
    const viewer = await viewerOf();
    const store = realStore({
      send: (body) => {
        chat.sendMessage(IDS.group, { clientMessageId: "00000000-0000-4000-8000-000000000103", body }, CARLOS);
        return true;
      },
    });
    store.mount();
    expect(store.start(sent, viewer)).toBe(true);
    store.setDraft("Corrigido");

    // A edição chega ao servidor depois do prazo (caso de borda: minuto 14, salvo no 16).
    const later = Date.parse(sent.editableUntil) + MINUTE;
    jest.spyOn(Date, "now").mockReturnValue(later);
    store.save();
    await flush();
    await flush();
    expect(store.getSnapshot().expired).toEqual({ messageId: sent.id, draft: "Corrigido" });

    expect(store.sendAsNew()).toBe(true);
    await flush();
    await flush();

    const page = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    const original = page.items.find((item) => item.id === sent.id);
    expect(original.body).toBe("Original");
    expect(original.editedAt).toBeUndefined();
    expect(page.items.some((item) => item.id !== sent.id && item.body === "Corrigido")).toBe(true);
    store.dispose();
  });

  it("mensagem excluída em outro aparelho: a edição responde 404 e fecha (D-031-1)", async () => {
    const sent = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000104", body: "Vai sumir" },
      CARLOS,
    );
    const onMessageGone = jest.fn();
    const store = realStore({ onMessageGone });
    store.mount();
    store.start(sent, await viewerOf());
    await chat.deleteMessage(IDS.group, sent.id, CARLOS);

    store.setDraft("Texto novo");
    store.save();
    await flush();
    await flush();

    expect(onMessageGone).toHaveBeenCalledWith(sent.id);
    expect(store.getSnapshot().status).toBe(EDIT_STATUS.IDLE);
    store.dispose();
  });
});

describe("hook useMessageEditDraft", () => {
  it("expõe canSave e isEditing e limpa a contagem ao desmontar", () => {
    jest.useFakeTimers({ now: START + MINUTE });
    try {
      let edit;
      function Probe() {
        edit = useMessageEditDraft("conv-1", CONTEXT, {});
        return null;
      }
      let renderer;
      act(() => {
        renderer = create(React.createElement(Probe));
      });
      expect(edit.isEditing).toBe(false);

      act(() => {
        edit.start(message(), VIEWER);
      });
      expect(edit).toMatchObject({ isEditing: true, canSave: false, canSendAsNew: false });
      act(() => edit.setDraft("Bom dia!"));
      expect(edit.canSave).toBe(true);
      act(() => jest.advanceTimersByTime(SECOND));
      expect(edit.remainingMs).toBe(14 * MINUTE - SECOND);

      act(() => renderer.unmount());
      expect(jest.getTimerCount()).toBe(0);
    } finally {
      jest.useRealTimers();
    }
  });
});

describe("refreshLatest com message.updated no meio (pesquisa, R6)", () => {
  const { createConversationMessagesStore, LOAD_STATUS } = require("../useConversationMessages");

  it("a página lida antes da edição não desfaz o message.updated que chegou durante a busca", async () => {
    const original = message({ conversationId: "conv-1", body: "Bom dia" });
    let updatedListener = null;
    let resolveRefresh;
    const listMessages = jest
      .fn()
      .mockResolvedValueOnce({ items: [original] })
      .mockImplementationOnce(() => new Promise((resolve) => (resolveRefresh = resolve)));
    const store = createConversationMessagesStore("conv-1", CONTEXT, {
      deps: {
        listMessages,
        markRead: jest.fn(async () => ({})),
        hasRecentInteraction: () => false,
        markInteraction: () => {},
        subscribeInteraction: () => () => {},
        subscribeEvents: () => () => {},
        subscribeResync: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
        subscribeMessageUpdated: (listener) => {
          updatedListener = listener;
          return () => {};
        },
      },
    });
    store.start();
    await flush();
    expect(store.getSnapshot().status).toBe(LOAD_STATUS.READY);

    const refreshing = store.refreshLatest();
    const edited = { ...original, body: "Boa tarde", editedAt: new Date(START + MINUTE).toISOString() };
    updatedListener(edited);
    resolveRefresh({ items: [original] });
    await refreshing;

    expect(store.getSnapshot().messages).toEqual([edited]);
    store.dispose();
  });
});
