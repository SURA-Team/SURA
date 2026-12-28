import { useFocusEffect } from "expo-router";
import { useCallback, useRef, useState } from "react";
import { USER_LIST_PAGE_SIZE, hasMoreUsers, mergeUserPages } from "@/features/users/user-list-pages";
import { listUsers } from "@/services/users/users-service";

/** Situação do "Mostrar mais" (USR 15.05 e 15.14). */
export const LOAD_MORE_STATUS = Object.freeze({ IDLE: "idle", LOADING: "loading", FAILED: "failed" });

const EMPTY_LIST = Object.freeze({
  id: null,
  items: [],
  totalItems: 0,
  loadedPages: 0,
  totalPages: 0,
  error: null,
});

/**
 * Páginas acumuladas da lista de usuários, de 10 em 10 (SPEC-015, FR-002).
 *
 * Trocar a busca, os filtros ou a ordem volta para a primeira página, e a
 * resposta da consulta anterior é descartada. A cada foco, as páginas já abertas
 * são pedidas de novo sem tirar a lista da tela: ao voltar de uma inativação, ela
 * mostra o que mudou sem encolher.
 *
 * @param {object} query `{ search, filters, sort }`.
 * @param {object} context contexto do Serviço de Usuários.
 * @param {boolean} enabled falso enquanto não se sabe se a pessoa pode consultar.
 */
export default function useUserList({ search, filters, sort }, context, enabled) {
  const [attempt, setAttempt] = useState(0);
  const [list, setList] = useState(EMPTY_LIST);
  const [moreStatus, setMoreStatus] = useState(LOAD_MORE_STATUS.IDLE);
  // Só a resposta do pedido atual vale.
  const requestIdRef = useRef(0);
  // Páginas abertas da consulta, para recarregá-las no foco e em "Tentar
  // novamente".
  const openedRef = useRef({ queryKey: null, pages: 1 });
  // Carga em andamento: resolve com `true` quando a lista foi atualizada.
  const loadingRef = useRef(null);

  const queryKey = JSON.stringify({ search, filters, ...sort });
  const id = `${queryKey}#${attempt}`;

  const fetchPage = useCallback(
    (page) => listUsers({ page, pageSize: USER_LIST_PAGE_SIZE, ...JSON.parse(queryKey) }, context),
    [context, queryKey],
  );

  const load = useCallback(() => {
    if (!enabled) return undefined;

    const requestId = ++requestIdRef.current;
    if (openedRef.current.queryKey !== queryKey) openedRef.current = { queryKey, pages: 1 };
    const pageNumbers = Array.from({ length: openedRef.current.pages }, (_, index) => index + 1);

    loadingRef.current = Promise.all(pageNumbers.map(fetchPage)).then(
      (responses) => {
        if (requestId !== requestIdRef.current) return false;

        const { pagination } = responses[responses.length - 1];
        // A lista pode ter encolhido desde a última carga.
        const loadedPages = Math.max(1, Math.min(responses.length, pagination.totalPages));
        openedRef.current = { queryKey, pages: loadedPages };
        setList({
          id,
          items: responses.reduce((items, response) => mergeUserPages(items, response.items), []),
          totalItems: pagination.totalItems,
          loadedPages,
          totalPages: pagination.totalPages,
          error: null,
        });
        setMoreStatus(LOAD_MORE_STATUS.IDLE);
        return true;
      },
      (error) => {
        if (requestId !== requestIdRef.current) return false;

        setList({ ...EMPTY_LIST, id, error });
        setMoreStatus(LOAD_MORE_STATUS.IDLE);
        return false;
      },
    );

    // Ao sair da tela ou trocar a consulta, o que estava em andamento não vale.
    return () => {
      requestIdRef.current += 1;
    };
  }, [enabled, fetchPage, id, queryKey]);

  useFocusEffect(load);

  /** Acrescenta a página seguinte. Se falhar, as já carregadas ficam. */
  const loadMore = useCallback(async () => {
    setMoreStatus(LOAD_MORE_STATUS.LOADING);
    // Uma recarga do foco em andamento trocaria a lista por baixo da página nova.
    if (!(await loadingRef.current)) return;

    const requestId = requestIdRef.current;
    const nextPage = openedRef.current.pages + 1;
    setMoreStatus(LOAD_MORE_STATUS.LOADING);

    try {
      const { items, pagination } = await fetchPage(nextPage);
      if (requestId !== requestIdRef.current) return;

      openedRef.current = { queryKey, pages: nextPage };
      setList((current) => ({
        ...current,
        items: mergeUserPages(current.items, items),
        totalItems: pagination.totalItems,
        loadedPages: nextPage,
        totalPages: pagination.totalPages,
      }));
      setMoreStatus(LOAD_MORE_STATUS.IDLE);
    } catch {
      if (requestId === requestIdRef.current) setMoreStatus(LOAD_MORE_STATUS.FAILED);
    }
  }, [fetchPage, queryKey]);

  const retry = useCallback(() => setAttempt((current) => current + 1), []);
  const isLoading = list.id !== id;

  return {
    items: list.items,
    totalItems: list.totalItems,
    loadedPages: list.loadedPages,
    hasMore: hasMoreUsers(list.loadedPages, list.totalPages),
    error: isLoading ? null : list.error,
    isLoading,
    moreStatus,
    loadMore,
    retry,
  };
}
