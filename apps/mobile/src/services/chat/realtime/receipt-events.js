import { CONFIRM_DELIVERY_ACTION, REALTIME_EVENT } from "../chat-types";

// Recibos de entrega e leitura no cliente em tempo real (SPEC-025, T032;
// pesquisa, R1 e R13), pelo Contrato WebSocket do Chat. Arquivo próprio para o
// cliente em tempo real, que outras specs também mudam, ganhar só duas
// entradas, como `message-updated-events.js` da SPEC-031.
//
// - `confirmDelivery`: a cada `message.created` de outro autor, o aparelho
//   confirma a entrega pela própria conexão, mesmo sem interação do
//   colaborador. A mensagem não passa pela Auth API e não renova a sessão
//   (ADR-005; ADR-062, item 1). A própria mensagem nunca é confirmada.
// - `receipt.updated`: entregue às telas que assinaram, só com os itens.

/**
 * A mensagem `confirmDelivery` do evento, já em texto, ou `null` quando não há
 * o que confirmar (outro evento, mensagem sem `id` ou do próprio colaborador).
 *
 * @param {object} event evento recebido pela conexão.
 * @param {string} [viewerId] quem está conectado.
 */
export function deliveryConfirmationOf(event, viewerId) {
  if (event?.type !== REALTIME_EVENT.MESSAGE_CREATED) return null;

  const message = event.data?.message;
  if (!message?.id || !message.author?.id || message.author.id === viewerId) return null;

  return JSON.stringify({ action: CONFIRM_DELIVERY_ACTION, messageId: message.id });
}

/**
 * Assina `receipt.updated` num conjunto de ouvintes de eventos do cliente em
 * tempo real. `listener` recebe `{ conversationId, recipientId, items }`.
 * Devolve a função que cancela.
 *
 * @param {Set<(event: object) => void>} eventListeners
 * @param {(receipt: { conversationId: string, recipientId: string, items: object[] }) => void} listener
 */
export function subscribeReceiptUpdated(eventListeners, listener) {
  const handler = (event) => {
    if (event?.type !== REALTIME_EVENT.RECEIPT_UPDATED) return;

    const data = event.data;
    if (!data?.conversationId || !Array.isArray(data.items)) return;

    listener(data);
  };

  eventListeners.add(handler);

  return () => eventListeners.delete(handler);
}
