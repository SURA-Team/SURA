// Mensagens que chegaram pela conexão em tempo real (`message.created`), para
// a imagem da prévia de link esperar a interação do colaborador (SPEC-032,
// T067; N10; ADR-043, item 4): o pedido da imagem é autenticado e renova a
// sessão, então não pode sair sem interação.
//
// A marca fica fora da mensagem, num `WeakSet`, para não mudar o formato de
// `Message` que o resto do Chat usa. Nada fica guardado no aparelho (DEC-017
// q4): a marca some com a mensagem.

const arrivals = new WeakSet();

/** Marca a mensagem recebida pelo evento `message.created`. */
export function markArrivedByRealtime(message) {
  if (message && typeof message === "object") arrivals.add(message);
}

/** A mensagem chegou pela conexão em tempo real. */
export function arrivedByRealtime(message) {
  return Boolean(message && typeof message === "object" && arrivals.has(message));
}
