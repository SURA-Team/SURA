import * as Network from "expo-network";
import { AppState } from "react-native";
import { selectServiceImplementation } from "../../service-mode";
import { createRealtimeTicket } from "../chat-service";
import {
  CHAT_ERROR_CODES,
  PRESENCE_SUBSCRIBE_ACTION,
  PRESENCE_SUBSCRIPTION_MAX,
  REALTIME_CLOSE_REASON,
  REALTIME_EVENT,
} from "../chat-types";
import { MockRealtimeSocket } from "./realtime-client.mock";
import { subscribeMessageUpdated } from "./message-updated-events";
import { subscribePinnedMessagesUpdated } from "./pinned-messages-events";
import { subscribeReactionsUpdated } from "./reaction-events";
import { deliveryConfirmationOf, subscribeReceiptUpdated } from "./receipt-events";
import {
  hasRecentInteraction,
  markUserInteraction,
  subscribeUserInteraction,
} from "./user-activity";

// Cliente em tempo real do Chat (SPEC-024, T043 e T061; ADR-043; pesquisa, R5,
// R6 e R15), pelo Contrato WebSocket do Chat (`chat.asyncapi.yaml`).
//
// - Pede o ticket (`createRealtimeTicket`) e abre o `WebSocket` do React Native
//   na `url` devolvida; o access token nunca vai na conexão.
// - Manda `{ "action": "ping" }` a cada 5 minutos, só para a conexão não ser
//   fechada por ociosidade; o `pong` não renova a sessão.
// - Expõe o estado (`connecting`, `open`, `offline`) e entrega às telas os
//   eventos `message.created`. Avisa as telas para recuperar o que perderam
//   (`subscribeResync`) quando a conexão reabre e quando o aplicativo volta ao
//   primeiro plano: a entrega é de no máximo uma vez, e a recuperação é pelo
//   REST, com `afterSeq` (ADR-043, item 7).
// - Depois de uma queda, reconecta com espera crescente e aleatória (1, 2, 4,
//   8, 16 e no máximo 30 segundos). Quando a rede volta, reconecta na hora.
// - No `connectionExpiresAt` (`connection.closing` com `expired`), pede um
//   ticket novo: o pedido recebe HTTP 401, e o cliente HTTP renova o token pelo
//   fluxo do ADR-005 e repete. O token nunca é renovado antes do `exp`.
// - Só reconecta se houve interação do colaborador dentro da janela de
//   inatividade da sessão (ADR-043, item 4); sem ela, espera a próxima. Assim
//   a conexão em tempo real não estende a sessão.
// - Com `connection.closing` e `userInactivated`, não reconecta (item 5).
// - SPEC-025 (T032): confirma cada `message.created` de outro autor com
//   `confirmDelivery`, pela própria conexão, e entrega `receipt.updated` às
//   telas (`subscribeReceiptUpdated`).
// - SPEC-027 (T018 e T031): guarda a assinatura de presença atual
//   (`subscribePresence`), manda `presence.subscribe` com a conexão aberta e de
//   novo a cada abertura, e entrega `presence.updated` às telas. No segundo
//   plano (`background`, não `inactive`), fecha a conexão por conta própria,
//   sem agendar reconexão nem armar o aviso de sem conexão, para o colaborador
//   aparecer como ausente; reconecta ao voltar (decisão D4; pesquisa, R7).
//
// Nada é guardado no aparelho (DEC-017 q4).

export const REALTIME_STATUS = Object.freeze({
  CONNECTING: "connecting",
  OPEN: "open",
  OFFLINE: "offline",
});

export const PING_INTERVAL_MS = 5 * 60 * 1000;

// Conexão fechada há mais que isso conta como sem conexão (pesquisa, R15).
export const OFFLINE_NOTICE_DELAY_MS = 5000;

// Espera antes de cada nova tentativa depois de uma queda (pesquisa, R15).
const RECONNECT_DELAYS_MS = Object.freeze([1000, 2000, 4000, 8000, 16000, 30000]);

// Margem depois do `connectionExpiresAt` para o aparelho fechar a conexão por
// conta própria se o `connection.closing` não chegar: o servidor confere o
// prazo das conexões a cada 30 segundos (pesquisa, R6).
const EXPIRY_GRACE_MS = 30 * 1000;

const NORMAL_CLOSURE = 1000;
const SOCKET_OPEN = 1;
const PING_MESSAGE = JSON.stringify({ action: "ping" });

