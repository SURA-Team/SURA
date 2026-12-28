import { REACTIONS_REALTIME_EVENT } from "../chat-types";

// Despacho de `message.reactionsUpdated` (SPEC-030, T026; pesquisa, R2):
// entrega as reações novas de uma mensagem, de qualquer conversa, a quem
// assinou. A troca na conversa aberta fica em `useConversationMessages`, com
// `applyReactionsEvent` de `reaction-model.js`. Arquivo próprio, como os das
// outras specs, para o cliente em tempo real ganhar só uma entrada.

/**
 * Assina `message.reactionsUpdated` num conjunto de ouvintes de eventos do
 * cliente em tempo real. `listener` recebe `{ conversationId, messageId,
 * reactions, actor }`. Devolve a função que cancela.
 *
 * @param {Set<(event: object) => void>} eventListeners
 * @param {(data: object) => void} listener
 */
export function subscribeReactionsUpdated(eventListeners, listener) {
  const handler = (event) => {
    if (event?.type !== REACTIONS_REALTIME_EVENT.REACTIONS_UPDATED) return;

    const data = event.data;
    if (!data?.conversationId || !data.messageId || !Array.isArray(data.reactions) || !data.actor) return;

    listener(data);
  };

  eventListeners.add(handler);

  return () => eventListeners.delete(handler);
}
