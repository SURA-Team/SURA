import * as Crypto from "expo-crypto";
import { useEffect, useMemo, useSyncExternalStore } from "react";
import {
  listConversationMessages,
  markConversationRead,
  REALTIME_EVENT,
  sendMessage,
} from "@/services/chat/chat-service";
import { REALTIME_STATUS, realtimeClient } from "@/services/chat/realtime/realtime-client";
import {
  hasRecentInteraction,
  markUserInteraction,
  subscribeUserInteraction,
} from "@/services/chat/realtime/user-activity";
import {
  contiguousSeqOf,
  insertBySeq,
  isConnectionFailure,
  isMessageRefusal,
  isSendableText,
  lastSeqOf,
  MESSAGE_STATUS,
  sendFailureOf,
} from "./message-model";
import { markArrivedByRealtime } from "./realtime-arrivals";
import { removeMessageById, replaceKnownMessages, replaceMessageById } from "./message-change-model";
import { applyReceiptItems, keepDeliveryStatus } from "./receipt-model";

// Mensagens da conversa aberta (SPEC-024, T044, T055 e T063; pesquisa, R5, R6
// e R9).
//
// - Carrega as mais recentes (`listConversationMessages`) e acrescenta as que
//   chegam por `message.created`, na posição do `seq`, sem repetir o `id`. O
//   evento do próprio envio é casado pelo `clientMessageId`.
// - Marca a leitura (`markConversationRead`) com a última mensagem visível ao
//   abrir a conversa e, para as que chegam, só se houve interação dentro de
//   `sessionInactivityTimeout`; senão, na próxima interação.
// - Recupera pelo REST, com `afterSeq`, o que a conexão não entregou: na lacuna
//   do `seq` (com interação; senão, na próxima), ao reconectar e ao voltar ao
//   primeiro plano (ADR-043, item 7).
// - Envia com o `clientMessageId` gerado pelo `expo-crypto`. A mensagem fica
//   "enviando" até a resposta; se falhar com conexão, "não enviada", com
//   "Tentar novamente" pelo mesmo `clientMessageId` (CHAT 24.07).
// - Sem conexão, a mensagem fica "esperando a internet" (CHAT 24.09) e é
//   enviada sozinha quando a conexão em tempo real volta, uma por vez, na ordem
//   em que foi escrita, com o mesmo `clientMessageId`; ao fim, `flushed` traz
//   quantas foram enviadas, para o aviso do CHAT 24.10 (FR-010; DEC-111, que
//   substitui a DEC-050 q1; pesquisa, R15). O envio sozinho só acontece com
//   interação dentro de `sessionInactivityTimeout`; senão, na próxima (ADR-043,
//   item 4). Uma recusa do servidor (4xx) marca só aquela mensagem; falha de
//   rede, do servidor ou da renovação da sessão marca aquela e as seguintes.
//   A fila fica só na memória, com o aplicativo aberto (DEC-017 q4).
// - A recusa 404 (não participa mais) e a 403 ou 409 (não pode escrever) ficam
//   em `refusal`, para a tela trocar o campo de escrever pelo aviso (T055).
// - SPEC-031 (T021; pesquisa, R6): `message.updated` troca a mensagem pelo
//   `id`; ao reconectar e ao voltar ao primeiro plano, a página mais recente é
//   buscada de novo e troca as mensagens já mostradas (`refreshLatest`).
// - SPEC-025 (T033): `receipt.updated` troca o `deliveryStatus` das mensagens
//   próprias, sem buscar no servidor. A página mais recente buscada de novo ao
//   reconectar e ao voltar ao primeiro plano (`refreshLatest`) traz os status
//   que mudaram sem conexão (decisão D8).

/** `linkPreviewId` da mensagem ainda não confirmada, quando há (SPEC-032). */
function linkPreviewOf(entry) {
  return entry.linkPreviewId ? { linkPreviewId: entry.linkPreviewId } : {};
}

export const LOAD_STATUS = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
});

