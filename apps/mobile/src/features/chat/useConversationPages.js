import { useCallback, useState } from "react";
import useServiceLoad from "@/hooks/useServiceLoad";
import { listConversations } from "@/services/chat/chat-service";
import { mergeConversationPages } from "./conversation-presentation";

/**
 * Lista de conversas paginada por cursor (`listConversations`), na ordem da
 * API: da atividade mais recente para a mais antiga.
 *
 * A primeira página é pedida de novo a cada foco, e as páginas seguintes vêm
 * com `loadMore`. Quando a primeira página muda, as seguintes são descartadas,
 * porque o cursor pertence à lista que a gerou. Tudo fica só na memória da
 * tela: nada do Chat é guardado no aparelho (DEC-017 q4).
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta; só o
 *   mock o usa.
 */
export default function useConversationPages(context) {
  const { data: firstPage, error, isLoading, reload } = useServiceLoad(
    useCallback(() => listConversations({}, context), [context]),
    { onFocus: true },
  );
  const [more, setMore] = useState({ base: null, items: [], nextCursor: null, isLoading: false, error: null });

  const current = more.base === firstPage ? more : null;
  const items = firstPage ? mergeConversationPages(firstPage.items ?? [], current?.items ?? []) : [];
  const nextCursor = current?.nextCursor ?? (current ? null : firstPage?.nextCursor ?? null);
  const isLoadingMore = Boolean(current?.isLoading);

  const loadMore = useCallback(async () => {
    const base = firstPage;
    const pending = more.base === base ? more : { base, items: [], nextCursor: base?.nextCursor ?? null };
    const cursor = pending.nextCursor;

    if (!base || !cursor || pending.isLoading) return;

    setMore({ ...pending, base, isLoading: true, error: null });

    try {
      const page = await listConversations({ cursor }, context);

      // Se a lista recarregou enquanto a página chegava, `base` deixa de ser a
      // primeira página: o resultado não substitui o estado da lista nova e,
      // se ficar, é ignorado na renderização.
      setMore((latest) =>
        latest.base === base
          ? {
              base,
              items: mergeConversationPages(pending.items, page.items ?? []),
              nextCursor: page.nextCursor ?? null,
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
  }, [context, firstPage, more]);

  return {
    items,
    error,
    isLoading,
    reload,
    hasMore: Boolean(nextCursor),
    isLoadingMore,
    loadMoreError: current?.error ?? null,
    loadMore,
  };
}
