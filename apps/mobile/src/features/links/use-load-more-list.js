import { useCallback, useRef, useState } from "react";
import { mergePropertyPages } from "@/features/properties/property-list-pages";

// Lista com "Mostrar mais" das telas de Setores e de Cargos de Vínculos
// (VINC 04.1 e 05.1), no padrão transversal da especificação de UX/UI de
// Estrutura Organizacional (seção 4.4; TASK-DOC-056): sem páginas numeradas, a
// página seguinte é acrescentada abaixo das já carregadas. É o mesmo
// comportamento de `app/properties/index.jsx`.

/**
 * @param {object} options
 * @param {boolean} options.enabled carrega só com a permissão de leitura.
 * @param {number} options.pageSize itens por página, para o "Mostrar mais N".
 * @param {string} options.queryKey busca, filtros e ordem: quando muda, a lista
 *   volta à primeira página.
 * @param {(page: number) => Promise<{ items: object[], pagination: object, details?: object }>} options.fetchPage
 *   lê uma página. `details` são os dados de apoio de cada item, por id, como
 *   as contagens, que vão sendo juntados.
 */
export default function useLoadMoreList({ enabled, pageSize, queryKey, fetchPage }) {
  const [items, setItems] = useState([]);
  const [details, setDetails] = useState({});
  const [totalItems, setTotalItems] = useState(0);
  const [pages, setPages] = useState({ loaded: 1, total: 1 });
  const [loadState, setLoadState] = useState("loading");
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  // Páginas abertas por "Mostrar mais": ao recarregar, são pedidas de novo,
  // para a lista não encolher ao voltar de uma seleção.
  const loadedPagesRef = useRef(1);
  const requestIdRef = useRef(0);
  const queryKeyRef = useRef(null);

  const reload = useCallback(() => {
    if (!enabled) return undefined;

    let isMounted = true;
    // Invalida qualquer carga em andamento, inclusive a de "Mostrar mais".
    const requestId = ++requestIdRef.current;
    if (queryKey !== queryKeyRef.current) {
      queryKeyRef.current = queryKey;
      loadedPagesRef.current = 1;
    }
    const pageNumbers = Array.from({ length: loadedPagesRef.current }, (_, index) => index + 1);
    setLoadState("loading");
    setLoadMoreFailed(false);
    setLoadingMore(false);

    Promise.all(pageNumbers.map((page) => fetchPage(page)))
      .then((responses) => {
        if (!isMounted || requestId !== requestIdRef.current) return;

        setItems(responses.reduce((loaded, response) => mergePropertyPages(loaded, response.items), []));
        setDetails(Object.assign({}, ...responses.map((response) => response.details ?? {})));
        const { pagination } = responses[responses.length - 1];
        setTotalItems(pagination.totalItems);
        setPages({ loaded: responses.length, total: pagination.totalPages });
        setLoadState("ready");
      })
      .catch((error) => {
        if (!isMounted || requestId !== requestIdRef.current) return;
        setLoadState(error?.code === "FORBIDDEN" ? "forbidden" : "error");
      });

    return () => {
      isMounted = false;
    };
  }, [enabled, fetchPage, queryKey]);

  /** "Mostrar mais": pede a página seguinte e a junta às já carregadas. */
  function loadMore() {
    const nextPage = loadedPagesRef.current + 1;
    const requestId = requestIdRef.current;
    setLoadingMore(true);
    setLoadMoreFailed(false);

    fetchPage(nextPage)
      .then((response) => {
        // Uma busca, um filtro ou uma ordem nova começou enquanto esta carga corria.
        if (requestId !== requestIdRef.current) return;

        loadedPagesRef.current = nextPage;
        setItems((current) => mergePropertyPages(current, response.items));
        setDetails((current) => ({ ...current, ...(response.details ?? {}) }));
        setTotalItems(response.pagination.totalItems);
        setPages({ loaded: nextPage, total: response.pagination.totalPages });
      })
      .catch(() => {
        if (requestId === requestIdRef.current) setLoadMoreFailed(true);
      })
      .finally(() => {
        if (requestId === requestIdRef.current) setLoadingMore(false);
      });
  }

  return {
    items,
    details,
    totalItems,
    hasMore: pages.loaded < pages.total,
    // Quantos a próxima página traz, contados pelas páginas, e não pelos
    // itens na tela, que podem ter perdido repetidos.
    nextCount: Math.min(pageSize, Math.max(1, totalItems - pages.loaded * pageSize)),
    loadState,
    loadingMore,
    loadMoreFailed,
    reload,
    loadMore,
  };
}
