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

  return current?.deliveryStatus
    ? { ...message, deliveryStatus: current.deliveryStatus, ...readCountsOf(current) }
    : message;
}

/**
 * `readCount` e `recipientsCount` do item ou da mensagem, quando vieram
 * (DEC-085 q1: só para o autor, só no grupo).
 */
function readCountsOf(source) {
  if (!Number.isInteger(source?.readCount) || !Number.isInteger(source?.recipientsCount)) return {};

  return { readCount: source.readCount, recipientsCount: source.recipientsCount };
}

/**
 * Troca o `deliveryStatus` das mensagens citadas em `receipt.updated`
 * (`items[]` com `messageId` e `deliveryStatus`) e, no grupo, `readCount` e
 * `recipientsCount` (DEC-085 q1). A mensagem que não está na
 * lista e a excluída, que não mostra mais o status (caso de borda da SPEC-031),
 * ficam como estão. Devolve a mesma lista quando nada muda.
 *
 * @param {object[]} messages
 * @param {{ messageId: string, deliveryStatus: string, readCount?: number, recipientsCount?: number }[]} [items]
 */
export function applyReceiptItems(messages, items) {
  const itemById = new Map();
  for (const item of items ?? []) {
    if (item?.messageId && item.deliveryStatus) itemById.set(item.messageId, item);
  }
  if (itemById.size === 0) return messages;

  let changed = false;
  const next = messages.map((message) => {
    const item = itemById.get(message.id);
    if (!item || message.deletion) return message;

    const counts = readCountsOf(item);
    const same =
      message.deliveryStatus === item.deliveryStatus &&
      Object.entries(counts).every(([key, value]) => message[key] === value);
    if (same) return message;

    changed = true;
    return { ...message, deliveryStatus: item.deliveryStatus, ...counts };
  });

  return changed ? next : messages;
}
