import { useCallback } from "react";
import { listConversationParticipants } from "@/services/chat/chat-service";
import useNumberedPages from "./useNumberedPages";

/**
 * Participantes vigentes da conversa (`listConversationParticipants`), na
 * ordem da API: o dono primeiro e os demais pela entrada. A primeira página é
 * pedida de novo a cada foco, porque quem participa muda enquanto a tela fica
 * fechada (adição, remoção, saída).
 *
 * Os itens ficam no formato `Participant`; `useNumberedPages` junta as páginas
 * pelo `id`, que aqui é o do perfil.
 */
export default function useParticipantPages(conversationId, context, { enabled = true } = {}) {
  const fetchPage = useCallback(
    async (page) => {
      const result = await listConversationParticipants(conversationId, { page }, context);

      return {
        ...result,
        items: (result.items ?? []).map((participant) => ({ ...participant, id: participant.profile?.id })),
      };
    },
    [context, conversationId],
  );

  return useNumberedPages(fetchPage, { enabled: enabled && Boolean(conversationId), onFocus: true });
}
