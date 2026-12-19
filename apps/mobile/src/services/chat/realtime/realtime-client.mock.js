import { CONFIRM_DELIVERY_ACTION, REALTIME_CLOSE_REASON, REALTIME_EVENT } from "../chat-types";

// Mock da conexão em tempo real do Chat (SPEC-024, ADR-021): faz no próprio
// processo o papel do Serviço de Chat do lado do WebSocket, para as telas e os
// testes funcionarem sem backend, com `EXPO_PUBLIC_USE_MOCKS=true`.
//
// `MockRealtimeSocket` tem a interface do `WebSocket` que o cliente em tempo
// real usa (`readyState`, `onopen`, `onmessage`, `onclose`, `onerror`, `send`
// e `close`), e o cliente não sabe se fala com o mock ou com o servidor. Ele
// segue o Contrato WebSocket do Chat (`chat.asyncapi.yaml`):
//
// - o ticket vem de `createRealtimeTicket` do mock de cliente do Chat, que o
//   registra aqui; ticket desconhecido, vencido ou já usado recusa a abertura,
//   como o HTTP 401 do *handshake*: `onerror` e `onclose` sem `onopen`;
// - `{ "action": "ping" }` é respondido com `{ "type": "pong" }`;
// - no `connectionExpiresAt`, envia `connection.closing` com `expired` e fecha;
// - `{ "action": "confirmDelivery", "messageId" }` (SPEC-025) vai ao mock de
//   cliente do Chat, que grava a entrega para o colaborador da conexão; não há
//   resposta, e a confirmação inválida é ignorada sem fechar a conexão;
// - `receipt.updated` (SPEC-025) vai só às conexões do autor, com um
//   destinatário e até 100 mensagens por evento (`publishMockReceiptUpdated`).
//
// O mock de cliente do Chat publica `message.created` aqui depois de gravar a
// mensagem, e os testes podem simular a queda da conexão e a inativação.
// Nada é guardado no aparelho (DEC-017 q4).

const CONNECTING = 0;
const OPEN = 1;
const CLOSING = 2;
const CLOSED = 3;

// Código de fechamento de uma conexão que caiu sem aviso (RFC 6455).
const ABNORMAL_CLOSURE = 1006;
const NORMAL_CLOSURE = 1000;

let tickets = new Map();
let sockets = new Set();
let eventSequence = 0;
// Quem grava a confirmação de entrega: o mock de cliente do Chat (SPEC-025).
let deliveryConfirmationHandler = null;

// Mensagens por `receipt.updated` (Contrato WebSocket do Chat, `maxItems`).
export const RECEIPT_ITEMS_PER_EVENT = 100;
// Tamanho de `messageId` em `confirmDelivery`.
const MESSAGE_ID_MAX_LENGTH = 64;

/** Entrega no próximo ciclo, como a rede: o chamador nunca recebe na mesma pilha. */
function later(callback) {
  Promise.resolve().then(callback);
}

function nextEventId() {
  eventSequence += 1;
  const suffix = String(eventSequence).padStart(12, "0");

  return `00000000-0000-4000-8000-${suffix}`;
}

/** Envelope comum dos eventos (`EventEnvelope`). */
export function buildMockRealtimeEvent(type, data) {
  return { type, eventId: nextEventId(), occurredAt: new Date().toISOString(), data };
}

