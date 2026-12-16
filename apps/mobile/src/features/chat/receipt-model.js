// Status de envio, entrega e leitura das mensagens próprias (SPEC-025, T033;
// pesquisa, R13). O aplicativo mostra o `deliveryStatus` que o servidor
// calcula e não deduz o status por conta própria (princípio VIII).

/**
 * A mensagem de `message.updated` (SPEC-031) com o `deliveryStatus` que a da
 * tela já tinha: o evento não traz o campo, e a edição não muda o status. A
 * excluída não mostra mais o status. Devolve `message` como veio quando não há
 * o que manter.
 *
 * @param {object[]} messages as da tela.
 * @param {object} message a que chegou.
 */
export function keepDeliveryStatus(messages, message) {
  if (!message || message.deletion || message.deliveryStatus) return message;

  const current = messages.find((item) => item.id === message.id);

  return current?.deliveryStatus ? { ...message, deliveryStatus: current.deliveryStatus } : message;
}

/**
 * Troca o `deliveryStatus` das mensagens citadas em `receipt.updated`
 * (`items[]` com `messageId` e `deliveryStatus`). A mensagem que não está na
 * lista e a excluída, que não mostra mais o status (caso de borda da SPEC-031),
 * ficam como estão. Devolve a mesma lista quando nada muda.
 *
 * @param {object[]} messages
 * @param {{ messageId: string, deliveryStatus: string }[]} [items]
 */
export function applyReceiptItems(messages, items) {
  const statusById = new Map();
  for (const item of items ?? []) {
    if (item?.messageId && item.deliveryStatus) statusById.set(item.messageId, item.deliveryStatus);
  }
  if (statusById.size === 0) return messages;

  let changed = false;
  const next = messages.map((message) => {
    const deliveryStatus = statusById.get(message.id);
    if (!deliveryStatus || message.deletion || message.deliveryStatus === deliveryStatus) return message;

    changed = true;
    return { ...message, deliveryStatus };
  });

  return changed ? next : messages;
}
