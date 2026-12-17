import { useCallback, useEffect, useState } from "react";
import { getMessageInfo } from "@/services/chat/chat-service";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import { LOAD_FAILURE, loadFailureOf } from "./conversation-presentation";
import { applyReceiptToMessageInfo } from "./message-info-model";
import useRealtimeStatus from "./useRealtimeStatus";

/** Situação da tela "Informações da mensagem" (SPEC-025, T048). */
export const MESSAGE_INFO_STATUS = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
  OFFLINE: "offline",
});

/**
 * "Informações da mensagem" (SPEC-025, história 2; pesquisa, R8 e R9):
 *
 * - carrega `getMessageInfo` ao abrir; enquanto não há resposta, `loading`
 *   (CHAT 25.06);
 * - na falha, `error` com "Tentar de novo" (CHAT 25.10, DEC-054 q1), ou
 *   `offline` quando o pedido não chegou ao servidor ou a conexão está fora
 *   (CHAT 25.12, DEC-054 q2);
 * - com a lista já carregada e sem conexão, a lista fica na tela e
 *   `showsOfflineNotice` liga o aviso (CHAT 25.11). Ao reconectar e ao voltar
 *   ao primeiro plano, a lista é buscada de novo;
 * - `receipt.updated` da mensagem atualiza a linha de quem recebeu ou leu
 *   (cenário 2.2).
 *
 * Nada fica guardado no aparelho (DEC-017 q4).
 *
 * @param {string} conversationId
 * @param {string} messageId
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 */
export default function useMessageInfo(conversationId, messageId, context) {
  const { isOffline } = useRealtimeStatus();
  const [attempt, setAttempt] = useState(0);
  // `attempt` da resposta guardada: o erro só vale para a busca atual, e uma
  // nova busca da mesma mensagem mantém a lista na tela (CHAT 25.11).
  const [state, setState] = useState({ key: null, attempt: -1, info: null, error: null });
  const key = `${conversationId}|${messageId}`;

  useEffect(() => {
    let isActive = true;

    getMessageInfo(conversationId, messageId, context).then(
      (info) => {
        if (isActive) setState({ key, attempt, info, error: null });
      },
      (error) => {
        if (isActive) {
          setState((current) => ({ key, attempt, info: current.key === key ? current.info : null, error }));
        }
      },
    );

    return () => {
      isActive = false;
    };
  }, [attempt, context, conversationId, key, messageId]);

  const reload = useCallback(() => setAttempt((current) => current + 1), []);

  // Ao reconectar e ao voltar ao primeiro plano (pesquisa, R9).
  useEffect(() => realtimeClient.subscribeResync(reload), [reload]);

  useEffect(
    () =>
      realtimeClient.subscribeReceiptUpdated((receipt) => {
        setState((current) => {
          const info = applyReceiptToMessageInfo(current.info, receipt);

          return info === current.info ? current : { ...current, info };
        });
      }),
    [],
  );

  const info = state.key === key ? state.info : null;
  const error = state.key === key && state.attempt === attempt ? state.error : null;
  const failedOffline = loadFailureOf(error) === LOAD_FAILURE.OFFLINE;

  let status = MESSAGE_INFO_STATUS.LOADING;
  if (info) status = MESSAGE_INFO_STATUS.READY;
  else if (error) status = failedOffline || isOffline ? MESSAGE_INFO_STATUS.OFFLINE : MESSAGE_INFO_STATUS.ERROR;

  return {
    status,
    info,
    error,
    showsOfflineNotice: Boolean(info) && (isOffline || failedOffline),
    reload,
  };
}
