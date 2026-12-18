import { useEffect, useState } from "react";
import { getConversation } from "@/services/chat/chat-service";
import { CHAT_ERROR_CODES } from "@/services/chat/chat-types";

/**
 * Se quem vê a tarefa nunca participou da conversa de onde ela veio, para o detalhe dizer
 * isso na origem (TAR 38.13). Só o Chat sabe: para quem nunca participou, a conversa
 * responde 404. Enquanto a resposta não chega, ou com outra falha, devolve `false`: a
 * tela não afirma o que não conferiu.
 *
 * @param {object | null} source `TaskSource` do contrato; sem ela, nada é consultado.
 */
export default function useConversationAbsence(source, context) {
  const conversationId = source?.conversationId ?? null;
  const [absentFrom, setAbsentFrom] = useState(null);

  useEffect(() => {
    if (conversationId === null) return undefined;

    let isCurrent = true;
    getConversation(conversationId, context).then(
      () => {},
      (error) => {
        if (isCurrent && error?.code === CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND) {
          setAbsentFrom(conversationId);
        }
      },
    );

    return () => {
      isCurrent = false;
    };
  }, [context, conversationId]);

  return conversationId !== null && absentFrom === conversationId;
}
