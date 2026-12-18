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
  page: 0,
  totalPages: 0,
  totalItems: 0,
  isLoading: false,
  error: null,
  isLoadingMore: false,
  loadMoreError: null,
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
 * `onFailure(error)` é chamado a cada falha, para a tela marcar a falta de
 * conexão. `scope` é o alcance dos itens na tela: durante a carga, ainda são os do
 * pedido anterior. A falha não é repetida sozinha: quem usa chama `reload` ou
 * `loadMore({ retry: true })`.
 */
export default function useTaskSearch({ request, context, enabled = true, onFailure }) {
  const key = useDebouncedValue(taskSearchKeyOf(request), TASK_SEARCH_DEBOUNCE_MS, {
    isImmediate: (value) => value === "",
  });
  const [state, setState] = useState(IDLE_STATE);
  const requestRef = useRef(0);
  const contextRef = useRef(context);
  contextRef.current = context;
  const onFailureRef = useRef(onFailure);
  onFailureRef.current = onFailure;

  const load = useCallback(async () => {
    const id = ++requestRef.current;
    if (!key || !enabled) {
      setState(IDLE_STATE);
      return;
    }
    setState((current) => ({ ...current, isLoading: true, error: null, loadMoreError: null }));
    try {
      const result = await searchTasks(
        { ...JSON.parse(key), page: 1, pageSize: TASK_SEARCH_PAGE_SIZE },
        contextRef.current,
      );
      if (id !== requestRef.current) return;
      setState({
        ...IDLE_STATE,
        items: result.items,
        scope: JSON.parse(key).scope,
        page: result.pagination.page,
        totalPages: result.pagination.totalPages,
        totalItems: result.pagination.totalItems,
      });
    } catch (error) {
      if (id !== requestRef.current) return;
      setState({ ...IDLE_STATE, error });
      onFailureRef.current?.(error);
    }
  }, [enabled, key]);

  useEffect(() => {
    load();
  }, [load]);

  const loadMore = useCallback(
    async ({ retry = false } = {}) => {
      if (!key || state.isLoading || state.isLoadingMore || state.page >= state.totalPages) return;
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
    [key, state.isLoading, state.isLoadingMore, state.loadMoreError, state.page, state.totalPages],
  );

  return {
    ...state,
    /** O pedido que a busca fez por último (`null` sem pedido), para o destaque do texto. */
    request: key ? JSON.parse(key) : null,
    /** Se o pedido da tela ainda espera a pausa na digitação. */
    isWaiting: taskSearchKeyOf(request) !== key,
    hasMore: state.page < state.totalPages,
    reload: load,
    loadMore,
  };
}
