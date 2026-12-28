import { useEffect, useMemo, useRef, useSyncExternalStore } from "react";
import { CHAT_ERROR_CODES } from "@/services/chat/chat-types";
import { deleteMessage } from "@/services/chat/chat-service";
import { MESSAGE_CHANGE_ERROR_CODES } from "@/services/chat/message-change-types";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { messageChangeActionsOf } from "./message-change-model";
import { isConnectionFailure, SEND_REFUSAL } from "./message-model";

// Exclusão de uma mensagem, com a confirmação antes da chamada (SPEC-031, T060
// e T061, só a lógica; CHAT 31.08 a 31.10). Fica em arquivo próprio, fora de
// `useConversationMessages.js` e de `MessageActions`, que a SPEC-032 e a
// SPEC-034 também mudam (plano, "Arquivos divididos com a SPEC-032 e a
// SPEC-034").
//
// - `request(message, viewer)` pede a confirmação, só quando as ações da
//   mensagem permitem (`messageChangeActionsOf`): "Excluir" na própria, antes
//   de `editableUntil`, sem exigir `viewer.canPublish` (N3), com a confirmação
//   do CHAT 31.08; "Remover" na de outra pessoa, com
//   `viewer.canModerateMessages`, com a do CHAT 31.09 (história 3). `kind` diz
//   qual das duas a tela mostra. Uma mensagem por vez: não há exclusão em
//   massa (cenário 2.5, FR-006).
// - `confirm()` chama `deleteMessage`; `cancel()` fecha sem chamar. Com a
//   chamada em curso, um segundo toque (confirmar, pedir ou cancelar) é
//   ignorado. Sem conexão, nada é pedido nem confirmado (CHAT 31.11).
// - O prazo é conferido no servidor: confirmar não é bloqueado pelo relógio do
//   aparelho, como o salvar da edição (plano, decisões da Fase 3), e a recusa
//   vem como 409 `MESSAGE_WINDOW_EXPIRED`.
// - 200: a resposta (o aviso, `deletion`) vai para `onDeleted`, que na tela é o
//   `applyUpdated` de `useConversationMessages`. A repetição responde 200 com
//   o aviso (D-031-1), então tentar de novo depois de falha de rede é seguro.
// - 409 `MESSAGE_WINDOW_EXPIRED`: fecha a confirmação com o erro
//   `windowExpired` (cenário 2.2); a tela mostra o aviso abaixo do balão
//   (CHAT 31.12), e o "x" dele chama `cancel`.
// - 404 `MESSAGE_NOT_FOUND`: fecha e chama `onMessageGone`, para a tela tirar
//   a mensagem (pesquisa, R10).
// - 404 da conversa: fecha e chama `onRefusal` com a recusa do envio da
//   SPEC-024 (não participa mais), como a edição (plano, decisões da Fase 3).
// - 403 e 409 `CONVERSATION_ACTION_NOT_ALLOWED` (moderação sem permissão ou na
//   1 pra 1): fecha com o erro `notAllowed` e chama `onNotAllowed`, para a tela
//   buscar a conversa de novo e atualizar `viewer` (ações sem "Remover"); na
//   remoção, a tela mostra o aviso abaixo do balão (CHAT 31.13).
// - Rede, 5xx e sessão: a confirmação fica aberta com o erro `connection`, e
//   confirmar pode ser tentado de novo; a tela mostra o aviso acima dos botões
//   (CHAT 31.14).
//
// Esta camada não escreve texto de tela: os textos são dos frames do Figma.

export const DELETION_STATUS = Object.freeze({
  IDLE: "idle",
  CONFIRMING: "confirming",
  DELETING: "deleting",
});

/** Qual confirmação a tela mostra. */
export const DELETION_KIND = Object.freeze({
  // A própria mensagem (CHAT 31.08).
  DELETE: "delete",
  // A de outra pessoa, pela moderação (CHAT 31.09).
  REMOVE: "remove",
});

