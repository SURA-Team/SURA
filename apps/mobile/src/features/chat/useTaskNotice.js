import { useCallback } from "react";
import { publishTaskNotice } from "@/services/chat/task-notices-service";

/**
 * Aviso "Fulano criou a tarefa X" na conversa (SPEC-030, T079), pedido depois de
 * `createTask` quando a criação foi aberta a partir do Chat (cenários 5.1 e 5.2).
 * Quem confere a tarefa e grava o aviso é o Serviço de Chat; a repetição devolve o
 * aviso já gravado.
 *
 * A tarefa já existe quando o aviso é pedido: uma falha aqui não desfaz nada nem
 * prende quem criou na tela. O aviso chega aos outros por `message.created`.
 *
 * @returns {(conversationId: string | null, taskId: string) => Promise<object | null>}
 */
export default function useTaskNotice(context) {
  return useCallback(
    async (conversationId, taskId) => {
      if (!conversationId || !taskId) return null;
      try {
        return await publishTaskNotice(conversationId, taskId, context);
      } catch {
        return null;
      }
    },
    [context],
  );
}
