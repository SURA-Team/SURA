// Modelo das reações na tela (SPEC-030, T025; pesquisa, R1 e R2).
//
// - `Message.reactions` vem do servidor na ordem certa (maior contagem
//   primeiro), com `reactedByMe` de quem está vendo. O aplicativo não conta
//   reações: aplica o que o servidor devolve e o evento.
// - O evento `message.reactionsUpdated` traz as contagens sem `reactedByMe`;
//   `applyReactionsEvent` refaz a marca: de quem mudou pelo `actor`, dos outros
//   pela marca que a tela já tinha.
// - Cada pessoa tem uma reação por mensagem (cenário 1.5). Tocar no próprio
//   emoji retira (cenário 1.2); tocar em outro troca.

/** As reações rápidas da folha de ações, na ordem do CHAT 30.01. */
export const QUICK_REACTIONS = Object.freeze(["👍", "❤️", "😂", "😮", "🙏", "✅"]);

/**
 * A grade do seletor de emojis (CHAT 30.02), na ordem do frame, em 4 linhas de
 * 7. Lista própria, sem biblioteca (T027; decisão do Tech Lead de 2026-12-19):
 * o frame não tem busca nem categorias. O servidor aceita qualquer emoji
 * válido, e trocar a lista não muda o contrato.
 */
export const PICKER_EMOJIS = Object.freeze([
  "😀", "😂", "😍", "🥰", "😊", "😉", "😎",
  "🤩", "😮", "😢", "😡", "🙏", "👍", "👎",
  "👏", "🙌", "💪", "✅", "❤️", "🔥", "🎉",
  "⭐", "☕", "🛎️", "🧹", "🛏️", "🍽️", "🔑",
]);

/** O emoji da reação de quem está vendo, ou `null`. */
export function myReactionOf(message) {
  return message?.reactions?.find((item) => item.reactedByMe)?.emoji ?? null;
}

/**
 * O que fazer ao tocar num emoji: `{ action: "remove" }` quando é o da reação
 * de quem está vendo; senão `{ action: "set", emoji }`.
 */
export function reactionToggleOf(message, emoji) {
  return myReactionOf(message) === emoji ? { action: "remove" } : { action: "set", emoji };
}

/**
 * Aplica `message.reactionsUpdated` à mensagem de `data.messageId`. A excluída
 * não mostra reações (SPEC-031) e fica como está.
 *
 * @param {object} message
 * @param {{ messageId: string, reactions: { emoji: string, count: number }[],
 *   actor: { userId: string, emoji: string | null } }} data
 * @param {string} viewerId quem está vendo.
 */
export function applyReactionsEvent(message, data, viewerId) {
  if (!message || message.id !== data?.messageId || message.deletion) return message;

  const mine =
    data.actor?.userId === viewerId ? (data.actor.emoji ?? null) : myReactionOf(message);
  const reactions = (data.reactions ?? []).map(({ emoji, count }) => ({
    emoji,
    count,
    reactedByMe: emoji === mine,
  }));

  return withReactions(message, reactions);
}

/**
 * A mensagem com a reação de quem está vendo trocada por `emoji` (ou retirada,
 * com `null`), sem esperar o servidor: para o `DELETE`, que responde sem
 * corpo. A ordem segue a do servidor, com a contagem maior primeiro; o empate
 * fica na ordem que a tela já tinha.
 */
export function withMyReaction(message, emoji) {
  if (!message || message.deletion) return message;

  const mine = myReactionOf(message);
  if (mine === emoji) return message;

  const counts = (message.reactions ?? [])
    .map((item) => ({ ...item, count: item.emoji === mine ? item.count - 1 : item.count, reactedByMe: false }))
    .filter((item) => item.count > 0);
  if (emoji) {
    const current = counts.find((item) => item.emoji === emoji);
    if (current) {
      current.count += 1;
      current.reactedByMe = true;
    } else {
      counts.push({ emoji, count: 1, reactedByMe: true });
    }
  }
  const ordered = counts
    .map((item, index) => ({ item, index }))
    .sort((a, b) => b.item.count - a.item.count || a.index - b.index)
    .map(({ item }) => item);

  return withReactions(message, ordered);
}

/**
 * Junta as reações da mensagem que a tela já tinha à mensagem nova quando esta
 * vem sem o campo: o `message.updated` da edição (SPEC-031) não traz
 * `reactions`. A excluída fica sem.
 */
export function keepReactions(previous, next) {
  if (!next || next.deletion || next.reactions || !previous?.reactions?.length) return next;

  return { ...next, reactions: previous.reactions };
}

/** Texto acessível de uma reação da barra (CHAT 30.05). */
export function reactionAccessibilityLabel({ emoji, count, reactedByMe }) {
  const people = count === 1 ? "1 pessoa" : `${count} pessoas`;

  return reactedByMe ? `${emoji}, ${people}, inclusive você` : `${emoji}, ${people}`;
}

function withReactions(message, reactions) {
  if (reactions.length > 0) return { ...message, reactions };

  const { reactions: _removed, ...rest } = message;
  return rest;
}
