import { useEffect, useState } from "react";
import useServiceContext from "@/features/users/useServiceContext";
import {
  getMessageReference,
  MESSAGE_REFERENCE_STATE,
} from "@/services/chat/task-notices-service";

/** Situação da mensagem de origem para quem abre a tarefa (SPEC-030, T080). */
export const SOURCE_REFERENCE = Object.freeze({
  LOADING: "loading",
  AVAILABLE: "available",
  DELETED: "deleted",
  REMOVED: "removed",
  // HTTP 404: a pessoa não participa da conversa ou a mensagem está fora do que ela vê.
  NO_ACCESS: "noAccess",
  // Sem conexão ou sem resposta: só o texto, sem link.
  UNAVAILABLE: "unavailable",
});

const BY_STATE = Object.freeze({
  [MESSAGE_REFERENCE_STATE.AVAILABLE]: SOURCE_REFERENCE.AVAILABLE,
  [MESSAGE_REFERENCE_STATE.DELETED]: SOURCE_REFERENCE.DELETED,
  [MESSAGE_REFERENCE_STATE.REMOVED]: SOURCE_REFERENCE.REMOVED,
});

/**
 * Consulta `getMessageReference` para a origem da tarefa (N10): a mensagem existe
 * para quem pergunta e em que situação, sem o conteúdo. Devolve `{ status, seq }`;
 * `seq` só com `available`, para abrir a conversa nela.
 */
export default function useMessageReference(source) {
  const context = useServiceContext();
  const conversationId = source?.conversationId ?? null;
  const messageId = source?.messageId ?? null;
  const [result, setResult] = useState({ key: null, status: SOURCE_REFERENCE.LOADING, seq: null });
  const key = conversationId && messageId ? `${conversationId}:${messageId}` : null;

  useEffect(() => {
    if (!key) return undefined;
    let active = true;
    getMessageReference(conversationId, messageId, context)
      .then((reference) => {
        if (!active) return;
        const status = BY_STATE[reference?.state] ?? SOURCE_REFERENCE.UNAVAILABLE;
        setResult({ key, status, seq: status === SOURCE_REFERENCE.AVAILABLE ? reference.seq : null });
      })
      .catch((caught) => {
        if (!active) return;
        const status = caught?.status === 404 ? SOURCE_REFERENCE.NO_ACCESS : SOURCE_REFERENCE.UNAVAILABLE;
        setResult({ key, status, seq: null });
      });

    return () => {
      active = false;
    };
    // `context` muda de identidade a cada render; a consulta segue a origem.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  if (!key) return { status: SOURCE_REFERENCE.UNAVAILABLE, seq: null };

  return result.key === key ? result : { status: SOURCE_REFERENCE.LOADING, seq: null };
}
