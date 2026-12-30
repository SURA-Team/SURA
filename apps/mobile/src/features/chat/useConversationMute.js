import { useCallback, useEffect, useMemo, useState } from "react";
import { AppState } from "react-native";
import { muteConversation, unmuteConversation } from "@/services/chat/chat-service";
import { REALTIME_EVENT } from "@/services/chat/chat-types";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { activeMuteOf } from "./unread-counters-model";

/** Maior atraso aceito por `setTimeout` (cerca de 24,8 dias). */
const MAX_TIMER_DELAY_MS = 2 ** 31 - 1;

const DEFAULT_DEPS = Object.freeze({
  muteConversation: (...args) => muteConversation(...args),
  unmuteConversation: (...args) => unmuteConversation(...args),
  subscribeEvents: (listener) => realtimeClient.subscribeEvents(listener),
  now: () => Date.now(),
  setTimer: (callback, delay) => setTimeout(callback, delay),
  clearTimer: (timer) => clearTimeout(timer),
});

/**
 * Silêncio da conversa aberta (SPEC-028, T021; cenários 3.1, 3.5, 3.6 e 3.7;
 * CHAT 28.05 a 28.07).
 *
 * - O silêncio vem de `conversation.mute` (`getConversation`), a cada resposta
 *   que a tela recebe.
 * - `muteFor(duration)` chama `muteConversation` e guarda o prazo devolvido
 *   pelo servidor; `unmute()` chama `unmuteConversation` ("Ativar avisos").
 *   A recusa volta a quem chamou, para a tela avisar, e o estado não muda.
 * - `notificationState.updated` da conversa, vindo de outro aparelho da
 *   pessoa, troca o silêncio (FR-008).
 * - No fim do prazo, a conversa volta sem silêncio, sem ação da pessoa; o
 *   servidor também deixa de devolvê-lo (pesquisa, R1).
 *
 * @param {string} conversationId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ conversation?: object, deps?: object }} [options]
 * @returns {{ mute: object | null, isMuted: boolean, muteFor: Function, unmute: Function }}
 */
export default function useConversationMute(conversationId, context, options = {}) {
  const { conversation } = options;
  const deps = useMemo(() => ({ ...DEFAULT_DEPS, ...options.deps }), [options.deps]);
  const [mute, setMute] = useState(() => conversation?.mute ?? null);
  // A hora fica no estado: o React Compiler só refaz a conta do silêncio quando algo que ela
  // recebe muda.
  const [now, setNow] = useState(deps.now);

  // A conversa buscada de novo traz o silêncio do servidor (ajuste durante a
  // renderização, sem efeito).
  const [source, setSource] = useState(conversation);
  if (conversation !== source) {
    setSource(conversation);
    if (conversation?.id === conversationId) setMute(conversation.mute ?? null);
  }

  useEffect(
    () =>
      deps.subscribeEvents((event) => {
        if (event?.type !== REALTIME_EVENT.NOTIFICATION_STATE_UPDATED) return;
        if (event.data?.conversationId !== conversationId) return;

        setMute(event.data.mute ?? null);
      }),
    [conversationId, deps],
  );

  const current = activeMuteOf(mute, now);

  useEffect(() => {
    const until = current?.until ? Date.parse(current.until) : NaN;
    if (!Number.isFinite(until)) return undefined;

    const timer = deps.setTimer(
      () => setNow(deps.now()),
      Math.min(Math.max(until - deps.now(), 0), MAX_TIMER_DELAY_MS),
    );

    return () => deps.clearTimer(timer);
  }, [current?.until, deps, now]);

  // No Android, o temporizador para enquanto o celular dorme: na volta, a hora é lida de novo.
  useEffect(() => {
    const subscription = AppState.addEventListener("change", (state) => {
      if (state === "active") setNow(deps.now());
    });

    return () => subscription?.remove?.();
  }, [deps]);

  const muteFor = useCallback(
    async (duration) => {
      const result = await deps.muteConversation(conversationId, { duration }, context);
      setMute(result ?? null);

      return result;
    },
    [context, conversationId, deps],
  );

  const unmute = useCallback(async () => {
    await deps.unmuteConversation(conversationId, context);
    setMute(null);
  }, [context, conversationId, deps]);

  return { mute: current, isMuted: Boolean(current), muteFor, unmute };
}
