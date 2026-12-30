import { useEffect, useMemo, useRef, useSyncExternalStore } from "react";
import { searchMessages } from "@/services/chat/search-service";
import {
  SEARCH_DEBOUNCE_MS,
  canSearch,
  mergeResultPages,
  searchKeyOf,
  toSearchParams,
} from "./search-model";

// Busca no histórico (SPEC-033, T021; pesquisa, R10): `searchMessages`
// paginada por cursor, da mensagem mais recente para a mais antiga.
//
// - O texto espera 400 ms sem digitar antes de chamar (plano, N9); a troca de
//   filtro chama na hora. Com menos de 2 letras ou números, ou sem texto e sem
//   filtro, nada é chamado e a tela fica no estado inicial (CHAT 33.01).
// - Cada busca nova invalida a anterior: a resposta de um texto que já mudou é
//   descartada, também a de "carregar mais".
// - As páginas seguintes vêm com `loadMore` e se juntam às já carregadas; a
//   falha delas fica em `loadMoreError`, sem apagar a lista.
// - Nada fica guardado no aparelho (DEC-017 q4): sem conexão, a busca fica
//   indisponível (CHAT 33.09), e a tela não chama.

export const SEARCH_STATUS = Object.freeze({
  IDLE: "idle",
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
});

const DEFAULT_DEPS = Object.freeze({
  searchMessages: (...args) => searchMessages(...args),
  setTimeout: (...args) => setTimeout(...args),
  clearTimeout: (...args) => clearTimeout(...args),
});

const INITIAL_STATE = Object.freeze({
  status: SEARCH_STATUS.IDLE,
  error: null,
  // `MessageSearchResult[]`.
  items: [],
  nextCursor: null,
  isLoadingMore: false,
  loadMoreError: null,
});

/**
 * O estado da busca, fora do React.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {{ deps?: object, debounceMs?: number }} [options]
 */
export function createMessageSearchStore(context, options = {}) {
  const deps = { ...DEFAULT_DEPS, ...options.deps };
  const debounceMs = options.debounceMs ?? SEARCH_DEBOUNCE_MS;
  const listeners = new Set();

  let state = INITIAL_STATE;
  let params = null;
  let key = null;
  let timer = null;
  // Invalida as respostas das buscas anteriores.
  let generation = 0;
  let disposed = false;

  function setState(changes) {
    state = { ...state, ...changes };
    for (const listener of [...listeners]) listener();
  }

  function cancelTimer() {
    if (timer !== null) deps.clearTimeout(timer);
    timer = null;
  }

  function run() {
    timer = null;
    generation += 1;
    const current = generation;
    setState({ ...INITIAL_STATE, status: SEARCH_STATUS.LOADING });

    deps.searchMessages(params, context).then(
      (page) => {
        if (disposed || current !== generation) return;
        setState({
          status: SEARCH_STATUS.READY,
          error: null,
          items: page?.items ?? [],
          nextCursor: page?.nextCursor ?? null,
        });
      },
      (error) => {
        if (disposed || current !== generation) return;
        setState({ status: SEARCH_STATUS.ERROR, error });
      },
    );
  }

  /**
   * Busca o texto com os filtros. `immediate` chama sem esperar (troca de
   * filtro, "Tentar novamente"). A mesma busca já feita não chama de novo.
   */
  function search(text, filters, { immediate = false } = {}) {
    if (disposed) return;

    if (!canSearch(text, filters)) {
      cancelTimer();
      generation += 1;
      params = null;
      key = null;
      if (state !== INITIAL_STATE) {
        state = INITIAL_STATE;
        for (const listener of [...listeners]) listener();
      }
      return;
    }

    const nextParams = toSearchParams(text, filters);
    const nextKey = searchKeyOf(nextParams);
    if (nextKey === key) return;

    cancelTimer();
    params = nextParams;
    key = nextKey;
    // Enquanto espera, a resposta anterior já não vale (CHAT 33.02).
    generation += 1;
    setState({ ...INITIAL_STATE, status: SEARCH_STATUS.LOADING });
    if (immediate || debounceMs <= 0) {
      run();
      return;
    }
    timer = deps.setTimeout(run, debounceMs);
  }

  /** Repete a última busca, na hora (CHAT 33.08). */
  function retry() {
    if (disposed || !params) return;
    cancelTimer();
    run();
  }

  /** Busca a página seguinte. A falha fica em `loadMoreError`. */
  async function loadMore() {
    const cursor = state.nextCursor;
    if (disposed || state.status !== SEARCH_STATUS.READY || !cursor || state.isLoadingMore) return;

    const current = generation;
    setState({ isLoadingMore: true, loadMoreError: null });
    try {
      const page = await deps.searchMessages({ ...params, cursor }, context);
      if (disposed || current !== generation) return;
      setState({
        items: mergeResultPages(state.items, page?.items),
        nextCursor: page?.nextCursor ?? null,
        isLoadingMore: false,
      });
    } catch (error) {
      if (disposed || current !== generation) return;
      setState({ isLoadingMore: false, loadMoreError: error });
    }
  }

  /** Volta a valer depois de `dispose` (a tela montada de novo). */
  function start() {
    disposed = false;
    key = null;
  }

  function dispose() {
    disposed = true;
    generation += 1;
    cancelTimer();
  }

  return {
    start,
    search,
    retry,
    loadMore,
    dispose,
    getSnapshot: () => state,
    subscribe(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}

/**
 * Hook da busca: `{ status, error, items, nextCursor, isLoadingMore,
 * loadMoreError, isIdle, isLoading, isEmpty, hasMore, retry, loadMore }`.
 *
 * @param {{ roles?: string[], userId?: string }} context quem pergunta.
 * @param {string} text o texto digitado.
 * @param {object} filters os filtros aplicados (`EMPTY_SEARCH_FILTERS`).
 * @param {{ enabled?: boolean }} [options] falso sem conexão: nada é chamado.
 */
export default function useMessageSearch(context, text, filters, { enabled = true } = {}) {
  const store = useMemo(() => createMessageSearchStore(context), [context]);
  const lastFilters = useRef(filters);

  useEffect(() => {
    store.start();

    return () => store.dispose();
  }, [store]);

  useEffect(() => {
    if (!enabled) return;
    const filtersChanged = lastFilters.current !== filters;
    lastFilters.current = filters;
    store.search(text, filters, { immediate: filtersChanged });
  }, [store, text, filters, enabled]);

  const state = useSyncExternalStore(store.subscribe, store.getSnapshot, store.getSnapshot);

  return {
    ...state,
    isIdle: state.status === SEARCH_STATUS.IDLE,
    isLoading: state.status === SEARCH_STATUS.LOADING,
    isEmpty: state.status === SEARCH_STATUS.READY && state.items.length === 0,
    hasMore: Boolean(state.nextCursor),
    retry: store.retry,
    loadMore: store.loadMore,
  };
}
