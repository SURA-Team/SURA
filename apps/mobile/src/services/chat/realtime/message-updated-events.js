import { MESSAGE_CHANGE_REALTIME_EVENT } from "../message-change-types";

// Despacho de `message.updated` (SPEC-031, T021; pesquisa, R6): entrega a
// mensagem alterada, já no formato de `Message`, a quem assinou. A troca na
// conversa aberta e a prévia da lista ficam em `useConversationMessages` e
// `useConversationPages`. Arquivo próprio para o cliente em tempo real, que a
// SPEC-034 também muda, ganhar só uma entrada (plano, "Arquivos divididos com a
// SPEC-032 e a SPEC-034").

/**
 * Assina `message.updated` num conjunto de ouvintes de eventos do cliente em
 * tempo real. `listener` recebe `message` (`Message`). Devolve a função que
 * cancela.
 *
 * @param {Set<(event: object) => void>} eventListeners
 * @param {(message: object) => void} listener
 */
export function subscribeMessageUpdated(eventListeners, listener) {
  const handler = (event) => {
    if (event?.type !== MESSAGE_CHANGE_REALTIME_EVENT.MESSAGE_UPDATED) return;

    const message = event.data?.message;
    if (!message?.id || !message.conversationId) return;

    listener(message);
  };

  eventListeners.add(handler);

  return () => eventListeners.delete(handler);
}
