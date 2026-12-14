import { useEffect, useMemo, useSyncExternalStore } from "react";
import { getConversation } from "@/services/chat/chat-service";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { pinMessage, unpinMessage } from "@/services/chat/saved-messages-service";
import { currentPinnedMessages, nextPinExpiryDelay } from "./saved-messages-model";
import { LOAD_STATUS } from "./useConversationMessages";

// Fixadas da conversa aberta (SPEC-034, T033; pesquisa, R3 e R5).
//
// - A lista e `canPinMessages` vêm de `getConversation` (`pinnedMessages` e
//   `viewer.canPinMessages`), buscada ao abrir e de novo ao reconectar e ao
//   voltar ao primeiro plano (`subscribeResync`). A tela que já busca a
//   conversa pode entregá-la (`conversation`), e a primeira busca não se repete.
// - `conversation.pinnedMessagesUpdated` troca a lista inteira. Uma resposta
//   de `getConversation` pedida antes do último evento é descartada, para não
//   voltar a uma lista mais velha.
// - A fixada com `expiresAt` sai do topo sozinha nessa hora, por um
//   temporizador só, sempre para o vencimento mais próximo (cenário 1.8). O
//   servidor também deixa de devolvê-la (pesquisa, R3).
// - `pin` e `unpin` chamam o serviço e aplicam o resultado; a recusa (limite
//   de 3, sem permissão) volta a quem chamou, para a tela avisar.
// - Quem não participa mais recebe `pinnedMessages` ausente: a lista fica
//   vazia e `canPinMessages`, falso.

/** Maior atraso aceito por `setTimeout` (cerca de 24,8 dias). */
const MAX_TIMER_DELAY_MS = 2 ** 31 - 1;

const DEFAULT_DEPS = Object.freeze({
  getConversation: (...args) => getConversation(...args),
  pinMessage: (...args) => pinMessage(...args),
  unpinMessage: (...args) => unpinMessage(...args),
  subscribePinnedMessages: (conversationId, listener) =>
    realtimeClient.subscribePinnedMessages(conversationId, listener),
  subscribeResync: (listener) => realtimeClient.subscribeResync(listener),
  now: () => Date.now(),
  setTimer: (callback, delay) => setTimeout(callback, delay),
  clearTimer: (timer) => clearTimeout(timer),
});

/**
 * O estado das fixadas de uma conversa, fora do React.
 *
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ initialLoad?: boolean, deps?: object }} [options] `initialLoad`
 *   falso quando a tela já busca a conversa e a entrega por `applyConversation`.
 */
