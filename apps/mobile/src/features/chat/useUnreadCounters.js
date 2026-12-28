import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getChatUnreadSummary } from "@/services/chat/chat-service";
import { REALTIME_EVENT } from "@/services/chat/chat-types";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { isConversationOpen } from "./open-conversation";
import { applyUnreadCounts, recordArrival } from "./unread-counters-model";

const DEFAULT_DEPS = Object.freeze({
  getChatUnreadSummary: (...args) => getChatUnreadSummary(...args),
  subscribeEvents: (listener) => realtimeClient.subscribeEvents(listener),
  subscribeResync: (listener) => realtimeClient.subscribeResync(listener),
  isConversationOpen: (conversationId) => isConversationOpen(conversationId),
  now: () => Date.now(),
});

/**
 * Contadores de não lidas da lista de conversas (SPEC-028, T014; cenários 1.1
 * a 1.4; CHAT 28.01 e 28.09).
 *
 * - O total vem de `getChatUnreadSummary`, buscado a cada foco e de novo ao
 *   reconectar e ao voltar ao primeiro plano (`subscribeResync`).
 * - `message.created` de outro autor numa conversa fechada soma 1 na linha e,
 *   se a conversa está na lista e não está silenciada, no total. A conversa
 *   fora da lista (Solicitações) não soma: o número dela é o de
 *   `getConversationRequestsSummary` (SPEC-023).
 * - `notificationState.updated` troca o contador e o silêncio da conversa e o
 *   total, com os valores do servidor.
 * - Sem conexão, fica o último valor conhecido; nada vai para o aparelho
 *   (DEC-017 q4). Sem resposta do total, ele fica em zero, e a lista não
 *   depende dele.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {object[]} items as linhas como o servidor as devolveu, antes do que
 *   chegou em tempo real (`useConversationPages`).
 * @returns {{ items: object[], unreadTotal: number, reload: () => void }}
 */
export default function useUnreadCounters(context, items, options = {}) {
  const deps = useMemo(() => ({ ...DEFAULT_DEPS, ...options.deps }), [options.deps]);
  const [arrivals, setArrivals] = useState(() => new Map());
  const [states, setStates] = useState(() => new Map());
  // `counted` conta as mensagens somadas ao total desde o início; o total é a
  // base do servidor mais o que foi somado depois do pedido que a trouxe.
  const [total, setTotal] = useState({ base: 0, baseCounted: 0, counted: 0 });
  const totalRef = useRef(total);
  const arrivalsRef = useRef(arrivals);

  const counted = useMemo(
    () => applyUnreadCounts(items ?? [], { arrivals, states, now: deps.now() }),
    [arrivals, deps, items, states],
  );
  const countedRef = useRef(counted);
  useEffect(() => {
    countedRef.current = counted;
  }, [counted]);

  const updateTotal = useCallback((change) => {
    totalRef.current = { ...totalRef.current, ...change(totalRef.current) };
    setTotal(totalRef.current);
  }, []);

  // Respostas de uma tela que já saiu são descartadas.
  const activeRef = useRef(true);
  useEffect(() => {
    activeRef.current = true;
    return () => {
      activeRef.current = false;
    };
  }, []);

  const load = useCallback(() => {
    const requestedAt = totalRef.current.counted;

    deps.getChatUnreadSummary(context).then(
      (summary) => {
        if (!activeRef.current || !Number.isFinite(summary?.unreadTotal)) return;
        updateTotal(() => ({ base: summary.unreadTotal, baseCounted: requestedAt }));
      },
      // Sem resposta, fica o último valor conhecido (CHAT 28.09).
      () => {},
    );
  }, [context, deps, updateTotal]);

  useFocusEffect(load);

  useEffect(() => {
    const viewerId = context?.userId;

    function handleMessage(message) {
      if (!message?.conversationId || message.author?.id === viewerId) return;
      if (deps.isConversationOpen(message.conversationId)) return;

      const next = recordArrival(arrivalsRef.current, message.conversationId, message.seq);
      if (next === arrivalsRef.current) return;

      arrivalsRef.current = next;
      setArrivals(next);

      const item = countedRef.current.find((entry) => entry.id === message.conversationId);
      if (item && !item.mute && !item.viewer?.leftAt) {
        updateTotal((latest) => ({ counted: latest.counted + 1 }));
      }
    }

    function handleNotificationState(data) {
      if (!data?.conversationId) return;

      setStates((latest) => new Map(latest).set(data.conversationId, data));
      if (Number.isFinite(data.unreadTotal)) {
        updateTotal((latest) => ({ base: data.unreadTotal, baseCounted: latest.counted }));
      }
    }

    function handleEvent(event) {
      if (event?.type === REALTIME_EVENT.MESSAGE_CREATED) handleMessage(event.data?.message);
      if (event?.type === REALTIME_EVENT.NOTIFICATION_STATE_UPDATED) handleNotificationState(event.data);
    }

    const unsubscribers = [deps.subscribeEvents(handleEvent), deps.subscribeResync(load)];

    return () => {
      for (const unsubscribe of unsubscribers) unsubscribe();
    };
  }, [context, deps, load, updateTotal]);

  return {
    items: counted,
    unreadTotal: Math.max(0, total.base + total.counted - total.baseCounted),
    reload: load,
  };
}