export const DELETION_ERROR = Object.freeze({
  // 409 `MESSAGE_WINDOW_EXPIRED` (cenário 2.2).
  WINDOW_EXPIRED: "windowExpired",
  // 403 ou 409 `CONVERSATION_ACTION_NOT_ALLOWED`, ou outro 4xx do contrato.
  NOT_ALLOWED: "notAllowed",
  // Rede, tempo esgotado, 5xx ou sessão: dá para confirmar de novo.
  CONNECTION: "connection",
});

const IDLE_STATE = Object.freeze({
  status: DELETION_STATUS.IDLE,
  messageId: null,
  kind: null,
  error: null,
});

/** Confirmar chama `deleteMessage` (CHAT 31.08 e 31.09; CHAT 31.11). */
export function canConfirmDeletion(state) {
  return state.status === DELETION_STATUS.CONFIRMING && !state.isOffline;
}

/** O que fazer com a falha de `deleteMessage`. */
export function deletionFailureOf(error) {
  const status = error?.status;
  const code = error?.code;

  if (isConnectionFailure(error) || status === 401 || status >= 500) {
    return { keepOpen: true, error: DELETION_ERROR.CONNECTION };
  }
  if (status === 409 && code === MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED) {
    return { error: DELETION_ERROR.WINDOW_EXPIRED };
  }
  if (status === 404 && code === MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND) {
    return { messageGone: true };
  }
  if (status === 404 && (!code || code === CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND)) {
    return { refusal: SEND_REFUSAL.REMOVED };
  }
  if (status === 403 || (status === 409 && code === CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED)) {
    return { error: DELETION_ERROR.NOT_ALLOWED, notAllowed: true };
  }

  // Outro 4xx do contrato: o mesmo pedido não seria aceito.
  return { error: DELETION_ERROR.NOT_ALLOWED };
}

const DEFAULT_DEPS = Object.freeze({
  deleteMessage: (...args) => deleteMessage(...args),
  getRealtimeSnapshot: () => realtimeClient.getSnapshot(),
  subscribeRealtimeStatus: (listener) => realtimeClient.subscribeStatus(listener),
  now: () => Date.now(),
});

/**
 * A exclusão fora do React.
 *
 * @param {string} conversationId
 * @param {{ userId?: string }} context quem exclui.
 * @param {{
 *   deps?: object,
 *   onDeleted?: (message: object) => void,
 *   onMessageGone?: (messageId: string) => void,
 *   onRefusal?: (refusal: string) => void,
 *   onNotAllowed?: (messageId: string) => void,
 * }} [options]
 */
