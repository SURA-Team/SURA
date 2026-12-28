import { useFocusEffect } from "expo-router";
import { useCallback, useEffect, useRef, useState } from "react";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import {
  mergeTaskSearchPage,
  TASK_SEARCH_DEBOUNCE_MS,
  taskSearchKeyOf,
} from "@/features/tasks/search/task-search-model";
import { searchTasks, TASK_SEARCH_PAGE_SIZE } from "@/services/tasks/tasks-service";

const IDLE_STATE = Object.freeze({
  items: [],
  scope: null,
  /** A chave do pedido dos itens. */
  loadedKey: null,
  page: 0,
  totalPages: 0,
  totalItems: 0,
  isLoading: false,
  error: null,
  isLoadingMore: false,
  loadMoreError: null,
  /** A página seguinte foi pedida durante a recarga e espera o fim dela. */
  wantsMore: false,
});

/**
 * Busca de tarefas (`searchTasks`, SPEC-039, T014; D10).
 *
 * `request` é o pedido de `taskSearchRequestOf`, ou `null` quando a busca não
 * vai ao servidor. O pedido só sai depois de `TASK_SEARCH_DEBOUNCE_MS` sem
 * mudar; o pedido vazio vale na hora, para a tela não mostrar por um instante o
 * resultado anterior. A resposta de um pedido antigo que chega depois do novo é
 * descartada. As páginas seguintes vêm por `loadMore`, sem repetir item.
 *
 * Os resultados são recarregados quando a tela volta a ter o foco, como na volta
 * do detalhe em que a tarefa mudou, e quando a conexão do aparelho volta
 * (`online`). A recarga traz todas as páginas já carregadas, que continuam na tela
 * enquanto isso e também se ela falhar, menos na recusa de acesso (403). Sem
 * conexão, nada é pedido.
 *
 * `onFailure(error)` é chamado a cada falha, para a tela conferir a conexão.
 * `scope` é o alcance dos itens na tela: durante a carga, ainda são os do pedido
 * anterior. A falha não é repetida sozinha: quem usa chama `reload` ou
 * `loadMore({ retry: true })`.
 */
export default function useTaskSearch({
  request,
  context,
  enabled = true,
  online = true,
  onFailure,
}) {
  const key = useDebouncedValue(taskSearchKeyOf(request), TASK_SEARCH_DEBOUNCE_MS, {
    isImmediate: (value) => value === "",
  });
  const [state, setState] = useState(IDLE_STATE);
  const stateRef = useRef(state);
  stateRef.current = state;
  const onlineRef = useRef(online);
  onlineRef.current = online;
  const requestRef = useRef(0);
  const contextRef = useRef(context);
  contextRef.current = context;
  const onFailureRef = useRef(onFailure);
  onFailureRef.current = onFailure;

  const load = useCallback(
    async ({ isRefresh = false } = {}) => {
      const canLoad = Boolean(key) && enabled && onlineRef.current;
      // Sem o que pedir, a recarga deixa os itens como estão.
      if (isRefresh && !canLoad) return;

      const id = ++requestRef.current;
      if (!canLoad) {
        setState(IDLE_STATE);
        return;
      }
      const params = JSON.parse(key);
      // Os itens de outro pedido não são recarregados: só esperam os novos.
      const hasPages = isRefresh && stateRef.current.loadedKey === key;
      const pages = hasPages ? stateRef.current.page : 1;
      setState((current) => ({
        ...current,
        isLoading: true,
        error: null,
        isLoadingMore: false,
        loadMoreError: null,
        // A página que estava a caminho, ou que falhou, vem depois da recarga.
        wantsMore:
          hasPages &&
          (current.wantsMore || current.isLoadingMore || current.loadMoreError !== null),
      }));
      try {
        const results = await Promise.all(
          Array.from({ length: pages }, (_, index) =>
            searchTasks(
              { ...params, page: index + 1, pageSize: TASK_SEARCH_PAGE_SIZE },
              contextRef.current,
            ),
          ),
        );
        if (id !== requestRef.current) return;
        const { totalItems, totalPages } = results[0].pagination;
        setState((current) => ({
          ...IDLE_STATE,
          items: results.reduce((items, page) => mergeTaskSearchPage(items, page), []),
          scope: params.scope,
          loadedKey: key,
          page: Math.min(pages, Math.max(totalPages, 1)),
          totalPages,
          totalItems,
          wantsMore: hasPages && current.wantsMore,
        }));
      } catch (error) {
        if (id !== requestRef.current) return;
        setState((current) =>
          hasPages && error?.status !== 403
            ? { ...current, isLoading: false, error }
            : { ...IDLE_STATE, error },
        );
        onFailureRef.current?.(error);
      }
    },
    [enabled, key],
  );

  useEffect(() => {
    load();
  }, [load]);

  const loadRef = useRef(load);
  loadRef.current = load;
  const refresh = useCallback(() => loadRef.current({ isRefresh: true }), []);

  const hadFocusRef = useRef(false);
  useFocusEffect(
    useCallback(() => {
      // A primeira carga já é a do pedido.
      if (hadFocusRef.current) refresh();
      hadFocusRef.current = true;
    }, [refresh]),
  );

  const wasOnlineRef = useRef(online);
  useEffect(() => {
    const isBack = online && !wasOnlineRef.current;
    wasOnlineRef.current = online;
    if (isBack) refresh();
  }, [online, refresh]);

  const loadMore = useCallback(
    async ({ retry = false } = {}) => {
      if (!key || state.isLoadingMore || state.page >= state.totalPages) return;
      // Durante a recarga, ou depois da que falhou, a página espera a que der certo.
      if (state.isLoading || state.error) {
        setState((current) => ({ ...current, wantsMore: true }));
        return;
      }
      if (state.loadMoreError && !retry) return;

      const id = requestRef.current;
      setState((current) => ({ ...current, isLoadingMore: true, loadMoreError: null }));
      try {
        const result = await searchTasks(
          { ...JSON.parse(key), page: state.page + 1, pageSize: TASK_SEARCH_PAGE_SIZE },
          contextRef.current,
        );
        if (id !== requestRef.current) return;
        setState((current) => ({
          ...current,
          items: mergeTaskSearchPage(current.items, result),
          page: result.pagination.page,
          totalPages: result.pagination.totalPages,
          totalItems: result.pagination.totalItems,
          isLoadingMore: false,
        }));
      } catch (error) {
        if (id !== requestRef.current) return;
        setState((current) => ({ ...current, isLoadingMore: false, loadMoreError: error }));
        onFailureRef.current?.(error);
      }
    },
    [key, state.error, state.isLoading, state.isLoadingMore, state.loadMoreError, state.page, state.totalPages],
  );

  const shouldLoadMore = state.wantsMore && !state.isLoading && !state.error;
  useEffect(() => {
    if (!shouldLoadMore) return;

    setState((current) => ({ ...current, wantsMore: false }));
    loadMore();
  }, [loadMore, shouldLoadMore]);

  return {
    ...state,
    /** O pedido que a busca fez por último (`null` sem pedido), para o destaque do texto. */
    request: key ? JSON.parse(key) : null,
    /** Se o pedido da tela ainda espera a pausa na digitação. */
    isWaiting: taskSearchKeyOf(request) !== key,
    hasMore: state.page < state.totalPages,
    reload: refresh,
    loadMore,
  };
}
