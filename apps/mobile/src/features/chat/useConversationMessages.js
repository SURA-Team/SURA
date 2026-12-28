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
import { isThreadReply, refreshQuotesOf } from "./reply-model";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";
import { removeMessageById, replaceKnownMessages, replaceMessageById } from "./message-change-model";
import { applyReceiptItems, keepDeliveryStatus } from "./receipt-model";
import { keepViewerMarks } from "./saved-messages-model";
import { sendFile } from "@/services/files/files-service";
import { uploadAttachments } from "./useAttachmentUpload";
import { applyReactionsEvent, keepReactions } from "./reaction-model";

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
//
// SPEC-026 (T027; pesquisa, R6): a conversa é uma janela (`messages`,
// `hasMoreBefore`, `hasMoreAfter`).
// - Abre pelas mais recentes ou, com `openAt.aroundSeq`, em volta da primeira
//   não lida; `loadBefore` e `loadAfter` trazem o trecho de cada lado, um por
//   vez, e nada pedem sem conexão (DEC-017 q4; CHAT 26.12).
// - Com a janela longe do fim (`hasMoreAfter`), a mensagem nova não entra:
//   só conta em `newCount`; no fim, com a pessoa rolada para cima
//   (`setFollowing(false)`), entra e também conta (CHAT 26.05). `goToEnd`
//   recarrega as mais recentes quando a janela está longe do fim.
// - A recuperação de lacuna da SPEC-024 só roda com a janela no fim.
//
// SPEC-026 (T046, só a lógica): quem não participa mais (`viewer.leftAt`) lê
// a conversa só para leitura: `readOnly` verdadeiro não marca a leitura
// (`markConversationRead` é só de quem participa e daria 404) nem envia.
// `readOnly` nulo, enquanto a conversa não chegou, segura a marca até
// `setReadOnly(false)`.

/**
 * O corpo do envio da mensagem ainda não confirmada: o texto, com
 * `linkPreviewId` (SPEC-032) e `mentions` (SPEC-030) quando há, ou a
 * figurinha (`stickerId`, SPEC-030, T061), sem texto.
 */
export function sendInputOf(entry) {
  // SPEC-029: o anexo vai pelos `fileId` já enviados ao armazenamento.
  if (entry.attachments) {
    return {
      clientMessageId: entry.clientMessageId,
      kind: entry.kind,
      attachments: entry.attachments.map((item) => ({
        fileId: item.fileId,
        ...(Number.isInteger(item.durationSeconds) ? { durationSeconds: item.durationSeconds } : {}),
      })),
      ...(entry.body ? { body: entry.body } : {}),
      ...(entry.replyTo?.messageId ? { replyToMessageId: entry.replyTo.messageId } : {}),
    };
  }
  if (entry.sticker?.id) {
    return {
      clientMessageId: entry.clientMessageId,
      kind: MESSAGE_KIND.STICKER,
      stickerId: entry.sticker.id,
      ...(entry.replyTo?.messageId ? { replyToMessageId: entry.replyTo.messageId } : {}),
    };
  }

  return { clientMessageId: entry.clientMessageId, body: entry.body, ...linkPreviewOf(entry) };
}

/** Os anexos escolhidos, no formato da mensagem ainda não confirmada (SPEC-029). */
export function pendingAttachmentsOf(items) {
  return items.map((item) => ({
    localUri: item.uri,
    uri: item.uri,
    name: item.name,
    contentType: item.contentType,
    sizeBytes: item.sizeBytes,
    ...(Number.isInteger(item.durationSeconds) ? { durationSeconds: item.durationSeconds } : {}),
    sentBytes: 0,
    totalBytes: item.sizeBytes ?? 0,
    fileId: null,
    pendingUpload: null,
  }));
}

/**
 * `linkPreviewId` (SPEC-032) e `mentions` (SPEC-030) da mensagem ainda não
 * confirmada, quando há.
 */
function linkPreviewOf(entry) {
  return {
    ...(entry.linkPreviewId ? { linkPreviewId: entry.linkPreviewId } : {}),
    ...(entry.mentions?.length ? { mentions: entry.mentions } : {}),
    // SPEC-030 (R4): a citação vai pelo `id`; o servidor monta o `replyTo`.
    ...(entry.replyTo?.messageId ? { replyToMessageId: entry.replyTo.messageId } : {}),
  };
}