function ticketOf(url) {
  const match = /[?&]ticket=([^&#]+)/.exec(String(url ?? ""));

  return match ? decodeURIComponent(match[1]) : null;
}

/**
 * Registra um ticket emitido pelo mock de cliente: `{ userId, expiresAt,
 * connectionExpiresAt }`, com as datas em ISO 8601.
 */
export function registerMockRealtimeTicket(ticket, info) {
  tickets.set(ticket, { ...info, used: false });
}

export class MockRealtimeSocket {
  constructor(url) {
    this.url = url;
    this.readyState = CONNECTING;
    this.userId = null;
    this.onopen = null;
    this.onmessage = null;
    this.onclose = null;
    this.onerror = null;
    this.expiryTimer = null;

    const ticket = ticketOf(url);
    const info = ticket ? tickets.get(ticket) : undefined;
    const valid = Boolean(info) && !info.used && Date.parse(info.expiresAt) > Date.now();

    if (!valid) {
      // HTTP 401 no *handshake*: o `WebSocket` não mostra o status, só a falha.
      later(() => {
        this.readyState = CLOSED;
        this.onerror?.({ message: "handshake recusado" });
        this.onclose?.({ code: ABNORMAL_CLOSURE, reason: "", wasClean: false });
      });
      return;
    }

    info.used = true;
    this.userId = info.userId;
    sockets.add(this);

    later(() => {
      if (this.readyState !== CONNECTING) return;

      this.readyState = OPEN;
      this.onopen?.({});

      const remaining = Date.parse(info.connectionExpiresAt) - Date.now();
      this.expiryTimer = setTimeout(
        () => this.closeWithReason(REALTIME_CLOSE_REASON.EXPIRED),
        Math.max(0, remaining),
      );
    });
  }

  send(data) {
    if (this.readyState !== OPEN) throw new Error("A conexão não está aberta.");

    let message;
    try {
      message = JSON.parse(data);
    } catch {
      return;
    }

    if (message?.action === "ping") {
      later(() => this.deliver({ type: REALTIME_EVENT.PONG }));
    }
    if (message?.action === CONFIRM_DELIVERY_ACTION) this.confirmDelivery(message.messageId);
  }

  close(code = NORMAL_CLOSURE, reason = "") {
    if (this.readyState === CLOSED || this.readyState === CLOSING) return;

    this.readyState = CLOSING;
    this.finish(code, reason, code === NORMAL_CLOSURE);
  }

  /** `confirmDelivery`: sem resposta; a inválida é ignorada (SPEC-025, decisão D1). */
  confirmDelivery(messageId) {
    const valid =
      typeof messageId === "string" && messageId.length > 0 && messageId.length <= MESSAGE_ID_MAX_LENGTH;
    if (!valid || !deliveryConfirmationHandler) return;

    const userId = this.userId;
    later(() => deliveryConfirmationHandler?.(userId, messageId));
  }

  // --- Lado do servidor --------------------------------------------------------

  deliver(event) {
    if (this.readyState !== OPEN) return;

    this.onmessage?.({ data: JSON.stringify(event) });
  }

  /** `connection.closing` com o motivo e, logo depois, o fechamento. */
  closeWithReason(reason) {
    if (this.readyState !== OPEN) return;

    this.deliver(buildMockRealtimeEvent(REALTIME_EVENT.CONNECTION_CLOSING, { reason }));
    this.readyState = CLOSING;
    this.finish(NORMAL_CLOSURE, reason, true);
  }

  /** Queda sem aviso: a rede caiu ou a instância do servidor saiu. */
  drop() {
    if (this.readyState === CLOSED) return;

    this.readyState = CLOSING;
    this.finish(ABNORMAL_CLOSURE, "", false);
  }

  finish(code, reason, wasClean) {
    clearTimeout(this.expiryTimer);
    sockets.delete(this);
    later(() => {
      this.readyState = CLOSED;
      this.onclose?.({ code, reason, wasClean });
    });
  }
}

/**
 * Entrega um evento a todas as conexões abertas de um colaborador, como a
 * distribuição do Serviço de Chat. `event` pode ser uma função que recebe o
 * `userId` e devolve o evento, para variar por destinatário (`clientMessageId`
 * só nas conexões do autor).
 */
export function publishMockRealtimeEvent(userIds, event) {
  const recipients = new Set(userIds);

  for (const socket of [...sockets]) {
    if (!recipients.has(socket.userId) || socket.readyState !== OPEN) continue;

    const payload = typeof event === "function" ? event(socket.userId) : event;
    later(() => socket.deliver(payload));
  }
}

/**
 * Registra quem grava a confirmação de entrega: `handler(userId, messageId)`.
 * Chamado pelo mock de cliente do Chat (SPEC-025); `null` desliga.
 */
export function setMockDeliveryConfirmationHandler(handler) {
  deliveryConfirmationHandler = handler;
}

/**
 * Entrega `receipt.updated` às conexões abertas do autor (SPEC-025, FR-007),
 * com um destinatário por evento e as mensagens em lotes de até 100.
 * `items`: `{ messageId, seq, deliveryStatus, deliveredAt, readAt? }`.
 */
export function publishMockReceiptUpdated(authorId, { conversationId, recipientId, items }) {
  for (let start = 0; start < items.length; start += RECEIPT_ITEMS_PER_EVENT) {
    publishMockRealtimeEvent(
      [authorId],
      buildMockRealtimeEvent(REALTIME_EVENT.RECEIPT_UPDATED, {
        conversationId,
        recipientId,
        items: items.slice(start, start + RECEIPT_ITEMS_PER_EVENT),
      }),
    );
  }
}

/** Fecha as conexões de um colaborador com `connection.closing` (inativação, prazo). */
export function closeMockRealtimeConnections(userId, reason) {
  for (const socket of [...sockets]) {
    if (socket.userId === userId) socket.closeWithReason(reason);
  }
}

/** Derruba todas as conexões sem aviso, para simular a queda. */
export function simulateMockRealtimeDrop() {
  for (const socket of [...sockets]) socket.drop();
}

/** Quantas conexões abertas existem, de um colaborador ou de todos. */
export function countMockRealtimeConnections(userId) {
  return [...sockets].filter(
    (socket) => socket.readyState === OPEN && (userId === undefined || socket.userId === userId),
  ).length;
}

/** Volta ao estado inicial. Só para os testes automatizados. */
export function resetMockRealtime() {
  for (const socket of [...sockets]) clearTimeout(socket.expiryTimer);
  tickets = new Map();
  sockets = new Set();
  eventSequence = 0;
  deliveryConfirmationHandler = null;
}
