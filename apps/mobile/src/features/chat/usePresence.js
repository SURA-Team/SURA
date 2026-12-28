import { useFocusEffect } from "expo-router";
import { useCallback, useMemo, useRef, useSyncExternalStore } from "react";
import { presenceStore, visiblePresenceOf } from "@/features/chat/presence-store";
import { PRESENCE_SUBSCRIPTION_MAX } from "@/services/chat/chat-types";

/**
 * Presença dos colegas mostrados na tela (SPEC-027, T019; pesquisa, R8).
 *
 * Assina só enquanto a tela está em foco e no máximo 100 colegas, os da página
 * exibida. Devolve `presenceOf(userId)`: `"online"`, `"away"` ou `null`, sem
 * indicador, para quem vem `hidden`, para quem ainda não chegou e para todos
 * com a conexão fora de `open` (CHAT 27.07).
 *
 * @param {string[]} userIds
 * @param {{ enabled?: boolean }} [options] `enabled: false` não assina, como no
 *   detalhe do canal (FR-005b, CHAT 27.05).
 */
export default function usePresence(userIds, { enabled = true } = {}) {
  const owner = useRef(Symbol("presenca")).current;
  // Em ordem fixa: a lista de conversas muda de ordem a cada mensagem, e os mesmos colegas
  // não precisam de outra assinatura.
  const key = useMemo(
    () =>
      [...new Set((userIds ?? []).filter(Boolean))]
        .slice(0, PRESENCE_SUBSCRIPTION_MAX)
        .sort()
        .join("\n"),
    [userIds],
  );

  useFocusEffect(
    useCallback(() => {
      if (!enabled || !key) return undefined;

      presenceStore.claim(owner, key.split("\n"));
      return () => presenceStore.release(owner);
    }, [enabled, key, owner]),
  );

  const snapshot = useSyncExternalStore(
    presenceStore.subscribe,
    presenceStore.getSnapshot,
    presenceStore.getSnapshot,
  );

  return useCallback(
    (userId) => (enabled && snapshot.open ? visiblePresenceOf(snapshot.statuses.get(userId)) : null),
    [enabled, snapshot],
  );
}
