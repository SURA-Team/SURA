import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  hasMoreProperties,
  mergePropertyPages,
} from "@/features/properties/property-list-pages";
import { loadStateForSectorError } from "@/features/properties/use-property-sector";
import { HISTORY_PAGE_SIZE } from "@/services/history/history-service";

const EMPTY_LIST = Object.freeze({
  source: null,
  loadState: "loading",
  items: [],
  totalItems: 0,
  loadedPages: 0,
  totalPages: 0,
  more: "idle",
  isOffline: false,
});

/** Sem internet, e não só uma espera que estourou o prazo. */
export function isOfflineError(error) {
  return error?.status === 0 && error?.code !== "REQUEST_TIMEOUT";
}

/** "not-found", "forbidden", "offline", "unavailable" ou "error". */
function loadStateOf(error) {
  return error?.code === "REQUEST_TIMEOUT" ? "unavailable" : loadStateForSectorError(error);
}

function listOf(source, responses) {
  const { pagination } = responses[responses.length - 1];

  return {
    ...EMPTY_LIST,
    source,
    loadState: "ready",
    items: responses.reduce((items, response) => mergePropertyPages(items, response.items), []),
    totalItems: pagination.totalItems,
    loadedPages: responses.length,
    totalPages: pagination.totalPages,
  };
}

/**
 * Páginas do histórico, com "Mostrar mais" (SPEC-012, pesquisa D11).
 *
 * Trocar `load` (outro registro) ou `query` (outro filtro) começa uma lista nova:
 * a anterior deixa de aparecer na hora, e a resposta de uma consulta antiga é
 * descartada. Um item repetido entre duas páginas aparece uma vez só.
 *
 * @param {(query: object) => Promise<object>} load memorizada com `useCallback`.
 * @param {object} query `{ occurredFrom, occurredTo, actions }`, o mesmo objeto
 *   enquanto o filtro não muda.
 * @param {boolean} enabled sem a permissão, nada é consultado.
 * @returns `{ loadState, items, totalItems, loadedPages, hasMore, more,
 *   isOffline, loadMore, reload, setOffline }`, com `more` em "idle", "loading" ou
 *   "failed". `isOffline` é a falta de conexão com itens já na tela.
 */
export default function useHistoryList({ load, query, enabled }) {
  const [state, setState] = useState(EMPTY_LIST);
  const [attempt, setAttempt] = useState(0);
  // Número da consulta em vigor e o da página seguinte em andamento, que segura
  // o toque duplo em "Mostrar mais".
  const requestRef = useRef(0);
  const moreRequestRef = useRef(null);
  const pagesRef = useRef({ source: null, loaded: 1 });
  const source = useMemo(() => ({ load, query }), [load, query]);

  useEffect(() => {
    if (!enabled) return undefined;

    const request = ++requestRef.current;
    // A nova tentativa pede de novo as páginas já abertas, para a lista não
    // encolher; uma lista nova começa na primeira.
    const pages = pagesRef.current.source === source ? pagesRef.current.loaded : 1;
    const pageNumbers = Array.from({ length: pages }, (_, index) => index + 1);

    Promise.all(
      pageNumbers.map((page) =>
        source.load({ ...source.query, page, pageSize: HISTORY_PAGE_SIZE }),
      ),
    )
      .then((responses) => {
        if (request !== requestRef.current) return;
        pagesRef.current = { source, loaded: pages };
        setState(listOf(source, responses));
      })
      .catch((error) => {
        // Sessão encerrada: o app já foi para o login.
        if (request !== requestRef.current || error?.code === "SESSION_ENDED") return;
        setState((current) =>
          isOfflineError(error) && current.source === source && current.items.length > 0
            ? { ...current, loadState: "ready", isOffline: true }
            : { ...EMPTY_LIST, source, loadState: loadStateOf(error) },
        );
      });

    return () => {
      requestRef.current += 1;
    };
  }, [attempt, enabled, source]);

  const current = state.source === source ? state : EMPTY_LIST;
  const hasMore = hasMoreProperties(current.loadedPages, current.totalPages);

  const loadMore = useCallback(() => {
    const request = requestRef.current;
    if (moreRequestRef.current === request || pagesRef.current.source !== source) return;

    moreRequestRef.current = request;
    const page = pagesRef.current.loaded + 1;
    setState((list) => ({ ...list, more: "loading" }));

    source
      .load({ ...source.query, page, pageSize: HISTORY_PAGE_SIZE })
      .then((response) => {
        if (request !== requestRef.current) return;
        pagesRef.current = { source, loaded: page };
        setState((list) => ({
          ...list,
          items: mergePropertyPages(list.items, response.items),
          totalItems: response.pagination.totalItems,
          loadedPages: page,
          totalPages: response.pagination.totalPages,
          more: "idle",
          isOffline: false,
        }));
      })
      .catch((error) => {
        if (request !== requestRef.current || error?.code === "SESSION_ENDED") return;
        setState((list) => ({ ...list, more: "failed", isOffline: isOfflineError(error) }));
      })
      .finally(() => {
        if (moreRequestRef.current === request) moreRequestRef.current = null;
      });
  }, [source]);

  const reload = useCallback(() => {
    // Com itens na tela, eles ficam até a resposta; sem, volta ao carregando.
    setState((list) => (list.items.length > 0 ? { ...list, more: "idle" } : EMPTY_LIST));
    setAttempt((value) => value + 1);
  }, []);

  const setOffline = useCallback(
    () => setState((list) => (list.source ? { ...list, isOffline: true } : list)),
    [],
  );

  return { ...current, hasMore, loadMore, reload, setOffline };
}
