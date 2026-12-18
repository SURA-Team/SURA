import { SAVED_MESSAGES_REALTIME_EVENT } from "../chat-types";

// Despacho de `conversation.pinnedMessagesUpdated` (SPEC-034, T014; pesquisa,
// R5): entrega a lista nova de fixadas a quem assinou aquela conversa. O
// tratamento da lista (topo da conversa, vencimento local) fica em
// `usePinnedMessages` (T033). Arquivo próprio para o cliente em tempo real, que
// a SPEC-031 também muda, ganhar só uma entrada (plano, "Arquivos divididos com
// a SPEC-031").

/**
 * Assina, num conjunto de ouvintes de eventos do cliente em tempo real, as
 * fixadas da conversa `conversationId`. `listener` recebe `pinnedMessages`, no
 * formato de `Conversation.pinnedMessages`. Devolve a função que cancela.
 *
 * @param {Set<(event: object) => void>} eventListeners
 * @param {string} conversationId
 * @param {(pinnedMessages: object[]) => void} listener
 */
export function subscribePinnedMessagesUpdated(eventListeners, conversationId, listener) {
  const handler = (event) => {
    if (event?.type !== SAVED_MESSAGES_REALTIME_EVENT.PINNED_MESSAGES_UPDATED) return;

    const data = event.data;
    if (data?.conversationId !== conversationId || !Array.isArray(data.pinnedMessages)) return;

    listener(data.pinnedMessages);
  };

  eventListeners.add(handler);

  return () => eventListeners.delete(handler);
}