export function createPinnedMessagesStore(conversationId, context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const listeners = new Set();

  let state = {
    status: LOAD_STATUS.LOADING,
    error: null,
    // `PinnedMessage[]` vigentes, na ordem do servidor (fixada mais recente primeiro).
    pinnedMessages: [],
    canPinMessages: false,
  };
  let started = false;
  // Conta as mudanças da lista; a resposta pedida antes de uma mudança é descartada.
  let version = 0;
  let fetching = false;
  let timer = null;
  let unsubscribers = [];

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  // --- Vencimento -------------------------------------------------------------

  function cancelTimer() {
    if (timer !== null) deps.clearTimer(timer);
    timer = null;
  }

  function scheduleExpiry() {
    cancelTimer();
    if (!started) return;

    const delay = nextPinExpiryDelay(state.pinnedMessages, deps.now());
    if (delay === null) return;

    timer = deps.setTimer(() => {
      timer = null;
      applyList(state.pinnedMessages);
    }, Math.min(delay, MAX_TIMER_DELAY_MS));
  }

  /** Troca a lista, sem as vencidas, e agenda o próximo vencimento. */
  function applyList(pinnedMessages, changes = {}) {
    setState({ ...changes, pinnedMessages: currentPinnedMessages(pinnedMessages, deps.now()) });
    scheduleExpiry();
  }

  // --- Conversa ----------------------------------------------------------------

  /** Aplica `pinnedMessages` e `viewer.canPinMessages` de uma `Conversation`. */
  function applyConversation(conversation) {
    if (!started || !conversation || conversation.id !== conversationId) return;

    applyList(conversation.pinnedMessages ?? [], {
      status: LOAD_STATUS.READY,
      error: null,
      canPinMessages: Boolean(conversation.viewer?.canPinMessages),
    });
  }

  function load() {
    if (fetching) return;

    fetching = true;
    const requested = version;
    deps.getConversation(conversationId, context).then(
      (conversation) => {
        fetching = false;
        if (!started) return;
        // Um evento ou uma ação mudou a lista durante a busca: ela é mais nova.
        if (requested !== version) {
          setState({
            status: LOAD_STATUS.READY,
            error: null,
            canPinMessages: Boolean(conversation?.viewer?.canPinMessages),
          });
          return;
        }
        applyConversation(conversation);
      },
      (error) => {
        fetching = false;
        if (!started) return;
        // Com a lista já carregada, a falha da recarga não a apaga.
        if (state.status !== LOAD_STATUS.READY) setState({ status: LOAD_STATUS.ERROR, error });
      },
    );
  }

  function handleEvent(pinnedMessages) {
    if (!started) return;

    version += 1;
    applyList(pinnedMessages, { status: LOAD_STATUS.READY, error: null });
  }

  // --- Ações -------------------------------------------------------------------

  /** Fixa (ou troca o tempo) e aplica a lista devolvida. Rejeita com o erro do serviço. */
  async function pin(messageId, duration) {
    const result = await deps.pinMessage(conversationId, messageId, { duration }, context);
    if (started && Array.isArray(result?.items)) {
      version += 1;
      applyList(result.items);
    }

    return result;
  }

  /** Desafixa e tira da lista. Rejeita com o erro do serviço. */
  async function unpin(messageId) {
    await deps.unpinMessage(conversationId, messageId, context);
    if (started) {
      version += 1;
      applyList(state.pinnedMessages.filter((item) => item.message?.id !== messageId));
    }
  }

  // --- Ciclo de vida -------------------------------------------------------------

  function start() {
    if (started) return;

    started = true;
    unsubscribers = [
      deps.subscribePinnedMessages(conversationId, handleEvent),
      deps.subscribeResync(load),
    ];
    if (options.initialLoad !== false) load();
  }

  function dispose() {
    started = false;
    cancelTimer();
    for (const unsubscribe of unsubscribers) unsubscribe();
    unsubscribers = [];
  }

  return {
    start,
    dispose,
    load,
    applyConversation,
    pin,
    unpin,
    getSnapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Hook das fixadas da conversa aberta: `{ status, error, pinnedMessages,
 * canPinMessages, isLoading, pin, unpin, reload }`.
 *
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ conversation?: object }} [options] com a chave `conversation`,
 *   mesmo `undefined` enquanto carrega, a tela é quem busca a conversa com
 *   `getConversation`, e cada resposta dela é aplicada; sem a chave, o hook
 *   busca sozinho.
 */
export default function usePinnedMessages(conversationId, context, options = {}) {
  const { conversation } = options;
  const external = Object.prototype.hasOwnProperty.call(options, "conversation");
  const store = useMemo(
    () => createPinnedMessagesStore(conversationId, context, { initialLoad: !external }),
    [conversationId, context, external],
  );

  useEffect(() => {
    store.start();

    return () => store.dispose();
  }, [store]);

  // A conversa da tela chega depois do início, e de novo a cada foco.
  useEffect(() => {
    if (conversation) store.applyConversation(conversation);
  }, [store, conversation]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  return {
    ...state,
    isLoading: state.status === LOAD_STATUS.LOADING,
    pin: store.pin,
    unpin: store.unpin,
    reload: store.load,
  };
}
