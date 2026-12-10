import { useCallback, useEffect, useRef, useState } from "react";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import {
  ASSIGNEE_OPTIONS_PAGE_SIZE,
  ASSIGNEE_SEARCH_MIN_LENGTH,
  listAssigneeOptions,
} from "@/services/tasks/tasks-service";

/** A busca só vai com 2 caracteres ou mais; antes disso, a lista traz todos. */
export function effectiveSearchOf(search) {
  const term = search.trim();

  return term.length >= ASSIGNEE_SEARCH_MIN_LENGTH ? term : "";
}

/**
 * Colegas para a escolha do responsável (`listAssigneeOptions`, SPEC-035, T062):
 * a primeira página ao abrir e a cada busca, com o atraso de
 * `useDebouncedValue`, e as páginas seguintes por `loadMore`. A resposta de uma
 * busca antiga que chega depois da nova é descartada.
 */
export default function useAssigneeOptions(search, context) {
  const term = useDebouncedValue(effectiveSearchOf(search), 300, {
    isImmediate: (value) => value === "",
  });
  const [state, setState] = useState({
    items: [],
    totalItems: 0,
    page: 0,
    totalPages: 0,
    isLoading: true,
    error: null,
    isLoadingMore: false,
    loadMoreError: null,
  });
  const requestRef = useRef(0);
  const contextRef = useRef(context);
  contextRef.current = context;

  const load = useCallback(async () => {
    const request = ++requestRef.current;
    setState((current) => ({ ...current, isLoading: true, error: null, loadMoreError: null }));
    try {
      const result = await listAssigneeOptions(
        { search: term, page: 1, pageSize: ASSIGNEE_OPTIONS_PAGE_SIZE },
        contextRef.current,
      );
      if (request !== requestRef.current) return;
      setState({
        items: result.items,
        totalItems: result.pagination.totalItems,
        page: result.pagination.page,
        totalPages: result.pagination.totalPages,
        isLoading: false,
        error: null,
        isLoadingMore: false,
        loadMoreError: null,
      });
    } catch (caught) {
      if (request !== requestRef.current) return;
      setState((current) => ({ ...current, items: [], isLoading: false, error: caught }));
    }
  }, [term]);

  useEffect(() => {
    load();
  }, [load]);

  const loadMore = useCallback(async () => {
    const request = requestRef.current;
    setState((current) => ({ ...current, isLoadingMore: true, loadMoreError: null }));
    try {
      const result = await listAssigneeOptions(
        { search: term, page: state.page + 1, pageSize: ASSIGNEE_OPTIONS_PAGE_SIZE },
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
    } catch (caught) {
      if (request !== requestRef.current) return;
      setState((current) => ({ ...current, isLoadingMore: false, loadMoreError: caught }));
    }
  }, [state.page, term]);

  return {
    ...state,
    isSearching: term !== "",
    hasMore: state.page < state.totalPages,
    reload: load,
    loadMore,
  };
}