/**
 * Espera da tentativa `attempt` (a partir de 0): o valor da tabela, cortado ao
 * acaso entre a metade e ele, para os aparelhos não voltarem todos juntos.
 */
export function reconnectDelayMs(attempt, random = Math.random) {
  const index = Math.min(Math.max(attempt, 0), RECONNECT_DELAYS_MS.length - 1);

  return Math.round(RECONNECT_DELAYS_MS[index] * (0.5 + 0.5 * random()));
}

function parseEvent(data) {
  try {
    const event = JSON.parse(data);

    return event && typeof event.type === "string" ? event : null;
  } catch {
    return null;
  }
}

function detach(socket) {
  socket.onopen = null;
  socket.onmessage = null;
  socket.onerror = null;
  socket.onclose = null;
}

/** Manda pela conexão aberta; a falha é seguida do fechamento, tratado em `onclose`. */
function sendQuietly(socket, data) {
  if (socket.readyState !== SOCKET_OPEN) return;
  try {
    socket.send(data);
  } catch {
    // O fechamento chega em seguida.
  }
}

function closeQuietly(socket) {
  try {
    socket.close(NORMAL_CLOSURE);
  } catch {
    // A conexão já estava fechada.
  }
}

const SNAPSHOT_KEYS = Object.freeze([
  "active",
  "status",
  "closedSince",
  "isNetworkConnected",
  "isOffline",
  "reconnectedAt",
]);

/**
 * Cria um cliente. As dependências vêm de fora para os testes trocarem o
 * ticket, o socket, a interação, a rede e o primeiro plano.
 *
 * @param {object} deps
 * @param {(context: object) => Promise<object>} deps.requestTicket
 * @param {(url: string) => object} deps.createSocket objeto com a interface do `WebSocket`.
 * @param {() => boolean} deps.hasRecentInteraction
 * @param {(listener: () => void) => () => void} deps.subscribeInteraction
 * @param {(listener: (isConnected: boolean) => void) => () => void} deps.subscribeNetwork
 * @param {(listener: (state: string) => void) => () => void} deps.subscribeAppState
 * @param {() => number} [deps.random]
 */
