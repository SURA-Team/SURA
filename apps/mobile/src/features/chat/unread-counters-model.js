import { MUTE_DURATION } from "@/services/chat/chat-types";

// Contador de não lidas de cada linha da lista (SPEC-028, T014; pesquisa, R2 e
// R3). O servidor manda `unreadCount` e `mute` na lista e
// `notificationState.updated` quando a pessoa lê ou silencia; a mensagem nova
// não tem evento próprio: o aplicativo soma a partir de `message.created`
// (contrato WebSocket, `avisarEstadoDeNotificacao`). Tudo fica na memória da
// tela (DEC-017 q4).
//
// O ponto de partida de cada contagem é um `seq`: para a linha do servidor, o
// `lastSeq` dela; para o evento, `lastReadSeq + unreadCount` (a própria
// mensagem já avança a marca de leitura). As mensagens de outros que chegaram
// acima desse `seq` somam. Entre a linha e o evento, vale o de `seq` maior, e o
// evento, no empate, porque chegou depois da leitura.

/** O silêncio, se vale em `now`; senão, `null`. Sem `until`, só `always` vale. */
export function activeMuteOf(mute, now) {
  if (!mute?.duration) return null;
  if (mute.duration === MUTE_DURATION.ALWAYS) return mute;

  const until = Date.parse(mute.until);

  return Number.isFinite(until) && until > now ? mute : null;
}

/**
 * Guarda o `seq` de uma mensagem de outro autor que chegou numa conversa
 * fechada. Devolve o mesmo mapa quando o `seq` já estava lá.
 *
 * @param {Map<string, Set<number>>} arrivals
 */
export function recordArrival(arrivals, conversationId, seq) {
  if (!Number.isFinite(seq) || arrivals.get(conversationId)?.has(seq)) return arrivals;

  const next = new Map(arrivals);
  next.set(conversationId, new Set([...(arrivals.get(conversationId) ?? []), seq]));

  return next;
}

function countAbove(seqs, base) {
  let count = 0;
  for (const seq of seqs ?? []) if (seq > base) count += 1;

  return count;
}

/** `{ unreadCount, mute }` de uma linha do servidor, com o que chegou depois. */
export function unreadStateOf(item, { arrivals, states, now }) {
  if (item.viewer?.leftAt) return { unreadCount: 0, mute: null };

  const seqs = arrivals.get(item.id);
  const state = states.get(item.id);
  const itemBase = item.lastSeq ?? 0;
  const stateBase = state ? (state.lastReadSeq ?? 0) + (state.unreadCount ?? 0) : -1;

  if (state && stateBase >= itemBase) {
    return {
      unreadCount: (state.unreadCount ?? 0) + countAbove(seqs, stateBase),
      mute: activeMuteOf(state.mute, now),
    };
  }

  return {
    unreadCount: (item.unreadCount ?? 0) + countAbove(seqs, itemBase),
    mute: activeMuteOf(item.mute, now),
  };
}

/**
 * As linhas do servidor com `unreadCount` e `mute` atualizados. `mute` sai da
 * linha quando não vale mais.
 *
 * @param {object[]} items `ConversationSummary` do servidor.
 * @param {{ arrivals: Map<string, Set<number>>, states: Map<string, object>, now: number }} live
 */
export function applyUnreadCounts(items, live) {
  return items.map((item) => {
    const { unreadCount, mute } = unreadStateOf(item, live);
    const { mute: _previous, ...rest } = item;

    return mute ? { ...rest, unreadCount, mute } : { ...rest, unreadCount };
  });
}
