import { useCallback, useState } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import { listConversationRequests } from "@/services/chat/chat-service";
import { mergeConversationPages } from "./conversation-presentation";
import { isSearchable } from "./new-conversation-model";

/**
 * Uma pasta de Solicitações (`listConversationRequests`), paginada por cursor,
 * da atividade mais recente para a mais antiga (SPEC-023; CHAT 23.02 a 23.06
 * e 23.11 e 23.12).
 *
 * `term` só vai ao servidor quando é buscável (2 caracteres ou mais), como a
 * busca de colegas; a espera depois da última tecla fica com a tela. A busca e
 * o filtro são aplicados pelo servidor (princípio VIII). A primeira página é
 * buscada de novo a cada foco, e as seguintes vêm com `loadMore`. Tudo fica só
 * na memória da tela (DEC-017 q4).
 *
 * @param {{ folder: string, term?: string, propertyType?: string|null }} params
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 */
export default function useConversationRequests({ folder, term = "", propertyType = null }, context) {
  const search = isSearchable(term) ? term : "";
  const fetchPage = useCallback(
    (cursor) =>
      listConversationRequests(
        { folder, ...(search ? { search } : {}), ...(propertyType ? { propertyType } : {}), cursor },
        context,
      ),
    [context, folder, propertyType, search],
  );
  const { data: firstPage, error, isLoading, reload } = useServiceLoad(
    useCallback(() => fetchPage(undefined), [fetchPage]),
    { onFocus: true },
  );
  const [more, setMore] = useState({ base: null, items: [], nextCursor: null, isLoading: false, error: null });

  const current = more.base === firstPage ? more : null;
  const items = firstPage
    ? mergeConversationPages(
        (firstPage.items ?? []).map(withId),
        (current?.items ?? []).map(withId),
      )
    : [];
  const nextCursor = current ? current.nextCursor : firstPage?.nextCursor ?? null;

  const loadMore = useCallback(async () => {
    const base = firstPage;
    const pending = more.base === base ? more : { base, items: [], nextCursor: base?.nextCursor ?? null };
    if (!base || pending.isLoading || !pending.nextCursor) return;

    setMore({ ...pending, base, isLoading: true, error: null });
    try {
      const page = await fetchPage(pending.nextCursor);
      setMore((latest) =>
        latest.base === base
          ? {
              base,
              items: [...latest.items, ...(page?.items ?? [])],
              nextCursor: page?.nextCursor ?? null,
              isLoading: false,
              error: null,
            }
          : latest,
      );
    } catch (caught) {
      setMore((latest) => (latest.base === base ? { ...latest, isLoading: false, error: caught } : latest));
    }
  }, [fetchPage, firstPage, more]);

  return {
    items,
    error,
    isLoading,
    reload,
    hasMore: Boolean(nextCursor),
    isLoadingMore: Boolean(current?.isLoading),
    loadMoreError: current?.error ?? null,
    loadMore,
    isFiltered: Boolean(search || propertyType),
  };
}

// `mergeConversationPages` junta por `id`; o item de Solicitações tem `conversationId`.
function withId(item) {
  return { ...item, id: item.conversationId };
}
