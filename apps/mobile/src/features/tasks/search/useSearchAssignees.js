import { useCallback, useEffect, useRef, useState } from "react";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { isSearchTextLongEnough } from "@/features/tasks/search/task-search-model";
import { listSearchAssignees, TASK_SEARCH_PAGE_SIZE } from "@/services/tasks/tasks-service";

const INITIAL_STATE = Object.freeze({
  items: [],
  totalItems: 0,
  page: 0,
  totalPages: 0,
  isLoading: true,
  error: null,
  isLoadingMore: false,
  loadMoreError: null,
});

/** A busca do nome só vai com 2 caracteres ou mais; antes disso, a lista traz todos. */
export function assigneeSearchOf(search) {
  const term = search.trim();

  return isSearchTextLongEnough(term) ? term : "";
}

/**
 * As pessoas do filtro de responsável (`listSearchAssignees`, SPEC-039, T028;
 * D7), no modelo de `useAssigneeOptions`: a primeira página ao abrir e a cada
 * busca pelo nome, com espera, e as seguintes por `loadMore`. A resposta de uma
 * busca antiga que chega depois da nova é descartada. `scope` é o alcance da
 * busca: em "Equipe", só quem é responsável por tarefa da equipe. `onFailure(error)`
 * é chamado a cada falha, como em `useTaskSearch`.
 */
export default function useSearchAssignees(search, scope, context, onFailure) {
  const term = useDebouncedValue(assigneeSearchOf(search), 300, {
    isImmediate: (value) => value === "",
  });
  const [state, setState] = useState(INITIAL_STATE);
  const requestRef = useRef(0);
  const contextRef = useRef(context);
  contextRef.current = context;
  const onFailureRef = useRef(onFailure);
  onFailureRef.current = onFailure;

  const load = useCallback(async () => {
    const request = ++requestRef.current;
    setState((current) => ({ ...current, isLoading: true, error: null, loadMoreError: null }));
    try {
      const result = await listSearchAssignees(
        { scope, search: term, page: 1, pageSize: TASK_SEARCH_PAGE_SIZE },
        contextRef.current,
      );
      if (request !== requestRef.current) return;
      setState({
        ...INITIAL_STATE,
        items: result.items,
        totalItems: result.pagination.totalItems,
        page: result.pagination.page,
        totalPages: result.pagination.totalPages,
        isLoading: false,
      });
    } catch (error) {
      if (request !== requestRef.current) return;
      setState({ ...INITIAL_STATE, isLoading: false, error });
      onFailureRef.current?.(error);
    }
  }, [scope, term]);

  useEffect(() => {
    load();
  }, [load]);

  const loadMore = useCallback(async () => {
    if (state.isLoadingMore || state.page >= state.totalPages) return;
    const request = requestRef.current;
    setState((current) => ({ ...current, isLoadingMore: true, loadMoreError: null }));
    try {
      const result = await listSearchAssignees(
        { scope, search: term, page: state.page + 1, pageSize: TASK_SEARCH_PAGE_SIZE },
        contextRef.current,
      );
      if (request !== requestRef.current) return;
      setState((current) => {
        const known = new Set(current.items.map((item) => item.id));
        return {
          ...current,
          items: [...current.items, ...result.items.filter((item) => !known.has(item.id))],
          page: result.pagination.page,
          totalPages: result.pagination.totalPages,
          totalItems: result.pagination.totalItems,
          isLoadingMore: false,
        };
      });
    } catch (error) {
      if (request !== requestRef.current) return;
      setState((current) => ({ ...current, isLoadingMore: false, loadMoreError: error }));
      onFailureRef.current?.(error);
    }
  }, [scope, state.isLoadingMore, state.page, state.totalPages, term]);

  return {
    ...state,
    isSearching: term !== "",
    hasMore: state.page < state.totalPages,
    reload: load,
    loadMore,
  };
}
