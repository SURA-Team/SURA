import { useCallback, useState } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import { mergeConversationPages } from "./conversation-presentation";

/**
 * Lista paginada por número de página (`page` e `pageSize`), na ordem da API:
 * o diretório de colegas e os participantes da conversa.
 *
 * A primeira página vem de `fetchPage(1)`, e as seguintes, de `loadMore`.
 * Quando a primeira página muda (outro termo, `reload` ou um novo foco), as
 * seguintes são descartadas. Tudo fica só na memória da tela: nada do Chat é
 * guardado no aparelho (DEC-017 q4).
 *
 * @param {(page: number) => Promise<{ items: any[], pagination: object }>} fetchPage
 *   memorizado com `useCallback`: trocá-lo recomeça a lista.
 * @param {{ enabled?: boolean, onFocus?: boolean }} [options] sem `enabled`,
 *   nada é pedido e a lista fica vazia; com `onFocus`, a primeira página é
 *   pedida de novo a cada foco da tela.
 */
export default function useNumberedPages(fetchPage, { enabled = true, onFocus = false } = {}) {
  const { data: firstPage, error, isLoading, reload } = useServiceLoad(
    useCallback(() => fetchPage(1), [fetchPage]),
    { enabled, onFocus },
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
      const next = await fetchPage(page + 1);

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
  }, [fetchPage, firstPage, more]);

  return {
    items,
    error: enabled ? error : null,
    isLoading: enabled && isLoading,
    reload,
    hasMore: Boolean(pagination && pagination.page < pagination.totalPages),
    // "COLEGAS · 3", "PARTICIPANTES · 5": o total do servidor, não só o da tela.
    totalItems: enabled ? pagination?.totalItems ?? items.length : 0,
    isLoadingMore: Boolean(current?.isLoading),
    loadMoreError: current?.error ?? null,
    loadMore,
  };
}
