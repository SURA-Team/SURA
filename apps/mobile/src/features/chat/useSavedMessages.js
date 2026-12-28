import { useEffect, useMemo, useSyncExternalStore } from "react";
import { realtimeClient } from "@/services/chat/realtime/realtime-client";
import {
  listCategoryMessages,
  listFavoriteMessages,
} from "@/services/chat/saved-messages-service";
import { mergeSavedPages, withFavorite } from "./saved-messages-model";
import { LOAD_STATUS } from "./useConversationMessages";
import useRealtimeStatus from "./useRealtimeStatus";
import { createFavoriteToggle } from "./useFavoriteMessage";

// Mensagens salvas (SPEC-034, T048): as favoritas (`listFavoriteMessages`) ou,
// com `categoryId`, as mensagens de uma categoria (`listCategoryMessages`),
// paginadas por cursor, da mensagem mais recente para a mais antiga (N10).
//
// - A primeira página é buscada ao abrir e de novo com `reload` e ao
//   reconectar ou voltar ao primeiro plano (`subscribeResync`). A recarga troca
//   a lista e descarta as páginas seguintes, porque o cursor é da lista que o
//   gerou. Com a lista já na tela, a falha da recarga não a apaga: sem conexão,
//   o que já foi carregado continua visível (CHAT 34.18).
// - `totalCount` vem do servidor ("3 favoritas", CHAT 34.08); o aparelho só o
//   ajusta na marcação otimista.
// - `setFavorite(messageId, favorite)`: na lista de favoritas, desfavoritar
//   tira o item e desconta do total (cenário 2.4); nas outras, troca a estrela.
//   Volta atrás na recusa; sem conexão, não faz nada (`createFavoriteToggle`).
// - Nada fica guardado no aparelho (DEC-017 q4) e não há evento das marcações
//   entre aparelhos (N4): a lista é buscada de novo ao abrir.

const DEFAULT_DEPS = Object.freeze({
  listFavoriteMessages: (...args) => listFavoriteMessages(...args),
  listCategoryMessages: (...args) => listCategoryMessages(...args),
  subscribeResync: (listener) => realtimeClient.subscribeResync(listener),
});

/**
 * O estado de uma lista de mensagens salvas, fora do React.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ categoryId?: string, deps?: object }} [options] sem `categoryId`,
 *   as favoritas.
 */
export function createSavedMessagesStore(context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const { categoryId } = options;
  const isFavorites = categoryId === undefined || categoryId === null;
  const toggle = createFavoriteToggle(context, { deps: options.deps });
  const listeners = new Set();

  let state = {
    status: LOAD_STATUS.LOADING,
    error: null,
    // `SavedMessage[]`: `{ message, conversation }`.
    items: [],
    nextCursor: null,
    totalCount: 0,
    isLoadingMore: false,
    loadMoreError: null,
  };
  let started = false;
  // Invalida as respostas de cargas anteriores e as voltas atrás delas.
  let generation = 0;

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  function fetchPage(params) {
    return isFavorites
      ? deps.listFavoriteMessages(params, context)
      : deps.listCategoryMessages(categoryId, params, context);
  }

  function load() {
    generation += 1;
    const current = generation;
    if (state.status !== LOAD_STATUS.READY) setState({ status: LOAD_STATUS.LOADING, error: null });

    fetchPage({}).then(
      (page) => {
        if (!started || current !== generation) return;
        setState({
          status: LOAD_STATUS.READY,
          error: null,
          items: page?.items ?? [],
          nextCursor: page?.nextCursor ?? null,
          totalCount: page?.totalCount ?? 0,
          isLoadingMore: false,
          loadMoreError: null,
        });
      },
      (error) => {
        if (!started || current !== generation) return;
        if (state.status !== LOAD_STATUS.READY) setState({ status: LOAD_STATUS.ERROR, error });
      },
    );
  }

  /** Busca a página seguinte. A falha fica em `loadMoreError`. */
  async function loadMore() {
    const cursor = state.nextCursor;
    if (state.status !== LOAD_STATUS.READY || !cursor || state.isLoadingMore) return;

    const current = generation;
    setState({ isLoadingMore: true, loadMoreError: null });
    try {
      const page = await fetchPage({ cursor });
      if (!started || current !== generation) return;
      setState({
        items: mergeSavedPages(state.items, page?.items),
        nextCursor: page?.nextCursor ?? null,
        totalCount: page?.totalCount ?? state.totalCount,
        isLoadingMore: false,
      });
    } catch (error) {
      if (!started || current !== generation) return;
      setState({ isLoadingMore: false, loadMoreError: error });
    }
  }

  function patchItem(messageId, favorite) {
    setState({
      items: state.items.map((item) =>
        item.message?.id === messageId
          ? { ...item, message: withFavorite(item.message, favorite) }
          : item,
      ),
    });
  }

  /** Favorita ou desfavorita a mensagem da lista. Ver `createFavoriteToggle`. */
  function setFavorite(messageId, favorite) {
    const index = state.items.findIndex((item) => item.message?.id === messageId);
    if (index === -1) return Promise.resolve(false);

    const item = state.items[index];
    const current = generation;
    const removes = isFavorites && !favorite;

    function apply() {
      if (!removes) {
        patchItem(messageId, favorite);
        return;
      }
      setState({
        items: state.items.filter((entry) => entry.message?.id !== messageId),
        totalCount: Math.max(0, state.totalCount - 1),
      });
    }

    function revert() {
      // A lista recarregada já é a do servidor.
      if (!started || current !== generation) return;
      if (!removes) {
        patchItem(messageId, !favorite);
        return;
      }
      if (state.items.some((entry) => entry.message?.id === messageId)) return;

      const items = [...state.items];
      items.splice(Math.min(index, items.length), 0, item);
      setState({ items, totalCount: state.totalCount + 1 });
    }

    return toggle({
      conversationId: item.conversation?.id ?? item.message?.conversationId,
      messageId,
      favorite,
      apply,
      revert,
    });
  }

  let unsubscribe = null;

  function start() {
    if (started) return;

    started = true;
    unsubscribe = deps.subscribeResync(load);
    load();
  }

  function dispose() {
    started = false;
    generation += 1;
    unsubscribe?.();
    unsubscribe = null;
  }

  return {
    start,
    dispose,
    load,
    loadMore,
    setFavorite,
    getSnapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Hook das mensagens salvas: `{ status, error, items, nextCursor, totalCount,
 * isLoadingMore, loadMoreError, isLoading, isEmpty, hasMore, canMark, reload,
 * loadMore, setFavorite }`.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ categoryId?: string }} [options] sem `categoryId`, as favoritas.
 */
export default function useSavedMessages(context, { categoryId } = {}) {
  const store = useMemo(
    () => createSavedMessagesStore(context, { categoryId }),
    [context, categoryId],
  );
  const { isOffline } = useRealtimeStatus();

  useEffect(() => {
    store.start();

    return () => store.dispose();
  }, [store]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  return {
    ...state,
    isLoading: state.status === LOAD_STATUS.LOADING,
    isEmpty: state.status === LOAD_STATUS.READY && state.items.length === 0,
    hasMore: Boolean(state.nextCursor),
    canMark: !isOffline,
    reload: store.load,
    loadMore: store.loadMore,
    setFavorite: store.setFavorite,
  };
}
