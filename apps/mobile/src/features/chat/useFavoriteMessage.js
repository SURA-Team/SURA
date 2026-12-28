import { useCallback, useMemo } from "react";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { favoriteMessage, unfavoriteMessage } from "@/services/chat/saved-messages-service";
import { withFavorite } from "./saved-messages-model";
import useRealtimeStatus from "./useRealtimeStatus";

// Favoritar e desfavoritar (SPEC-034, T050; cenários 2.1 e 2.4; CHAT 34.18).
//
// - A marcação muda na tela na hora (atualização otimista) e volta atrás se o
//   servidor recusar ou a requisição falhar; o erro segue para quem chamou,
//   para a tela avisar.
// - Sem conexão, marcar e desmarcar ficam indisponíveis, sem fila: nada do
//   Chat fica guardado no aparelho (DEC-017 q4; pesquisa, R14).
// - Um segundo toque na mesma mensagem, com a primeira chamada ainda em curso,
//   é ignorado. As operações são idempotentes (pesquisa, R1 e R6).

const DEFAULT_DEPS = Object.freeze({
  favoriteMessage: (...args) => favoriteMessage(...args),
  unfavoriteMessage: (...args) => unfavoriteMessage(...args),
  isOffline: () => Boolean(realtimeClient.getSnapshot()?.isOffline),
});

/**
 * Cria `setFavorite({ conversationId, messageId, favorite, apply, revert })`:
 * chama `apply()`, depois o serviço, e `revert()` na falha, rejeitando com o
 * erro do serviço. Resolve `true` quando a marcação foi gravada e `false`
 * quando nada foi feito (sem conexão ou chamada da mesma mensagem em curso).
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ deps?: object }} [options]
 */
export function createFavoriteToggle(context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const inFlight = new Set();

  return async function setFavorite({ conversationId, messageId, favorite, apply, revert }) {
    if (deps.isOffline() || inFlight.has(messageId)) return false;

    inFlight.add(messageId);
    apply?.();
    try {
      if (favorite) await deps.favoriteMessage(conversationId, messageId, context);
      else await deps.unfavoriteMessage(conversationId, messageId, context);

      return true;
    } catch (error) {
      revert?.();
      throw error;
    } finally {
      inFlight.delete(messageId);
    }
  };
}

/**
 * Favorita da conversa aberta: `{ canMark, setFavorite }`. `patchMessage` é o
 * de `useConversationMessages`, que troca o `viewerMarks` da mensagem na lista.
 * `setFavorite(message, favorite)` segue `createFavoriteToggle`.
 *
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {(id: string, patch: Function) => boolean} patchMessage
 */
export default function useFavoriteMessage(conversationId, context, patchMessage) {
  const { isOffline } = useRealtimeStatus();
  const toggle = useMemo(() => createFavoriteToggle(context), [context]);

  const setFavorite = useCallback(
    (message, favorite) =>
      toggle({
        conversationId,
        messageId: message?.id,
        favorite,
        apply: () => patchMessage(message.id, (current) => withFavorite(current, favorite)),
        revert: () => patchMessage(message.id, (current) => withFavorite(current, !favorite)),
      }),
    [conversationId, patchMessage, toggle],
  );

  return { canMark: !isOffline, setFavorite };
}
