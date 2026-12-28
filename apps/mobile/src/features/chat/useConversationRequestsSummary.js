import { useCallback } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import {
  getConversationRequestsSummary,
  listConversationRequests,
} from "@/services/chat/chat-service";

// Nomes no cartão da lista principal: "Roberto Lima, Patrícia Gomes e mais 1".
const PREVIEW_LIMIT = 2;

/**
 * Contador de Solicitações (SPEC-023, CHAT 23.01): `pendingCount` de
 * `getConversationRequestsSummary` e os dois remetentes mais recentes, para o
 * cartão da lista principal. Buscado de novo a cada foco. Sem resposta, o
 * contador fica em zero e o cartão não aparece: a lista de conversas não
 * depende dele.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 */
export default function useConversationRequestsSummary(context) {
  const { data, reload } = useServiceLoad(
    useCallback(async () => {
      const summary = await getConversationRequestsSummary(context);
      if (!summary?.pendingCount) return { pendingCount: 0, preview: [] };

      const page = await listConversationRequests({ limit: PREVIEW_LIMIT }, context);

      return { pendingCount: summary.pendingCount, preview: page?.items ?? [] };
    }, [context]),
    { onFocus: true },
  );

  return { pendingCount: data?.pendingCount ?? 0, preview: data?.preview ?? [], reload };
}