export const LOAD_STATUS = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
});

/** Situação da carga de um trecho antes ou depois da janela (SPEC-026). */
export const PAGE_STATUS = Object.freeze({
  IDLE: "idle",
  LOADING: "loading",
  ERROR: "error",
});

const DEFAULT_DEPS = Object.freeze({
  listMessages: (...args) => listConversationMessages(...args),
  sendMessage: (...args) => sendMessage(...args),
  // SPEC-029: o envio de cada arquivo ao armazenamento (`sendFile`, SPEC-001).
  uploadFile: (...args) => sendFile(...args),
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
  // SPEC-030: os testes antigos trocam o cliente em tempo real sem esta assinatura.
  subscribeReactionsUpdated: (listener) =>
    realtimeClient.subscribeReactionsUpdated?.(listener) ?? (() => {}),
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
    // Janela (SPEC-026): há mensagem visível antes da primeira e depois da última.
    hasMoreBefore: false,
    hasMoreAfter: false,
    // Carga do trecho anterior (CHAT 26.03 e 26.13) e do seguinte.
    olderStatus: PAGE_STATUS.IDLE,
    olderError: null,
    newerStatus: PAGE_STATUS.IDLE,
    newerError: null,
    // Mensagens novas de outras pessoas fora da vista (CHAT 26.05).
    newCount: 0,
    // Salto até uma mensagem (SPEC-034): `{ seq, found }`, com `found` falso
    // quando ela não veio na janela (fora do que a pessoa vê; SPEC-026, R2).
    target: null,
  };
  // Mensagem procurada no salto (SPEC-034, T036 e T051), ou `null`.
  let targetSeq = options.openAt?.targetSeq ?? null;
  // Por onde a conversa abre; depois de `goToEnd`, pelas mais recentes.
  let opening = options.openAt?.aroundSeq ? { aroundSeq: options.openAt.aroundSeq } : {};
  if (targetSeq) opening = { aroundSeq: targetSeq };
  // A pessoa está vendo o fim da lista (a tela informa por `setFollowing`).
  let following = true;
  // Mensagens já contadas em `newCount`, para o evento repetido não contar duas vezes.
  let counted = new Set();
  let started = false;
  // Invalida as respostas de cargas anteriores.
  let generation = 0;
  // Até onde a conversa está completa, sem lacuna.
  let syncedSeq = 0;
  // Eventos que chegaram durante a carga.
  let buffered = [];
  // Mensagem que ficou fora da janela durante a carga do trecho seguinte.
  let missedDuringNewer = false;
  let lastReadSent = 0;
  // Só leitura (SPEC-026): `true`, `false` ou `null` (ainda não se sabe).
  let readOnly = options.readOnly === undefined ? false : options.readOnly;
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
    if (readOnly !== false) return;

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

  function isOffline() {
    return Boolean(deps.getRealtimeSnapshot()?.isOffline);
  }

  function load() {
    generation += 1;
    const current = generation;
    buffered = [];
    bufferedUpdates = [];
    bufferedReceipts = [];
    deferredGap = false;
    missedDuringNewer = false;
    counted = new Set();
    setState({
      status: LOAD_STATUS.LOADING,
      error: null,
      olderStatus: PAGE_STATUS.IDLE,
      olderError: null,
      newerStatus: PAGE_STATUS.IDLE,
      newerError: null,
      newCount: 0,
    });

    deps.listMessages(conversationId, { ...opening }, context).then(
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
          hasMoreBefore: Boolean(page?.hasMoreBefore ?? page?.hasMore),
          hasMoreAfter: Boolean(page?.hasMoreAfter),
          target: targetSeq ? { seq: targetSeq, found: items.some((item) => item.seq === targetSeq) } : null,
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

  /** Busca o que veio depois de `syncedSeq`, página a página, só com a janela no fim. */
  function fetchAfter() {
    if (state.status !== LOAD_STATUS.READY || state.hasMoreAfter) return Promise.resolve();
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
          let unseen = 0;
          for (const item of items) {
            if (!messages.some((message) => message.id === item.id) && item.author?.id !== viewerId) {
              added = true;
              if (countAsNew(item)) unseen += 1;
            }
            messages = insertBySeq(messages, item);
          }
          syncedSeq = contiguousSeqOf(messages, Math.max(syncedSeq, lastSeqOf(items)));
          setState({
            messages,
            pending: withoutConfirmed(state.pending, items),
            ...(unseen > 0 ? { newCount: state.newCount + unseen } : {}),
          });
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

  /** Conta a mensagem de outra pessoa que chega fora da vista (CHAT 26.05). */
  function countAsNew(message) {
    if (following && !state.hasMoreAfter) return false;
    if (counted.has(message.id)) return false;

    counted.add(message.id);
    return true;
  }

  // --- Janela (SPEC-026) -------------------------------------------------------

  /**
   * Carrega um trecho de um lado da janela: `side` é `"older"` (`beforeSeq` =
   * primeiro `seq` carregado) ou `"newer"` (`afterSeq` = último). Um por vez,
   * e nada sem conexão: fica só o que já está na tela (CHAT 26.12).
   */
  function loadSide(side) {
    const older = side === "older";
    const statusKey = older ? "olderStatus" : "newerStatus";
    const errorKey = older ? "olderError" : "newerError";

    if (state.status !== LOAD_STATUS.READY || state.messages.length === 0) return;
    if (!(older ? state.hasMoreBefore : state.hasMoreAfter)) return;
    if (state[statusKey] === PAGE_STATUS.LOADING || isOffline()) return;

    const current = generation;
    const params = older
      ? { beforeSeq: state.messages[0].seq }
      : { afterSeq: lastSeqOf(state.messages) };
    setState({ [statusKey]: PAGE_STATUS.LOADING, [errorKey]: null });
    if (!older) missedDuringNewer = false;

    deps.listMessages(conversationId, params, context).then(
      (page) => {
        if (!started || current !== generation) return;

        let messages = state.messages;
        for (const item of page?.items ?? []) messages = insertBySeq(messages, item);
        const changes = { messages, [statusKey]: PAGE_STATUS.IDLE, [errorKey]: null };
        if (older) {
          changes.hasMoreBefore = Boolean(page?.hasMoreBefore ?? page?.hasMore);
        } else {
          changes.hasMoreAfter = Boolean(page?.hasMoreAfter ?? page?.hasMore);
          changes.pending = withoutConfirmed(state.pending, page?.items ?? []);
          // A janela chegou ao fim: a recuperação de lacuna volta a valer daqui.
          if (!changes.hasMoreAfter) syncedSeq = lastSeqOf(messages);
        }
        setState(changes);
        if (!older) requestMarkRead();
        // O que chegou durante a carga pode ter sido gravado depois da leitura
        // do servidor: com a janela no fim, busca o que falta.
        if (!older && !changes.hasMoreAfter && missedDuringNewer) {
          missedDuringNewer = false;
          fetchAfter();
        }
      },
      (error) => {
        if (!started || current !== generation) return;
        setState({ [statusKey]: PAGE_STATUS.ERROR, [errorKey]: error });
      },
    );
  }

  /**
   * A tela informa se a conversa é só para leitura (SPEC-026, T046). Ao saber
   * que a pessoa participa, a marca de leitura segurada vai na hora.
   */
  function setReadOnly(value) {
    const next = value === undefined ? false : value;
    if (next === readOnly) return;

    readOnly = next;
    if (readOnly === false && state.status === LOAD_STATUS.READY) markReadNow();
  }

  /** A tela informa se a pessoa está vendo o fim da lista. */
  function setFollowing(isAtEnd) {
    following = Boolean(isAtEnd);
    if (following && !state.hasMoreAfter && state.newCount > 0) setState({ newCount: 0 });
  }

  /**
   * Ida ao fim (CHAT 26.05): com a janela longe do fim, descarta a janela e
   * recarrega as mais recentes; no fim, só zera a contagem.
   */
  function goToEnd() {
    opening = {};
    targetSeq = null;
    following = true;
    if (state.hasMoreAfter || state.status === LOAD_STATUS.ERROR) load();
    else if (state.newCount > 0 || state.target) setState({ newCount: 0, target: null });
  }

  /**
   * Salto até a mensagem de `seq` (SPEC-034, T036 e T051; cenários 1.4 e
   * 2.3): descarta a janela e carrega em volta dela (`aroundSeq` da SPEC-026).
   * `target.found` diz se ela veio.
   */
  function goToMessage(seq) {
    if (!Number.isInteger(seq) || seq < 1) return;

    targetSeq = seq;
    opening = { aroundSeq: seq };
    following = false;
    load();
  }

  function requestGapFetch() {
    if (deps.hasRecentInteraction()) fetchAfter();
    else deferredGap = true;
  }

  /** Mensagem confirmada: do evento, da resposta do envio ou de um aparelho do autor. */
  function applyIncoming(message) {
    if (!message || message.conversationId !== conversationId) return;
    // SPEC-030 (N6): a resposta em thread fica no armazém da thread.
    if (isThreadReply(message)) return;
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

    // Janela longe do fim: a mensagem não entra, para não deixar buraco no
    // meio; a de outra pessoa conta como nova (CHAT 26.05).
    if (state.hasMoreAfter) {
      if (state.newerStatus === PAGE_STATUS.LOADING) missedDuringNewer = true;
      const isNew = message.author?.id !== viewerId && countAsNew(message);
      if (isNew || pending !== state.pending) {
        setState({ pending, ...(isNew ? { newCount: state.newCount + 1 } : {}) });
      }
      return;
    }

    const isNew = message.author?.id !== viewerId && countAsNew(message);
    const messages = insertBySeq(state.messages, message);
    const hasGap = message.seq > syncedSeq + 1;
    if (!hasGap) syncedSeq = contiguousSeqOf(messages, syncedSeq);
    setState({ messages, pending, ...(isNew ? { newCount: state.newCount + 1 } : {}) });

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
    if (entry.attachments && entry.attachments.some((item) => !item.fileId)) {
      deliverAttachments(clientMessageId);
      return;
    }

    deps.sendMessage(conversationId, sendInputOf(entry), context).then(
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
          const message = await deps.sendMessage(conversationId, sendInputOf(next), context);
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
  function send(body, { linkPreviewId, linkPreviewUnavailable = false, mentions, replyTo } = {}) {
    if (!isSendableText(body) || state.refusal || readOnly === true) return false;

    deps.markInteraction();
    // Com a janela longe do fim, a enviada iria para depois do que não está
    // carregado: a conversa volta às mais recentes (SPEC-026).
    if (state.hasMoreAfter) goToEnd();
    const clientMessageId = deps.randomUUID();
    // Sem conexão, nem tenta: a mensagem espera a internet (CHAT 24.09).
    const offline = isOffline();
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
          // SPEC-030: as menções no formato do contrato; o balão pendente já as destaca.
          ...(mentions?.length ? { mentions } : {}),
          // SPEC-030: a citação local (`replyQuoteFromMessage`), para o balão pendente.
          ...(replyTo?.messageId ? { replyTo } : {}),
        },
      ],
      ...(linkPreviewUnavailable && !linkPreviewId
        ? { linkPreviewUnavailable: [...state.linkPreviewUnavailable, clientMessageId] }
        : {}),
    });
    if (!offline) deliver(clientMessageId);

    return true;
  }

  /**
   * Envia a figurinha do pacote fixo (SPEC-030, T061), com a citação quando
   * há. Fica pendente e espera a internet como o texto. Devolve `false` quando
   * a conversa não aceita envio.
   */
  function sendSticker(stickerId, { replyTo } = {}) {
    if (!stickerId || state.refusal || readOnly === true) return false;

    deps.markInteraction();
    if (state.hasMoreAfter) goToEnd();
    const clientMessageId = deps.randomUUID();
    const offline = isOffline();
    setState({
      pending: [
        ...state.pending,
        {
          clientMessageId,
          kind: MESSAGE_KIND.STICKER,
          body: null,
          sticker: { id: stickerId },
          createdAt: new Date().toISOString(),
          status: offline ? MESSAGE_STATUS.WAITING : MESSAGE_STATUS.SENDING,
          canRetry: false,
          ...(replyTo?.messageId ? { replyTo } : {}),
        },
      ],
    });
    if (!offline) deliver(clientMessageId);

    return true;
  }

  // --- SPEC-029: anexos ----------------------------------------------------------

  function updateAttachment(clientMessageId, index, changes) {
    const entry = state.pending.find((item) => item.clientMessageId === clientMessageId);
    if (!entry?.attachments) return;
    updatePending(clientMessageId, {
      attachments: entry.attachments.map((item, position) => (position === index ? { ...item, ...changes } : item)),
    });
  }

  /**
   * Envia os arquivos ao armazenamento, no máximo 3 ao mesmo tempo, e só
   * depois a mensagem (pesquisa, R8). A queda no meio deixa a mensagem "não
   * enviada", com tentar de novo, guardando os `fileId` já criados.
   */
  function deliverAttachments(clientMessageId) {
    const entry = state.pending.find((item) => item.clientMessageId === clientMessageId);
    uploadAttachments(entry.attachments, context, {
      upload: deps.uploadFile,
      onItem: (index, changes) => {
        if (started) updateAttachment(clientMessageId, index, changes);
      },
    }).then(
      () => {
        if (started) deliver(clientMessageId);
      },
      (error) => {
        if (!started) return;
        // A recusa do arquivo (tipo, tamanho ou finalidade, HTTP 4xx) não tem
        // nova tentativa; a queda de conexão e o erro do servidor têm.
        const refused = isMessageRefusal(error);
        updatePending(clientMessageId, { status: MESSAGE_STATUS.FAILED, canRetry: !refused });
      },
    );
  }

  /**
   * Envia imagens (1 a 10, com legenda opcional), um documento ou um áudio
   * (SPEC-029, T028 e T030). `items`: `{ uri, name, contentType, sizeBytes,
   * durationSeconds? }`. Sem conexão, anexar fica indisponível (CHAT 29.14), e
   * nada é enviado. `rejection` (`localRejectionOf`) deixa a mensagem recusada
   * na hora, sem envio, com o texto do CHAT 29.07. Devolve `false` quando nada
   * foi feito.
   */
  function sendAttachments({ kind, items, caption, replyTo, rejection } = {}) {
    if (!kind || !items?.length || state.refusal || readOnly === true) return false;
    if (!rejection && isOffline()) return false;

    deps.markInteraction();
    if (state.hasMoreAfter) goToEnd();
    const clientMessageId = deps.randomUUID();
    const body = caption && caption.trim() ? caption : null;
    setState({
      pending: [
        ...state.pending,
        {
          clientMessageId,
          kind,
          body,
          attachments: pendingAttachmentsOf(items),
          createdAt: new Date().toISOString(),
          status: rejection ? MESSAGE_STATUS.FAILED : MESSAGE_STATUS.SENDING,
          canRetry: false,
          ...(rejection ? { rejection } : {}),
          ...(replyTo?.messageId ? { replyTo } : {}),
        },
      ],
    });
    if (!rejection) deliver(clientMessageId);

    return true;
  }

  /** "Tentar novamente": o mesmo `clientMessageId`, e o servidor grava uma vez só. */
  function retry(clientMessageId) {
    const entry = state.pending.find((item) => item.clientMessageId === clientMessageId);
    if (!entry || entry.status !== MESSAGE_STATUS.FAILED || !entry.canRetry || state.refusal) return;
    if (readOnly === true) return;

    deps.markInteraction();
    updatePending(clientMessageId, { status: MESSAGE_STATUS.SENDING, canRetry: false });
    deliver(clientMessageId);
  }

  /**
   * Troca a mensagem confirmada de `id` por `patch(message)`, ou junta `patch`
   * a ela (SPEC-034, T050: `viewerMarks`). Devolve se algo mudou.
   */
  function patchMessage(id, patch) {
    let changed = false;
    const messages = state.messages.map((message) => {
      if (message.id !== id) return message;

      const next = typeof patch === "function" ? patch(message) : { ...message, ...patch };
      if (next !== message) changed = true;
      return next;
    });
    if (changed) setState({ messages });

    return changed;
  }

  // --- Edição e exclusão (SPEC-031, T021) -------------------------------------------

  /** `message.updated`: troca a mensagem pelo `id`, sem buscar no servidor. */
  function applyUpdated(message) {
    if (message?.conversationId !== conversationId) return;
    if (state.status !== LOAD_STATUS.READY) {
      bufferedUpdates.push(message);
      return;
    }

    // O evento não traz `deliveryStatus` (SPEC-025), `viewerMarks` (SPEC-034,
    // T069) nem `reactions` (SPEC-030): fica o que a tela tinha.
    const known = state.messages.find((item) => item.id === message.id);
    // SPEC-030 (cenário 3.3): as citações desta mensagem na tela também mudam.
    const messages = refreshQuotesOf(
      replaceMessageById(
        state.messages,
        keepReactions(known, keepViewerMarks(known, keepDeliveryStatus(state.messages, message))),
      ),
      message,
    );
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

  /**
   * `message.reactionsUpdated` (SPEC-030, T026): as reações novas da mensagem,
   * pelo `id`. Antes de a conversa carregar, o evento é ignorado: a página que
   * vai chegar já traz as reações.
   */
  function applyReactions(data) {
    if (data?.conversationId !== conversationId || state.status !== LOAD_STATUS.READY) return;

    patchMessage(data.messageId, (message) => applyReactionsEvent(message, data, viewerId));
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
      deps.subscribeReactionsUpdated(applyReactions),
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
    sendSticker,
    sendAttachments,
    retry,
    loadBefore: () => loadSide("older"),
    loadAfter: () => loadSide("newer"),
    setFollowing,
    setReadOnly,
    goToEnd,
    goToMessage,
    hideFlushed: () => setState({ flushed: null }),
    patchMessage,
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
 * linkPreviewUnavailable, flushed, isFlushing, isLoading, isWaiting, send, sendSticker, retry,
 * reload, hideFlushed }`, da edição e exclusão (SPEC-031), `{ applyUpdated,
 * refreshLatest, removeMessage }` e, da janela (SPEC-026), `{ hasMoreBefore, hasMoreAfter, olderStatus,
 * olderError, newerStatus, newerError, newCount, loadBefore, loadAfter,
 * setFollowing, goToEnd }` e, do salto até uma mensagem (SPEC-034), `{ target,
 * goToMessage }`.
 *
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ onRefusal?: (refusal: string) => void, aroundSeq?: number, targetSeq?: number, readOnly?: boolean | null, enabled?: boolean }} [options]
 *   `onRefusal` precisa ser estável (`useCallback`). `aroundSeq` abre em volta
 *   dessa mensagem (`openingPointOf` em `message-model.js`). `targetSeq`
 *   (SPEC-034) abre em volta da mensagem procurada e diz em `target` se ela
 *   veio. `readOnly`
 *   (SPEC-026): `true` para quem não participa mais (`isFormerParticipant` em
 *   `history-access.js`), `null` enquanto a conversa não chegou. `enabled`
 *   (SPEC-026, T030): falso enquanto a tela não sabe por onde abrir; nada é
 *   pedido, e a situação fica "carregando".
 */
export default function useConversationMessages(
  conversationId,
  context,
  { onRefusal, aroundSeq, targetSeq, readOnly, enabled = true } = {},
) {
  const store = useMemo(
    () => createConversationMessagesStore(conversationId, context, { onRefusal, openAt: { aroundSeq, targetSeq } }),
    [conversationId, context, onRefusal, aroundSeq, targetSeq],
  );

  // Antes de `start`: a marca de leitura da abertura já respeita a só leitura.
  useEffect(() => {
    store.setReadOnly(readOnly);
  }, [store, readOnly]);

  useEffect(() => {
    if (!enabled) return undefined;
    store.start();

    return () => store.dispose();
  }, [store, enabled]);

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
    sendSticker: store.sendSticker,
    sendAttachments: store.sendAttachments,
    retry: store.retry,
    reload: store.load,
    hideFlushed: store.hideFlushed,
    patchMessage: store.patchMessage,
    loadBefore: store.loadBefore,
    loadAfter: store.loadAfter,
    setFollowing: store.setFollowing,
    goToEnd: store.goToEnd,
    goToMessage: store.goToMessage,
    // SPEC-031 (T042): para o modo de edição (`useMessageEditDraft`).
    applyUpdated: store.applyUpdated,
    refreshLatest: store.refreshLatest,
    // SPEC-031 (T060): para a exclusão (`useMessageDeletion`).
    removeMessage: store.removeMessage,
  };
}
