import { useEffect, useMemo, useRef, useSyncExternalStore } from "react";
import { editMessage } from "@/services/chat/chat-service";
import { MESSAGE_CHANGE_ERROR_CODES } from "@/services/chat/message-change-types";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { messageChangeActionsOf } from "./message-change-model";
import { isConnectionFailure, isSendableText, sendFailureOf } from "./message-model";
import { createEditWindowCountdown } from "./useEditWindowRemaining";

// Estado do modo de edição do campo de escrever (SPEC-031, T042, T044 e T046;
// CHAT 31.05 a 31.07). Fica fora do `Composer`, que a SPEC-032 também muda: o
// `Composer` recebe só as propriedades do modo de edição (plano, "Arquivos
// divididos com a SPEC-032 e a SPEC-034").
//
// - `start(message, viewer)` abre o modo de edição com o texto atual (CHAT
//   31.05), só quando as ações da mensagem permitem editar
//   (`messageChangeActionsOf`: a própria, antes de `editableUntil`, com
//   `viewer.canPublish` e com conexão).
// - Salvar fica desabilitado com o texto vazio, só com espaços, acima do
//   limite ou igual ao atual, sem mensagem de erro (cenário 1.6, DEC-100 q1),
//   durante o envio e sem conexão (CHAT 31.11): sem conexão, não salva.
// - `remainingMs` conta até `editableUntil` (FR-008; plano, decisão de
//   2026-12-14). O prazo vale no servidor: o salvar não é bloqueado pelo
//   relógio do aparelho, e a recusa vem como 409 `MESSAGE_WINDOW_EXPIRED`.
// - 409 `MESSAGE_WINDOW_EXPIRED`: o campo sai do modo de edição, e o texto
//   recusado fica em `expired` (`{ messageId, draft }`), para o aviso abaixo
//   do balão da mensagem (CHAT 31.07; plano, decisão de 2026-12-14) e
//   `canSendAsNew`, que oferece "Enviar como nova mensagem" (cenário 1.8,
//   FR-009, DEC-090 q1): envia o texto pelo envio da SPEC-024, com um
//   `clientMessageId` novo, sem mudar a original. O aviso some ao enviar, ao
//   abrir outra edição, ao cancelar ou no "x" do aviso (`dismissExpired`), que
//   descarta o texto da edição recusada (CHAT 31.07; Suricato 65f14020, 031-1).
// - 404 `MESSAGE_NOT_FOUND` (mensagem já excluída, D-031-1): fecha o modo de
//   edição e chama `onMessageGone`, para a tela recarregar a página mais
//   recente, que mostra o aviso.
// - 404 da conversa, 403 e 409 `CONVERSATION_ACTION_NOT_ALLOWED`: fecha o modo
//   de edição e chama `onRefusal` com a recusa do envio da SPEC-024
//   (`sendFailureOf`), para a tela buscar a conversa de novo.
// - 400: o rascunho fica, com o erro `invalid`; rede, 5xx e sessão: o rascunho
//   fica, com o erro `connection`, e salvar pode ser tentado de novo. O campo
//   mostra o texto de cada erro acima da linha do campo (CHAT 31.17).
//
// - SPEC-032 (T077): `originalLinkPreview` é a prévia que a mensagem tem ao
//   abrir a edição; `save({ linkPreviewId })` manda `linkPreviewId` só quando
//   a chave vem (ausente, `null` ou o `id` novo, pela regra N12). Quem decide
//   o valor é o `Composer`.
//
// Esta camada não escreve texto de tela: os textos são dos frames do Figma.

export const EDIT_STATUS = Object.freeze({
  IDLE: "idle",
  EDITING: "editing",
  SAVING: "saving",
});

export const EDIT_ERROR = Object.freeze({
  // 409 `MESSAGE_WINDOW_EXPIRED` (CHAT 31.07): vai para `expired`, fora da edição.
  WINDOW_EXPIRED: "windowExpired",
  // Rede, tempo esgotado, 5xx ou sessão: o rascunho fica para tentar de novo.
  CONNECTION: "connection",
  // 400: o servidor recusou o texto.
  INVALID: "invalid",
});

const IDLE_STATE = Object.freeze({
  status: EDIT_STATUS.IDLE,
  messageId: null,
  original: "",
  draft: "",
  // SPEC-032: `Message.linkPreview` ao abrir a edição, ou `null`.
  originalLinkPreview: null,
  // SPEC-030 (T038): `Message.mentions` ao abrir a edição, ou `null`.
  originalMentions: null,
  error: null,
  remainingMs: 0,
  // A edição recusada pelo prazo: `{ messageId, draft }` (CHAT 31.07).
  expired: null,
});