export function createRealtimeClient({
  requestTicket,
  createSocket,
  hasRecentInteraction: hasInteraction,
  subscribeInteraction,
  subscribeNetwork,
  subscribeAppState,
  random = Math.random,
}) {
  const statusListeners = new Set();
  const eventListeners = new Set();
  const resyncListeners = new Set();

  let context = null;
  let socket = null;
  let connecting = false;
  // Invalida as respostas de pedidos de ticket feitos antes do último `stop`.
  let generation = 0;
  let attempt = 0;
  let hasOpened = false;
  // Colaborador inativado: não reconecta até um novo `start`.
  let blocked = false;
  let waitingInteraction = false;
  // O aviso de sem conexão apareceu desde a última abertura.
  let wasOffline = false;
  // SPEC-027: aplicativo no segundo plano, com a conexão fechada de propósito.
  let backgrounded = false;
  // SPEC-027: colegas assinados agora, reenviados a cada abertura.
  let presenceIds = [];
  let unsubscribers = [];
  const timers = { retry: null, ping: null, expiry: null, offline: null };

  let state = {
    active: false,
    status: REALTIME_STATUS.OFFLINE,
    closedSince: null,
    closedLong: false,
    isNetworkConnected: null,
    reconnectedAt: null,
  };
  let snapshot = toSnapshot(state);

  function toSnapshot(current) {
    const closedTooLong = current.status !== REALTIME_STATUS.OPEN && current.closedLong;

    return {
      active: current.active,
      status: current.status,
      closedSince: current.closedSince,
      isNetworkConnected: current.isNetworkConnected,
      isOffline: current.active && (current.isNetworkConnected === false || closedTooLong),
      reconnectedAt: current.reconnectedAt,
    };
  }

  function setState(changes) {
    state = { ...state, ...changes };
    const next = toSnapshot(state);
    if (next.isOffline) wasOffline = true;
    if (SNAPSHOT_KEYS.every((key) => next[key] === snapshot[key])) return;

    snapshot = next;
    for (const listener of [...statusListeners]) listener();
  }

  function clearTimer(name) {
    clearTimeout(timers[name]);
    clearInterval(timers[name]);
    timers[name] = null;
  }

  function armOfflineTimer() {
    clearTimer("offline");
    if (state.closedSince === null) return;

    const wait = Math.max(0, state.closedSince + OFFLINE_NOTICE_DELAY_MS - Date.now());
    timers.offline = setTimeout(() => {
      timers.offline = null;
      if (state.active && state.status !== REALTIME_STATUS.OPEN) setState({ closedLong: true });
    }, wait);
  }

  function emitResync() {
    for (const listener of [...resyncListeners]) listener();
  }

  function emitEvent(event) {
    for (const listener of [...eventListeners]) listener(event);
  }

  // --- Abertura ---------------------------------------------------------------

  function connect() {
    if (!state.active || blocked || backgrounded || socket || connecting) return;
    // Sem rede, a tentativa espera a rede voltar.
    if (state.isNetworkConnected === false) return;

    clearTimer("retry");
    waitingInteraction = false;
    connecting = true;
    const current = generation;
    setState({ status: REALTIME_STATUS.CONNECTING });

    Promise.resolve()
      .then(() => requestTicket(context))
      .then(
        (ticket) => {
          if (current !== generation) return;
          connecting = false;
          // Foi para o segundo plano enquanto o ticket chegava: não abre.
          if (backgrounded) {
            setState({ status: REALTIME_STATUS.OFFLINE });
            return;
          }
          openSocket(ticket);
        },
        (error) => {
          if (current !== generation) return;
          connecting = false;
          setState({ status: REALTIME_STATUS.OFFLINE });
          handleTicketFailure(error);
        },
      );
  }

  function handleTicketFailure(error) {
    // Colaborador que não está ativo no Chat: não adianta tentar de novo.
    if (error?.code === CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED) {
      blocked = true;
      return;
    }
    // Sessão encerrada: o aplicativo já foi para o fluxo de sessão do ADR-005.
    if (error?.code === "SESSION_ENDED") {
      waitingInteraction = true;
      return;
    }

    scheduleReconnect();
  }

  function openSocket(ticket) {
    const ws = createSocket(ticket.url);
    const expiresAt = Date.parse(ticket.connectionExpiresAt);
    let closingReason = null;
    socket = ws;

    ws.onopen = () => {
      if (socket === ws) handleOpen(ws, expiresAt);
    };
    ws.onmessage = (message) => {
      if (socket !== ws) return;

      const event = parseEvent(message?.data);
      if (!event || event.type === REALTIME_EVENT.PONG) return;
      if (event.type === REALTIME_EVENT.CONNECTION_CLOSING) {
        closingReason = event.data?.reason ?? null;
        return;
      }

      // SPEC-025: a entrega é confirmada antes de as telas receberem o evento.
      const confirmation = deliveryConfirmationOf(event, context?.userId);
      if (confirmation) sendQuietly(ws, confirmation);
      emitEvent(event);
    };
    // A falha sempre vem seguida do fechamento, tratado em `onclose`.
    ws.onerror = () => {};
    ws.onclose = () => {
      if (socket !== ws) return;

      detach(ws);
      socket = null;
      handleClosed(closingReason);
    };
  }

  function handleOpen(ws, expiresAt) {
    const reopened = hasOpened;
    hasOpened = true;
    attempt = 0;
    clearTimer("offline");

    const changes = { status: REALTIME_STATUS.OPEN, closedSince: null, closedLong: false };
    if (wasOffline) {
      changes.reconnectedAt = Date.now();
      wasOffline = false;
    }
    setState(changes);

    timers.ping = setInterval(() => {
      if (socket !== ws || ws.readyState !== SOCKET_OPEN) return;
      try {
        ws.send(PING_MESSAGE);
      } catch {
        // O fechamento chega em seguida.
      }
    }, PING_INTERVAL_MS);

    if (Number.isFinite(expiresAt)) {
      timers.expiry = setTimeout(
        () => {
          if (socket !== ws) return;

          detach(ws);
          socket = null;
          closeQuietly(ws);
          handleClosed(REALTIME_CLOSE_REASON.EXPIRED);
        },
        Math.max(0, expiresAt - Date.now()) + EXPIRY_GRACE_MS,
      );
    }

    if (presenceIds.length > 0) sendPresenceSubscription(ws);
    if (reopened) emitResync();
  }

  function sendPresenceSubscription(ws) {
    sendQuietly(ws, JSON.stringify({ action: PRESENCE_SUBSCRIBE_ACTION, userIds: presenceIds }));
  }

  /** Assinatura nova; com a conexão aberta, vai já, e a cada abertura. */
  function subscribePresence(userIds) {
    const unique = [...new Set((userIds ?? []).filter((id) => typeof id === "string" && id))];
    const next = unique.slice(0, PRESENCE_SUBSCRIPTION_MAX);
    const same = next.length === presenceIds.length && next.every((id, i) => id === presenceIds[i]);
    if (same) return;

    presenceIds = next;
    if (socket && snapshot.status === REALTIME_STATUS.OPEN) sendPresenceSubscription(socket);
  }

  // --- Fechamento e reconexão --------------------------------------------------

  function handleClosed(reason) {
    clearTimer("ping");
    clearTimer("expiry");
    setState({
      status: REALTIME_STATUS.OFFLINE,
      closedSince: state.closedSince ?? Date.now(),
    });
    armOfflineTimer();

    if (!state.active) return;
    if (reason === REALTIME_CLOSE_REASON.USER_INACTIVATED) {
      blocked = true;
      return;
    }
    if (reason === REALTIME_CLOSE_REASON.EXPIRED) {
      // Prazo vencido: ticket novo na hora, se houve interação.
      attempt = 0;
      if (hasInteraction()) connect();
      else waitingInteraction = true;
      return;
    }

    scheduleReconnect();
  }

  function scheduleReconnect() {
    if (!state.active || blocked) return;
    if (!hasInteraction()) {
      waitingInteraction = true;
      return;
    }

    const delay = reconnectDelayMs(attempt, random);
    attempt += 1;
    clearTimer("retry");
    timers.retry = setTimeout(() => {
      timers.retry = null;
      if (hasInteraction()) connect();
      else waitingInteraction = true;
    }, delay);
  }

  /** Tenta já, sem a espera crescente (rede de volta, interação, primeiro plano). */
  function reconnectNow() {
    if (!state.active || blocked || socket || connecting) return;

    attempt = 0;
    clearTimer("retry");
    connect();
  }

  function handleInteraction() {
    if (!waitingInteraction) return;

    waitingInteraction = false;
    reconnectNow();
  }

  function handleNetwork(isConnected) {
    const wasDisconnected = state.isNetworkConnected === false;
    setState({ isNetworkConnected: isConnected });

    if (!isConnected || !wasDisconnected) return;
    if (hasInteraction()) reconnectNow();
    else waitingInteraction = true;
  }

  /** Segundo plano: fecha a conexão sem reconectar nem avisar (SPEC-027, D4). */
  function closeForBackground() {
    backgrounded = true;
    for (const name of ["retry", "ping", "expiry", "offline"]) clearTimer(name);
    if (socket) {
      const ws = socket;
      detach(ws);
      socket = null;
      closeQuietly(ws);
    }
    setState({ status: REALTIME_STATUS.OFFLINE, closedSince: null, closedLong: false });
  }

  function handleAppState(appState) {
    if (!state.active || blocked) return;
    if (appState === "background") {
      closeForBackground();
      return;
    }
    if (appState !== "active") return;
    backgrounded = false;

    // A volta ao primeiro plano é uma interação (pesquisa, R5, passo 3).
    if (socket && !connecting && snapshot.status === REALTIME_STATUS.OPEN) emitResync();
    else reconnectNow();
  }

  // --- Interface ----------------------------------------------------------------

  function stop() {
    generation += 1;
    connecting = false;
    blocked = false;
    waitingInteraction = false;
    wasOffline = false;
    backgrounded = false;
    hasOpened = false;
    presenceIds = [];
    attempt = 0;
    for (const name of Object.keys(timers)) clearTimer(name);
    for (const unsubscribe of unsubscribers) unsubscribe();
    unsubscribers = [];

    if (socket) {
      const ws = socket;
      detach(ws);
      socket = null;
      closeQuietly(ws);
    }

    setState({
      active: false,
      status: REALTIME_STATUS.OFFLINE,
      closedSince: null,
      closedLong: false,
      isNetworkConnected: null,
      reconnectedAt: null,
    });
  }

  /**
   * Abre a conexão de quem está no aplicativo. `nextContext` é `{ roles,
   * userId }`, usado só pelo mock de cliente.
   */
  function start(nextContext) {
    if (state.active && context?.userId === nextContext?.userId) {
      context = nextContext;
      return;
    }
    if (state.active) stop();

    context = nextContext;
    setState({
      active: true,
      status: REALTIME_STATUS.CONNECTING,
      closedSince: Date.now(),
      closedLong: false,
      reconnectedAt: null,
    });
    armOfflineTimer();
    unsubscribers = [
      subscribeInteraction(handleInteraction),
      subscribeNetwork(handleNetwork),
      subscribeAppState(handleAppState),
    ];
    connect();
  }

  return {
    start,
    stop,
    /** `{ active, status, closedSince, isNetworkConnected, isOffline, reconnectedAt }`. */
    getSnapshot: () => snapshot,
    subscribeStatus(listener) {
      statusListeners.add(listener);
      return () => statusListeners.delete(listener);
    },
    /** Eventos do servidor, menos `pong` e `connection.closing`. */
    subscribeEvents(listener) {
      eventListeners.add(listener);
      return () => eventListeners.delete(listener);
    },
    /** Hora de recuperar o que chegou sem conexão (reconexão e primeiro plano). */
    subscribeResync(listener) {
      resyncListeners.add(listener);
      return () => resyncListeners.delete(listener);
    },
    /** `conversation.pinnedMessagesUpdated` (SPEC-034): a lista nova de fixadas da conversa. */
    subscribePinnedMessages: (conversationId, listener) =>
      subscribePinnedMessagesUpdated(eventListeners, conversationId, listener),
    /** `message.updated` (SPEC-031): a mensagem editada ou excluída, de qualquer conversa. */
    subscribeMessageUpdated: (listener) => subscribeMessageUpdated(eventListeners, listener),
    /**
     * SPEC-027: assina a presença destes colegas (até 100, sem repetir); a lista
     * substitui a anterior, e a vazia cancela.
     */
    subscribePresence,
    /** SPEC-027: `presence.updated`, como `[{ userId, status }]`. */
    subscribePresenceUpdated(listener) {
      const handler = (event) => {
        if (event?.type !== REALTIME_EVENT.PRESENCE_UPDATED) return;
        const presences = event.data?.presences;
        if (Array.isArray(presences)) listener(presences);
      };
      eventListeners.add(handler);
      return () => eventListeners.delete(handler);
    },
    /** `receipt.updated` (SPEC-025): `{ conversationId, recipientId, items }`, só nas conexões do autor. */
    subscribeReceiptUpdated: (listener) => subscribeReceiptUpdated(eventListeners, listener),
    /** `message.reactionsUpdated` (SPEC-030): as reações novas de uma mensagem, de qualquer conversa. */
    subscribeReactionsUpdated: (listener) => subscribeReactionsUpdated(eventListeners, listener),
  };
}

