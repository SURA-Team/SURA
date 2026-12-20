import { insertBySeq } from "./message-model";
import { replaceMessageById } from "./message-change-model";
import { keepReactions } from "./reaction-model";
import { keepDeliveryStatus } from "./receipt-model";
import { keepViewerMarks } from "./saved-messages-model";

/**
 * Thread de uma mensagem (SPEC-030, história 3; pesquisa R5; plano, N6 e N7).
 *
 * A thread tem o próprio armazém, separado da lista principal: a mensagem que a
 * abre (`root`) e as respostas, da mais antiga para a mais recente. As
 * respostas chegam por `message.created` com `threadRootId`, e a raiz volta por
 * `message.updated` com `thread.replyCount` novo. A contagem vem do servidor.
 */

/** A resposta que chegou entra na thread de `rootId`, na posição do `seq`, sem repetir. */
export function applyThreadCreated(items, message, rootId) {
  if (!message || message.threadRootId !== rootId) return items;
  if (items.some((item) => item.id === message.id)) return items;

  return insertBySeq(items, message);
}

/**
 * `message.updated` na thread: troca a raiz ou a resposta pelo `id`. Devolve
 * `{ root, items }`, os mesmos objetos quando nada mudou.
 */
export function applyThreadUpdated({ root, items }, message) {
  if (!message?.id) return { root, items };
  // O evento não traz o que é de quem vê (status de entrega, marcações e
  // reações): fica o que a tela já tinha, como na lista principal.
  const keep = (known) => keepReactions(known, keepViewerMarks(known, keepDeliveryStatus([known], message)));
  if (root && message.id === root.id) {
    return { root: keep(root), items };
  }
  const known = items.find((item) => item.id === message.id);
  if (!known) return { root, items };

  return { root, items: replaceMessageById(items, keep(known)) };
}

/** Quantidade de respostas da mensagem que abre a thread (CHAT 30.15), ou 0. */
export function replyCountOf(message) {
  const count = message?.thread?.replyCount;

  return Number.isInteger(count) && count > 0 ? count : 0;
}