/** O texto pode ser salvo (cenário 1.6, DEC-100 q1; CHAT 31.11). */
export function canSaveDraft(state) {
  return (
    state.status === EDIT_STATUS.EDITING &&
    !state.isOffline &&
    isSendableText(state.draft) &&
    state.draft !== state.original
  );
}

/** "Enviar como nova mensagem" só depois da recusa do prazo (CHAT 31.07, FR-009). */
export function canSendDraftAsNew(state) {
  return Boolean(state.expired) && isSendableText(state.expired.draft);
}

/** O que fazer com a falha de `editMessage`. */
export function editFailureOf(error) {
  const status = error?.status;
  const code = error?.code;

  if (status === 409 && code === MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED) {
    return { error: EDIT_ERROR.WINDOW_EXPIRED };
  }
  if (status === 404 && code === MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND) {
    return { close: true, messageGone: true };
  }
  if (isConnectionFailure(error) || status === 401 || status >= 500) {
    return { error: EDIT_ERROR.CONNECTION };
  }
  if (status === 400) return { error: EDIT_ERROR.INVALID };

  const { refusal } = sendFailureOf(error);
  if (refusal) return { close: true, refusal };

  // Outro 4xx do contrato: o mesmo texto não seria aceito.
  return { error: EDIT_ERROR.INVALID };
}

const DEFAULT_DEPS = Object.freeze({
  editMessage: (...args) => editMessage(...args),
  getRealtimeSnapshot: () => realtimeClient.getSnapshot(),
  subscribeRealtimeStatus: (listener) => realtimeClient.subscribeStatus(listener),
  now: () => Date.now(),
  setTimer: (callback, ms) => setTimeout(callback, ms),
  clearTimer: (timer) => clearTimeout(timer),
});

/**
 * O modo de edição fora do React.
 *
 * @param {string} conversationId
 * @param {{ userId?: string }} context quem edita.
 * @param {{
 *   deps?: object,
 *   send?: (body: string) => boolean,
 *   onSaved?: (message: object) => void,
 *   onMessageGone?: (messageId: string) => void,
 *   onRefusal?: (refusal: string) => void,
 * }} [options] `send` é o envio da conversa aberta (`useConversationMessages`).
 */
