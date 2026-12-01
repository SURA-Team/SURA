import { useCallback, useState } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import { searchChatDirectory } from "@/services/chat/chat-service";
import { mergeConversationPages } from "./conversation-presentation";
import { isSearchable } from "./new-conversation-model";

/**
 * Busca de colegas (`searchChatDirectory`) paginada por número de página, na
 * ordem da API (pelo nome).
 *
 * Só pergunta ao servidor com um termo buscável (`isSearchable`); sem ele,
 * `isIdle` é verdadeiro e não há resultado. As páginas seguintes vêm com
 * `loadMore` e são descartadas quando a primeira página muda. Tudo fica só na
 * memória da tela: nada do Chat é guardado no aparelho (DEC-017 q4).
 *
 * @param {string} term trecho do nome, já sem os espaços das pontas.
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 */
export default function useDirectorySearch(term, context) {
  const enabled = isSearchable(term);
  const { data: firstPage, error, isLoading, reload } = useServiceLoad(
    useCallback(() => searchChatDirectory({ search: term, page: 1 }, context), [context, term]),
    { enabled },
  );
  const [more, setMore] = useState({ base: null, items: [], pagination: null, isLoading: false, error: null });

  const current = enabled && more.base === firstPage ? more : null;
  const pagination = current?.pagination ?? firstPage?.pagination ?? null;
  // `mergeConversationPages` junta qualquer lista por `id`, sem repetir.
  const items =
    enabled && firstPage ? mergeConversationPages(firstPage.items ?? [], current?.items ?? []) : [];

  const loadMore = useCallback(async () => {
    const base = firstPage;
    const pending = more.base === base ? more : { base, items: [], pagination: base?.pagination ?? null };
    const page = pending.pagination?.page ?? 1;

    if (!base || pending.isLoading || page >= (pending.pagination?.totalPages ?? 1)) return;

    setMore({ ...pending, base, isLoading: true, error: null });

    try {
      const next = await searchChatDirectory({ search: term, page: page + 1 }, context);

      setMore((latest) =>
        latest.base === base
          ? {
              base,
              items: mergeConversationPages(pending.items, next.items ?? []),
              pagination: next.pagination ?? null,
              isLoading: false,
              error: null,
            }
          : latest,
      );
    } catch (caught) {
      setMore((latest) =>
        latest.base === base ? { ...pending, base, isLoading: false, error: caught } : latest,
      );
    }
  }, [context, firstPage, more, term]);

  return {
    isIdle: !enabled,
    items,
    error: enabled ? error : null,
    isLoading: enabled && isLoading,
    reload,
    hasMore: Boolean(pagination && pagination.page < pagination.totalPages),
    isLoadingMore: Boolean(current?.isLoading),
    loadMoreError: current?.error ?? null,
    loadMore,
  };
}
