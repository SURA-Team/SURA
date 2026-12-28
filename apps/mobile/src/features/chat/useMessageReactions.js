import { useCallback } from "react";
import { removeMessageReaction, setMessageReaction } from "@/services/chat/reactions-service";
import { reactionToggleOf, withMyReaction } from "./reaction-model";

// Reagir, trocar e retirar (SPEC-030, T026; cenários 1.1, 1.2 e 1.5).
//
// A tela mostra a mudança na hora (`withMyReaction`) e depois aplica o que o
// servidor devolve: no `PUT`, as reações da mensagem como o colaborador as vê;
// no `DELETE`, que responde sem corpo, fica a mudança local. O evento
// `message.reactionsUpdated` corrige a contagem com as reações dos outros.
//
// Na recusa, a reação volta ao que era. 409 (conversa só leitura) e 404
// (mensagem excluída, conversa que não é mais dele) vão para `onRefused`, para a
// tela buscar a conversa de novo.

const DEFAULT_DEPS = Object.freeze({ setMessageReaction, removeMessageReaction });

/**
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context
 * @param {(id: string, patch: Function | object) => boolean} patchMessage de `useConversationMessages`.
 * @param {{ onRefused?: (error: Error) => void, deps?: object }} [options]
 * @returns {{ toggle: (message: object, emoji: string) => Promise<void>, remove: (message: object) => Promise<void> }}
 */
export default function useMessageReactions(conversationId, context, patchMessage, { onRefused, deps } = {}) {
  const services = deps ?? DEFAULT_DEPS;

  const apply = useCallback(
    async (message, emoji) => {
      const previous = message.reactions;
      patchMessage(message.id, (current) => withMyReaction(current, emoji));

      try {
        if (emoji) {
          const saved = await services.setMessageReaction(conversationId, message.id, emoji, context);
          patchMessage(message.id, (current) => withServerReactions(current, saved));
        } else {
          await services.removeMessageReaction(conversationId, message.id, context);
        }
      } catch (error) {
        patchMessage(message.id, (current) => withPrevious(current, previous));
        if (error?.status === 404 || error?.status === 409) onRefused?.(error);
      }
    },
    [conversationId, context, patchMessage, services, onRefused],
  );

  const toggle = useCallback(
    (message, emoji) => {
      if (!message?.id || message.deletion) return Promise.resolve();
      const { action } = reactionToggleOf(message, emoji);

      return apply(message, action === "remove" ? null : emoji);
    },
    [apply],
  );

  const remove = useCallback((message) => (message?.id ? apply(message, null) : Promise.resolve()), [apply]);

  return { toggle, remove };
}

function withServerReactions(current, saved) {
  if (!current || current.deletion) return current;
  if (saved?.reactions?.length) return { ...current, reactions: saved.reactions };

  const { reactions: _removed, ...rest } = current;
  return rest;
}

function withPrevious(current, previous) {
  if (!current) return current;
  if (previous?.length) return { ...current, reactions: previous };

  const { reactions: _removed, ...rest } = current;
  return rest;
}