export function createMessageDeletionStore(conversationId, context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const listeners = new Set();
  let callbacks = {
    onDeleted: options.onDeleted,
    onMessageGone: options.onMessageGone,
    onRefusal: options.onRefusal,
    onNotAllowed: options.onNotAllowed,
  };

  let state = { ...IDLE_STATE, isOffline: readOffline() };
  let started = false;
  let unsubscribeStatus = null;

  function readOffline() {
    return Boolean(deps.getRealtimeSnapshot()?.isOffline);
  }

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  function handleRealtimeStatus() {
    const isOffline = readOffline();
    if (isOffline !== state.isOffline) setState({ isOffline });
  }

  /**
   * Pede a confirmação da exclusão da mensagem. Devolve `false` se ela não
   * pode ser excluída ou removida, sem conexão ou com uma exclusão em curso.
   */
  function request(message, viewer) {
    if (state.status === DELETION_STATUS.DELETING) return false;

    const isOffline = readOffline();
    if (isOffline !== state.isOffline) setState({ isOffline });

    const actions = messageChangeActionsOf(message, {
      viewerId: context?.userId,
      viewer,
      isOffline,
      now: deps.now(),
    });
    if (message?.conversationId !== conversationId) return false;

    let kind = null;
    if (actions.delete) kind = DELETION_KIND.DELETE;
    else if (actions.remove) kind = DELETION_KIND.REMOVE;
    if (!kind) return false;

    setState({ status: DELETION_STATUS.CONFIRMING, messageId: message.id, kind, error: null });

    return true;
  }

  /** Fecha a confirmação ou o erro. Ignorado com a exclusão em curso. */
  function cancel() {
    if (state.status === DELETION_STATUS.DELETING) return false;

    setState({ ...IDLE_STATE });
    return true;
  }

  /** Chama `deleteMessage`. Devolve `false` quando não há o que confirmar. */
  function confirm() {
    const current = { ...state, isOffline: readOffline() };
    if (current.isOffline !== state.isOffline) setState({ isOffline: current.isOffline });
    if (!canConfirmDeletion(current)) return false;

    const { messageId } = current;
    setState({ status: DELETION_STATUS.DELETING, error: null });

    deps.deleteMessage(conversationId, messageId, context).then(
      (message) => {
        if (!started) return;

        setState({ ...IDLE_STATE });
        callbacks.onDeleted?.(message);
      },
      (error) => {
        if (!started) return;

        const failure = deletionFailureOf(error);
        if (failure.keepOpen) {
          setState({ status: DELETION_STATUS.CONFIRMING, error: failure.error });
          return;
        }

        setState(
          failure.error
            ? { status: DELETION_STATUS.IDLE, error: failure.error }
            : { ...IDLE_STATE },
        );
        if (failure.messageGone) callbacks.onMessageGone?.(messageId);
        if (failure.refusal) callbacks.onRefusal?.(failure.refusal);
        if (failure.notAllowed) callbacks.onNotAllowed?.(messageId);
      },
    );

    return true;
  }

  return {
    request,
    confirm,
    cancel,
    setCallbacks(next) {
      callbacks = { ...callbacks, ...next };
    },
    mount() {
      if (started) return;
      started = true;
      unsubscribeStatus = deps.subscribeRealtimeStatus(handleRealtimeStatus);
      handleRealtimeStatus();
    },
    dispose() {
      started = false;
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
 * Hook da exclusão: `{ status, messageId, kind, error, isOffline,
 * isConfirming, isDeleting, canConfirm, request, confirm, cancel }`.
 *
 * Depois de um erro (`windowExpired` ou `notAllowed`), `status` volta a `idle`
 * com `messageId`, `kind` e `error` da tentativa, até `cancel` ou um novo
 * `request`.
 *
 * @param {string} conversationId
 * @param {{ userId?: string }} context
 * @param {{ onDeleted?: Function, onMessageGone?: Function, onRefusal?: Function, onNotAllowed?: Function }} [callbacks]
 *   Na tela: `onDeleted` é o `applyUpdated` de `useConversationMessages`, e
 *   `onMessageGone`, o `removeMessage` dele.
 */
export default function useMessageDeletion(conversationId, context, callbacks = {}) {
  const store = useMemo(
    () => createMessageDeletionStore(conversationId, context),
    [conversationId, context],
  );
  const latest = useRef(callbacks);

  // As funções mais recentes da tela, sem recriar o estado da exclusão.
  useEffect(() => {
    latest.current = callbacks;
  });

  useEffect(() => {
    store.setCallbacks({
      onDeleted: (message) => latest.current.onDeleted?.(message),
      onMessageGone: (messageId) => latest.current.onMessageGone?.(messageId),
      onRefusal: (refusal) => latest.current.onRefusal?.(refusal),
      onNotAllowed: (messageId) => latest.current.onNotAllowed?.(messageId),
    });
    store.mount();

    return () => store.dispose();
  }, [store]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  return {
    ...state,
    isConfirming: state.status === DELETION_STATUS.CONFIRMING,
    isDeleting: state.status === DELETION_STATUS.DELETING,
    canConfirm: canConfirmDeletion(state),
    request: store.request,
    confirm: store.confirm,
    cancel: store.cancel,
  };
}
