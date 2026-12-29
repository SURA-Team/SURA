// A conversa de onde a busca foi aberta (AJUSTE-006). Na conversa 1 pra 1, o título é o
// nome do colega, e o nome não vai no endereço, como em `assign-target.js`. Ele fica
// aqui, só em memória, e some no fim da sessão.

let origin = null;

/** Guarda `{ id, title }` da conversa. */
export function setSearchOrigin(conversation) {
  origin = conversation;
}

/** A conversa guardada, se for a da rota; `null` depois de recarregar a página. */
export function searchOriginOf(id) {
  return origin?.id === id ? origin : null;
}

// O texto digitado na lista de conversas (AJUSTE-038). Pode ser o nome de um colega: por
// isso, também não vai no endereço.
let typedText = "";

/** Guarda o texto com que a busca vai abrir. */
export function setSearchText(text) {
  typedText = text;
}

/** O texto guardado; vazio depois de recarregar a página. */
export function searchTextFromList() {
  return typedText;
}

/** Esquece a conversa e o texto, no fim da sessão: outra pessoa pode entrar depois. */
export function clearSearchOrigin() {
  origin = null;
  typedText = "";
}
