// A conversa de onde a busca foi aberta (AJUSTE-006). Na conversa 1 pra 1, o título é o
// nome do colega, e o nome não vai no endereço, como em `assign-target.js`. Ele fica
// aqui, em memória, até a busca ser aberta de outra conversa.

let origin = null;

/** Guarda `{ id, title }` da conversa. */
export function setSearchOrigin(conversation) {
  origin = conversation;
}

/** A conversa guardada, se for a da rota; `null` depois de recarregar a página. */
export function searchOriginOf(id) {
  return origin?.id === id ? origin : null;
}
