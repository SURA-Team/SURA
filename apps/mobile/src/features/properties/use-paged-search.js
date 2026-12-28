import { useCallback, useEffect, useRef, useState } from "react";
import useDebouncedValue from "@/hooks/useDebouncedValue";
import { nextLinkedTotal } from "./collaborator-transfer-model";
import { PROPERTY_LIST_PAGE_SIZE, hasMoreProperties, mergePropertyPages } from "./property-list-pages";
import { loadStateForSectorError } from "./use-property-sector";

/** O que a tela mostra de uma lista com busca. As falhas têm o próprio estado. */
export const LIST_PHASE = Object.freeze({
  LOADING: "loading",
  SEARCHING: "searching",
  READY: "ready",
  EMPTY: "empty",
  NO_RESULTS: "no-results",
  OFFLINE: "offline",
});

const SEARCH_DEBOUNCE_MS = 300;
const isEmptySearch = (value) => value === "";

function phaseOf({ isLoading, list, reloadKey, failure }) {
  if (isLoading) return list?.reloadKey === reloadKey ? LIST_PHASE.SEARCHING : LIST_PHASE.LOADING;
  // Sem conexão com uma lista já carregada: ela continua na tela (PROP 18.10).
  if (failure && !(failure === LIST_PHASE.OFFLINE && list)) return failure;
  if (list.items.length > 0) return LIST_PHASE.READY;

  return list.search ? LIST_PHASE.NO_RESULTS : LIST_PHASE.EMPTY;
}

/**
 * Lista com busca e "Mostrar mais", de 10 em 10, das duas etapas da
 * transferência de colaboradores (SPEC-018, pesquisa D4 e D6).
 *
 * `phase` é um `LIST_PHASE` ou o estado da falha (`loadStateForSectorError`).
 * `isOffline` vale também com a lista na tela. `total` é o da última consulta
 * sem busca, e `pendingInvitationsCount`, os convites que ela trouxe (0 sem a
 * contagem). `reload` volta à primeira página, com a busca atual; `restart`, sem
 * a busca e sem guardar a lista anterior, para quando ela já se sabe errada.
 *
 * @param {(params: { page: number, pageSize: number, search: string }) => Promise<object>} fetchPage
 *   memorizada com `useCallback`: trocá-la dispara uma nova consulta.
 */
export default function usePagedSearch(fetchPage, { enabled = true } = {}) {
  const [search, setSearch] = useState("");
  const query = useDebouncedValue(search.trim(), SEARCH_DEBOUNCE_MS, { isImmediate: isEmptySearch });
  const [reloadKey, setReloadKey] = useState(0);
  const [list, setList] = useState(null);
  const [total, setTotal] = useState(null);
  // Só vem na primeira página sem busca, e pode faltar (D5): a busca a mantém.
  const [pendingInvitationsCount, setPendingInvitationsCount] = useState(0);
  // A última consulta respondida, e a falha dela, se houve.
  const [settled, setSettled] = useState({ fetchPage: null });
  // "Mostrar mais": vale só para a consulta em que foi tocado.
  const [more, setMore] = useState({ request: null, state: null });
  // A consulta em vigor; `null` depois que a tela sai ou a consulta muda.
  const request = useRef(null);

  useEffect(() => {
    if (!enabled) return undefined;

    const current = {};
    request.current = current;

    fetchPage({ page: 1, pageSize: PROPERTY_LIST_PAGE_SIZE, search: query }).then(
      ({ items, pagination, pendingInvitationsCount: invitations }) => {
        if (request.current !== current) return;
        setList({
          items,
          page: 1,
          totalItems: pagination.totalItems,
          totalPages: pagination.totalPages,
          search: query,
          reloadKey,
        });
        setTotal((value) => nextLinkedTotal(value, { search: query, totalItems: pagination.totalItems }));
        if (!query) setPendingInvitationsCount(invitations ?? 0);
        setSettled({ fetchPage, query, reloadKey, request: current, failure: null });
      },
      (error) => {
        if (request.current !== current) return;
        setSettled({ fetchPage, query, reloadKey, request: current, failure: loadStateForSectorError(error) });
      },
    );

    return () => {
      if (request.current === current) request.current = null;
    };
  }, [enabled, fetchPage, query, reloadKey]);

  const isLoading =
    settled.fetchPage !== fetchPage || settled.query !== query || settled.reloadKey !== reloadKey;
  const moreState = more.request && more.request === settled.request ? more.state : null;
  const reload = useCallback(() => setReloadKey((key) => key + 1), []);
  const restart = useCallback(() => {
    setSearch("");
    setList(null);
    setTotal(null);
    setPendingInvitationsCount(0);
    reload();
  }, [reload]);

  async function loadMore() {
    const current = request.current;
    if (!current || moreState === "loading") return;

    setMore({ request: current, state: "loading" });
    try {
      const page = list.page + 1;
      const { items, pagination } = await fetchPage({
        page,
        pageSize: PROPERTY_LIST_PAGE_SIZE,
        search: list.search,
      });
      if (request.current !== current) return;

      setList((value) => ({
        ...value,
        items: mergePropertyPages(value.items, items),
        page,
        totalItems: pagination.totalItems,
        totalPages: pagination.totalPages,
      }));
      setTotal((value) => nextLinkedTotal(value, { search: list.search, totalItems: pagination.totalItems }));
      setMore({ request: current, state: null });
    } catch (error) {
      if (request.current !== current) return;
      setMore({ request: current, state: error?.status === 0 ? LIST_PHASE.OFFLINE : "error" });
    }
  }

  const isOffline =
    !isLoading && (settled.failure === LIST_PHASE.OFFLINE || moreState === LIST_PHASE.OFFLINE);

  return {
    search,
    setSearch,
    clearSearch: useCallback(() => setSearch(""), []),
    // A busca que a lista na tela responde.
    listSearch: list?.search ?? "",
    items: list?.items ?? [],
    page: list?.page ?? 0,
    totalItems: list?.totalItems ?? 0,
    hasMore: Boolean(list) && hasMoreProperties(list.page, list.totalPages),
    total,
    pendingInvitationsCount,
    phase: phaseOf({ isLoading, list, reloadKey, failure: settled.failure }),
    isOffline,
    isLoadingMore: moreState === "loading",
    loadMoreFailed: moreState === "error",
    loadMore,
    reload,
    restart,
    // "Tentar novamente" da faixa repete o que falhou.
    retryOffline: moreState === LIST_PHASE.OFFLINE ? loadMore : reload,
  };
}