// --- Dependências do aplicativo -------------------------------------------------

/** `WebSocket` do React Native, ou o mock da conexão no modo mock (ADR-021). */
function createAppSocket(url) {
  const factory = selectServiceImplementation(
    (address) => new WebSocket(address),
    (address) => new MockRealtimeSocket(address),
  );

  return factory(url);
}

/** `true` com rede, `false` sem rede e `null` enquanto o sistema não sabe. */
function connectivityOf(networkState) {
  if (networkState?.isConnected === false || networkState?.isInternetReachable === false) return false;
  if (networkState?.isConnected === true) return true;

  return null;
}

function subscribeNetworkState(listener) {
  let cancelled = false;
  const notify = (networkState) => {
    const isConnected = connectivityOf(networkState);
    if (!cancelled && isConnected !== null) listener(isConnected);
  };

  Promise.resolve()
    .then(() => Network.getNetworkStateAsync())
    .then(notify, () => {});

  let subscription = null;
  try {
    subscription = Network.addNetworkStateListener(notify);
  } catch {
    subscription = null;
  }

  return () => {
    cancelled = true;
    subscription?.remove?.();
  };
}

function subscribeAppState(listener) {
  const subscription = AppState.addEventListener("change", (appState) => {
    if (appState === "active") markUserInteraction();
    listener(appState);
  });

  return () => subscription?.remove?.();
}

/** O cliente do aplicativo, aberto pelo layout do Chat. */
export const realtimeClient = createRealtimeClient({
  requestTicket: (context) => createRealtimeTicket(context),
  createSocket: createAppSocket,
  hasRecentInteraction: () => hasRecentInteraction(),
  subscribeInteraction: subscribeUserInteraction,
  subscribeNetwork: subscribeNetworkState,
  subscribeAppState,
});