export function createMessageEditDraftStore(conversationId, context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const listeners = new Set();
  let callbacks = {
    send: options.send,
    onSaved: options.onSaved,
    onMessageGone: options.onMessageGone,
    onRefusal: options.onRefusal,
  };

  let state = { ...IDLE_STATE, isOffline: readOffline() };
  let started = false;
  let countdown = null;
  let unsubscribeCountdown = null;
  let unsubscribeStatus = null;
  // Invalida a resposta de um salvar de uma edição já fechada.
  let generation = 0;

  function readOffline() {
    return Boolean(deps.getRealtimeSnapshot()?.isOffline);
  }

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  function stopCountdown() {
    unsubscribeCountdown?.();
    countdown?.dispose();
    unsubscribeCountdown = null;
    countdown = null;
  }

  function close() {
    generation += 1;
    stopCountdown();
    setState({ ...IDLE_STATE });
  }

  function handleRealtimeStatus() {
    const isOffline = readOffline();
    if (isOffline !== state.isOffline) setState({ isOffline });
  }

  /** Abre o modo de edição com o texto atual. Devolve `false` se não pode editar. */
  function start(message, viewer) {
    const actions = messageChangeActionsOf(message, {
      viewerId: context?.userId,
      viewer,
      isOffline: readOffline(),
      now: deps.now(),
    });
    if (!actions.edit || message.conversationId !== conversationId) return false;

    close();
    countdown = createEditWindowCountdown(message.editableUntil, deps);
    unsubscribeCountdown = countdown.subscribe(() => setState({ remainingMs: countdown.getSnapshot() }));
    if (started) countdown.start();
    setState({
      status: EDIT_STATUS.EDITING,
      messageId: message.id,
      original: message.body ?? "",
      draft: message.body ?? "",
      originalLinkPreview: message.linkPreview ?? null,
      originalMentions: message.mentions ?? null,
      error: null,
      remainingMs: countdown.getSnapshot(),
      isOffline: readOffline(),
    });

    return true;
  }

  function setDraft(text) {
    if (state.status === EDIT_STATUS.IDLE) return;

    setState({ draft: text, error: null });
  }

  /**
   * Salva com `editMessage`. Devolve `false` quando o texto não pode ser salvo.
   * `options.linkPreviewId` vai no pedido só quando a chave existe (SPEC-032, N12).
   * `options.mentions` (SPEC-030): as menções do texto novo; sem elas, a
   * mensagem fica sem menção (contrato, `EditMessageInput.mentions`).
   */
  function save(options = {}) {
    const current = { ...state, isOffline: readOffline() };
    if (current.isOffline !== state.isOffline) setState({ isOffline: current.isOffline });
    if (!canSaveDraft(current)) return false;

    const { messageId, draft } = current;
    const saving = generation;
    setState({ status: EDIT_STATUS.SAVING, error: null });

    const input =
      "linkPreviewId" in options ? { body: draft, linkPreviewId: options.linkPreviewId } : { body: draft };
    if (options.mentions?.length) input.mentions = options.mentions;
    deps.editMessage(conversationId, messageId, input, context).then(
      (message) => {
        // A edição salva vale mesmo se o modo de edição já foi fechado.
        if (started) callbacks.onSaved?.(message);
        if (started && saving === generation) close();
      },
      (error) => {
        if (!started || saving !== generation) return;

        const failure = editFailureOf(error);
        if (failure.error === EDIT_ERROR.WINDOW_EXPIRED) {
          close();
          setState({ expired: { messageId, draft } });
          return;
        }
        if (failure.close) {
          close();
          if (failure.messageGone) callbacks.onMessageGone?.(messageId);
          if (failure.refusal) callbacks.onRefusal?.(failure.refusal);
          return;
        }
        setState({ status: EDIT_STATUS.EDITING, error: failure.error });
      },
    );

    return true;
  }

  /**
   * "Enviar como nova mensagem" (CHAT 31.07, cenário 1.8): envia o texto da
   * edição recusada pelo envio da conversa e fecha o modo de edição. A
   * original fica como estava.
   */
  function sendAsNew() {
    if (!canSendDraftAsNew(state) || !callbacks.send) return false;
    if (!callbacks.send(state.expired.draft)) return false;

    close();
    return true;
  }

  /** O "x" do aviso do prazo (CHAT 31.07): descarta o texto da edição recusada. */
  function dismissExpired() {
    if (!state.expired) return false;

    setState({ expired: null });
    return true;
  }

  return {
    start,
    setDraft,
    save,
    sendAsNew,
    dismissExpired,
    cancel: close,
    setCallbacks(next) {
      callbacks = { ...callbacks, ...next };
    },
    mount() {
      if (started) return;
      started = true;
      unsubscribeStatus = deps.subscribeRealtimeStatus(handleRealtimeStatus);
      handleRealtimeStatus();
      countdown?.start();
    },
    dispose() {
      started = false;
      generation += 1;
      stopCountdown();
      unsubscribeStatus?.();
      unsubscribeStatus = null;
    },
    getSnapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Hook do modo de edição: `{ status, messageId, original, draft, error,
 * remainingMs, isOffline, expired, isEditing, isSaving, canSave, canSendAsNew, start,
 * setDraft, save, sendAsNew, dismissExpired, cancel }`.
 *
 * @param {string} conversationId
 * @param {{ userId?: string }} context
 * @param {{ send?: Function, onSaved?: Function, onMessageGone?: Function, onRefusal?: Function }} [callbacks]
 *   Na tela: `send` e `onSaved` são `send` e `applyUpdated` de
 *   `useConversationMessages`, e `onMessageGone`, o `refreshLatest` dele.
 */
export default function useMessageEditDraft(conversationId, context, callbacks = {}) {
  const store = useMemo(
    () => createMessageEditDraftStore(conversationId, context),
    [conversationId, context],
  );
  const latest = useRef(callbacks);

  // As funções mais recentes da tela, sem recriar o estado da edição.
  useEffect(() => {
    latest.current = callbacks;
  });

  useEffect(() => {
    store.setCallbacks({
      send: (body) => latest.current.send?.(body) ?? false,
      onSaved: (message) => latest.current.onSaved?.(message),
      onMessageGone: (messageId) => latest.current.onMessageGone?.(messageId),
      onRefusal: (refusal) => latest.current.onRefusal?.(refusal),
    });
    store.mount();

    return () => store.dispose();
  }, [store]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  return {
    ...state,
    isEditing: state.status !== EDIT_STATUS.IDLE,
    isSaving: state.status === EDIT_STATUS.SAVING,
    canSave: canSaveDraft(state),
    canSendAsNew: canSendDraftAsNew(state),
    start: store.start,
    setDraft: store.setDraft,
    save: store.save,
    sendAsNew: store.sendAsNew,
    dismissExpired: store.dismissExpired,
    cancel: store.cancel,
  };
}