const DEFAULT_DEPS = Object.freeze({
  listMessages: (...args) => listConversationMessages(...args),
  sendMessage: (...args) => sendMessage(...args),
  markRead: (...args) => markConversationRead(...args),
  randomUUID: () => Crypto.randomUUID(),
  hasRecentInteraction: () => hasRecentInteraction(),
  markInteraction: () => markUserInteraction(),
  subscribeInteraction: (listener) => subscribeUserInteraction(listener),
  subscribeEvents: (listener) => realtimeClient.subscribeEvents(listener),
  subscribeResync: (listener) => realtimeClient.subscribeResync(listener),
  subscribeRealtimeStatus: (listener) => realtimeClient.subscribeStatus(listener),
  getRealtimeSnapshot: () => realtimeClient.getSnapshot(),
  subscribeMessageUpdated: (listener) => realtimeClient.subscribeMessageUpdated(listener),
  subscribeReceiptUpdated: (listener) => realtimeClient.subscribeReceiptUpdated(listener),
});

/**
 * O estado das mensagens de uma conversa, fora do React, para a lógica
 * assíncrona não depender da renderização. `onRefusal` é chamado na recusa
 * 403, 404 ou 409 do envio, para a tela buscar a conversa de novo.
 */
export function createConversationMessagesStore(conversationId, context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const viewerId = context?.userId;
  const listeners = new Set();

  let state = {
    status: LOAD_STATUS.LOADING,
    error: null,
    // Confirmadas pelo servidor, em ordem crescente de `seq`.
    messages: [],
    // Ainda não confirmadas: `{ clientMessageId, body, createdAt, status, canRetry }`.
    pending: [],
    refusal: null,
    // `clientMessageId` das mensagens enviadas daqui com a prévia do link
    // indisponível, para a nota abaixo do balão (SPEC-032, CHAT 32.08). Só na
    // memória, com a conversa aberta (DEC-017 q4).
    linkPreviewUnavailable: [],
    // Último envio sozinho das que esperavam a internet: `{ count, at }`.
    flushed: null,
    isFlushing: false,
  };
  let started = false;
  // Invalida as respostas de cargas anteriores.
  let generation = 0;
  // Até onde a conversa está completa, sem lacuna.
  let syncedSeq = 0;
  // Eventos que chegaram durante a carga.
  let buffered = [];
  let lastReadSent = 0;
  let deferredRead = false;
  let deferredGap = false;
  let fetching = null;
  let fetchAgain = false;
  let flushing = false;
  let flushAgain = false;
  let deferredFlush = false;
  let wasRealtimeOpen = false;
  let unsubscribers = [];
  // `message.updated` que chegou durante a carga (SPEC-031).
  let bufferedUpdates = [];
  // `receipt.updated` que chegou durante a carga (SPEC-025).
  let bufferedReceipts = [];

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  function updatePending(clientMessageId, changes) {
    setState({
      pending: state.pending.map((item) =>
        item.clientMessageId === clientMessageId ? { ...item, ...changes } : item,
      ),
    });
  }

  // --- Leitura --------------------------------------------------------------

  function markReadNow() {
    const last = lastSeqOf(state.messages);
    if (last <= lastReadSent) return;

    const previous = lastReadSent;
    lastReadSent = last;
    deps.markRead(conversationId, { lastReadSeq: last }, context).catch(() => {
      // Fica para a próxima mensagem ou abertura.
      if (lastReadSent === last) lastReadSent = previous;
    });
  }

  function requestMarkRead() {
    if (deps.hasRecentInteraction()) markReadNow();
    else deferredRead = true;
  }

  // --- Carga e recuperação -------------------------------------------------------

  function load() {
    generation += 1;
    const current = generation;
    buffered = [];
    bufferedUpdates = [];
    bufferedReceipts = [];
    deferredGap = false;
    setState({ status: LOAD_STATUS.LOADING, error: null });

    deps.listMessages(conversationId, {}, context).then(
      (page) => {
        if (!started || current !== generation) return;

        const items = [...(page?.items ?? [])].sort((a, b) => a.seq - b.seq);
        const events = buffered;
        buffered = [];
        syncedSeq = lastSeqOf(items);
        setState({
          status: LOAD_STATUS.READY,
          error: null,
          messages: items,
          pending: withoutConfirmed(state.pending, items),
        });
        for (const message of events) applyIncoming(message);
        const updates = bufferedUpdates;
        bufferedUpdates = [];
        for (const message of updates) applyUpdated(message);
        const receipts = bufferedReceipts;
        bufferedReceipts = [];
        for (const receipt of receipts) applyReceipt(receipt);
        // Abrir a conversa é uma interação: a marca vai na hora.
        markReadNow();
      },
      (error) => {
        if (!started || current !== generation) return;
        setState({ status: LOAD_STATUS.ERROR, error });
      },
    );
  }

  function withoutConfirmed(pending, messages) {
    const confirmed = new Set(messages.map((item) => item.clientMessageId).filter(Boolean));

    return confirmed.size === 0
      ? pending
      : pending.filter((item) => !confirmed.has(item.clientMessageId));
  }

  /** Busca o que veio depois de `syncedSeq`, página a página. */
  function fetchAfter() {
    if (state.status !== LOAD_STATUS.READY) return Promise.resolve();
    if (fetching) {
      fetchAgain = true;
      return fetching;
    }

    const current = generation;
    fetching = (async () => {
      let added = false;

      try {
        let hasMore = true;
        while (hasMore) {
          const page = await deps.listMessages(conversationId, { afterSeq: syncedSeq }, context);
          if (!started || current !== generation) return;

          const items = [...(page?.items ?? [])].sort((a, b) => a.seq - b.seq);
          let messages = state.messages;
          for (const item of items) {
            if (!messages.some((message) => message.id === item.id) && item.author?.id !== viewerId) {
              added = true;
            }
            messages = insertBySeq(messages, item);
          }
          syncedSeq = contiguousSeqOf(messages, Math.max(syncedSeq, lastSeqOf(items)));
          setState({ messages, pending: withoutConfirmed(state.pending, items) });
          hasMore = Boolean(page?.hasMore) && items.length > 0;
        }
      } catch {
        // A próxima lacuna, reconexão ou volta ao primeiro plano tenta de novo.
      } finally {
        fetching = null;
      }

      if (added) markReadNow();
      if (fetchAgain) {
        fetchAgain = false;
        await fetchAfter();
      }
    })();

    return fetching;
  }

  function requestGapFetch() {
    if (deps.hasRecentInteraction()) fetchAfter();
    else deferredGap = true;
  }

  /** Mensagem confirmada: do evento, da resposta do envio ou de um aparelho do autor. */
  function applyIncoming(message) {
    if (!message || message.conversationId !== conversationId) return;
    if (state.status !== LOAD_STATUS.READY) {
      buffered.push(message);
      return;
    }

    const pending = message.clientMessageId
      ? state.pending.filter((item) => item.clientMessageId !== message.clientMessageId)
      : state.pending;
    if (state.messages.some((item) => item.id === message.id)) {
      if (pending !== state.pending) setState({ pending });
      return;
    }

    const messages = insertBySeq(state.messages, message);
    const hasGap = message.seq > syncedSeq + 1;
    if (!hasGap) syncedSeq = contiguousSeqOf(messages, syncedSeq);
    setState({ messages, pending });

    if (hasGap) requestGapFetch();
    if (message.author?.id !== viewerId) requestMarkRead();
  }

  function handleEvent(event) {
    if (event?.type !== REALTIME_EVENT.MESSAGE_CREATED) return;
    // SPEC-032, N10: a imagem da prévia desta mensagem espera interação.
    markArrivedByRealtime(event.data?.message);
    applyIncoming(event.data?.message);
  }

  function handleResync() {
    if (state.status === LOAD_STATUS.READY) fetchAfter();
    else if (state.status === LOAD_STATUS.ERROR) load();
    requestFlush();
  }

  /** A conexão em tempo real abriu: as mensagens que esperavam seguem. */
  function handleRealtimeStatus() {
    const isOpen = isRealtimeOpen();
    if (isOpen && !wasRealtimeOpen) requestFlush();
    wasRealtimeOpen = isOpen;
  }

  function handleInteraction() {
    if (deferredFlush) {
      deferredFlush = false;
      if (isRealtimeOpen()) flushWaiting();
    }
    if (deferredGap) {
      deferredGap = false;
      fetchAfter();
    }
    if (deferredRead) {
      deferredRead = false;
      markReadNow();
    }
  }

  // --- Envio ------------------------------------------------------------------

  function isRealtimeOpen() {
    return deps.getRealtimeSnapshot()?.status === REALTIME_STATUS.OPEN;
  }

  function markFailed(clientMessageId, error) {
    const { canRetry, refusal } = sendFailureOf(error);
    updatePending(clientMessageId, { status: MESSAGE_STATUS.FAILED, canRetry });
    if (refusal) {
      setState({ refusal });
      options.onRefusal?.(refusal);
    }
  }

  function deliver(clientMessageId) {
    const entry = state.pending.find((item) => item.clientMessageId === clientMessageId);
    if (!entry) return;

    deps.sendMessage(conversationId, { clientMessageId, body: entry.body, ...linkPreviewOf(entry) }, context).then(
      (message) => {
        if (started) applyIncoming(message);
      },
      (error) => {
        if (!started) return;

        // A requisição não chegou e a conexão está fora: espera a internet.
        if (isConnectionFailure(error) && !isRealtimeOpen()) {
          updatePending(clientMessageId, { status: MESSAGE_STATUS.WAITING, canRetry: false });
          return;
        }
        markFailed(clientMessageId, error);
      },
    );
  }

  function requestFlush() {
    if (!state.pending.some((item) => item.status === MESSAGE_STATUS.WAITING)) return;
    if (deps.hasRecentInteraction()) flushWaiting();
    else deferredFlush = true;
  }

  /** Envia, uma por vez e na ordem, as mensagens que esperavam a internet. */
  async function flushWaiting() {
    if (flushing) {
      flushAgain = true;
      return;
    }

    flushing = true;
    setState({ isFlushing: true });
    let sent = 0;
    try {
      for (;;) {
        const next = state.pending.find((item) => item.status === MESSAGE_STATUS.WAITING);
        if (!next || !started) break;

        const { clientMessageId } = next;
        updatePending(clientMessageId, { status: MESSAGE_STATUS.SENDING });
        try {
          const message = await deps.sendMessage(
            conversationId,
            { clientMessageId, body: next.body, ...linkPreviewOf(next) },
            context,
          );
          if (!started) return;
          applyIncoming(message);
          sent += 1;
        } catch (error) {
          if (!started) return;

          markFailed(clientMessageId, error);
          if (!isMessageRefusal(error)) {
            // Rede, servidor ou sessão: as seguintes também não iriam.
            setState({
              pending: state.pending.map((item) =>
                item.status === MESSAGE_STATUS.WAITING
                  ? { ...item, status: MESSAGE_STATUS.FAILED, canRetry: true }
                  : item,
              ),
            });
            break;
          }
        }
      }
    } finally {
      flushing = false;
    }

    setState(sent > 0 ? { isFlushing: false, flushed: { count: sent, at: Date.now() } } : { isFlushing: false });
    if (flushAgain) {
      flushAgain = false;
      requestFlush();
    }
  }

  /**
   * Envia o texto. Devolve `false` quando ele não pode ser enviado.
   * `linkPreviewId` (SPEC-032) vai só quando o campo de escrever tem a prévia
   * pronta e não removida; a repetição leva o mesmo. `linkPreviewUnavailable`
   * marca a mensagem para a nota "Sem prévia" (CHAT 32.08).
   */
  function send(body, { linkPreviewId, linkPreviewUnavailable = false } = {}) {
    if (!isSendableText(body) || state.refusal) return false;

    deps.markInteraction();
    const clientMessageId = deps.randomUUID();
    // Sem conexão, nem tenta: a mensagem espera a internet (CHAT 24.09).
    const offline = Boolean(deps.getRealtimeSnapshot()?.isOffline);
    setState({
      pending: [
        ...state.pending,
        {
          clientMessageId,
          body,
          createdAt: new Date().toISOString(),
          status: offline ? MESSAGE_STATUS.WAITING : MESSAGE_STATUS.SENDING,
          canRetry: false,
          ...(linkPreviewId ? { linkPreviewId } : {}),
        },
      ],
      ...(linkPreviewUnavailable && !linkPreviewId
        ? { linkPreviewUnavailable: [...state.linkPreviewUnavailable, clientMessageId] }
        : {}),
    });
    if (!offline) deliver(clientMessageId);

    return true;
  }

  /** "Tentar novamente": o mesmo `clientMessageId`, e o servidor grava uma vez só. */
  function retry(clientMessageId) {
    const entry = state.pending.find((item) => item.clientMessageId === clientMessageId);
    if (!entry || entry.status !== MESSAGE_STATUS.FAILED || !entry.canRetry || state.refusal) return;

    deps.markInteraction();
    updatePending(clientMessageId, { status: MESSAGE_STATUS.SENDING, canRetry: false });
    deliver(clientMessageId);
  }

  // --- Edição e exclusão (SPEC-031, T021) -------------------------------------------

  /** `message.updated`: troca a mensagem pelo `id`, sem buscar no servidor. */
  function applyUpdated(message) {
    if (message?.conversationId !== conversationId) return;
    if (state.status !== LOAD_STATUS.READY) {
      bufferedUpdates.push(message);
      return;
    }

    // SPEC-025: o evento não traz `deliveryStatus`; fica o que a tela tinha.
    const messages = replaceMessageById(state.messages, keepDeliveryStatus(state.messages, message));
    if (messages !== state.messages) setState({ messages });
  }

  /** `receipt.updated` (SPEC-025): o status novo das mensagens próprias, pelo `id`. */
  function applyReceipt(receipt) {
    if (receipt?.conversationId !== conversationId) return;
    if (state.status !== LOAD_STATUS.READY) {
      bufferedReceipts.push(receipt);
      return;
    }

    const messages = applyReceiptItems(state.messages, receipt.items);
    if (messages !== state.messages) setState({ messages });
  }

  /** A exclusão respondeu 404 `MESSAGE_NOT_FOUND`: tira a mensagem (pesquisa, R10). */
  function removeMessage(messageId) {
    const messages = removeMessageById(state.messages, messageId);
    if (messages !== state.messages) setState({ messages });
  }

  /**
   * Busca de novo a página mais recente e troca as mensagens já mostradas: a
   * edição e a exclusão não mudam o `seq`, então a recuperação por `afterSeq`
   * não as traz (pesquisa, R6; N9).
   */
  function refreshLatest() {
    if (!started || state.status !== LOAD_STATUS.READY) return Promise.resolve();

    const current = generation;

    return deps.listMessages(conversationId, {}, context).then(
      (page) => {
        if (!started || current !== generation) return;

        const messages = replaceKnownMessages(state.messages, page?.items);
        if (messages !== state.messages) setState({ messages });
      },
      () => {
        // A próxima reconexão ou volta ao primeiro plano tenta de novo.
      },
    );
  }

  // --- Ciclo de vida -------------------------------------------------------------

  function start() {
    if (started) return;

    started = true;
    wasRealtimeOpen = isRealtimeOpen();
    unsubscribers = [
      deps.subscribeEvents(handleEvent),
      deps.subscribeResync(handleResync),
      deps.subscribeInteraction(handleInteraction),
      deps.subscribeRealtimeStatus(handleRealtimeStatus),
      deps.subscribeMessageUpdated(applyUpdated),
      deps.subscribeReceiptUpdated(applyReceipt),
    ];
    load();
  }

  function dispose() {
    started = false;
    generation += 1;
    for (const unsubscribe of unsubscribers) unsubscribe();
    unsubscribers = [];
  }

  return {
    start,
    dispose,
    load,
    send,
    retry,
    hideFlushed: () => setState({ flushed: null }),
    refreshLatest,
    // SPEC-031 (T042): a mensagem salva pela edição entra sem esperar o evento.
    applyUpdated,
    // SPEC-031 (T060): para a exclusão (`useMessageDeletion`).
    removeMessage,
    getSnapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Hook da conversa aberta: `{ status, error, messages, pending, refusal,
 * linkPreviewUnavailable, flushed, isFlushing, isLoading, isWaiting, send, retry, reload, hideFlushed }`.
 *
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ onRefusal?: (refusal: string) => void }} [options] `onRefusal`
 *   precisa ser estável (`useCallback`).
 */
export default function useConversationMessages(conversationId, context, { onRefusal } = {}) {
  const store = useMemo(
    () => createConversationMessagesStore(conversationId, context, { onRefusal }),
    [conversationId, context, onRefusal],
  );

  useEffect(() => {
    store.start();

    return () => store.dispose();
  }, [store]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  // SPEC-031 (T021): edições e exclusões perdidas sem conexão, ao reconectar e
  // ao voltar ao primeiro plano.
  useEffect(() => realtimeClient.subscribeResync(store.refreshLatest), [store]);

  return {
    ...state,
    isLoading: state.status === LOAD_STATUS.LOADING,
    // Há mensagens esperando a internet ou sendo enviadas sozinhas.
    isWaiting: state.pending.some((item) => item.status === MESSAGE_STATUS.WAITING),
    send: store.send,
    retry: store.retry,
    reload: store.load,
    hideFlushed: store.hideFlushed,
    // SPEC-031 (T042): para o modo de edição (`useMessageEditDraft`).
    applyUpdated: store.applyUpdated,
    refreshLatest: store.refreshLatest,
    // SPEC-031 (T060): para a exclusão (`useMessageDeletion`).
    removeMessage: store.removeMessage,
  };
}
