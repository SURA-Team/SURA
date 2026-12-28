import { useCallback, useEffect, useRef, useState } from "react";
import { appendPage, markItemsAsRead } from "@/features/notifications/notification-list-model";
import useNotifications from "@/features/notifications/useNotifications";
import { isNetworkFailure } from "@/services/http/network-failure";
import { openNotification } from "@/services/notifications/notification-response";
import { NOTIFICATION_ROUTES } from "@/services/notifications/notification-routes";
import {
  listNotifications,
  NOTIFICATIONS_PAGE_SIZE,
} from "@/services/notifications/notifications-service";

/** Estados da central (NOTIF 40.03 a 40.07). */
export const CENTER_STATUS = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  OFFLINE: "offline",
  ERROR: "error",
});

/**
 * Central de notificações (SPEC-040, história 2). Carrega a primeira página, a
 * seguinte no fim da lista, abre o aviso tocado e marca como lido.
 *
 * - Sem conexão e com a lista já carregada, mostra a última lista (40.06) e
 *   atualiza ao reconectar; sem nada carregado, mostra o erro (40.07).
 * - A última lista fica em memória no provedor e sai no logout.
 *
 * @param {(route: { pathname: string, params?: object }) => void} navigate abre o destino.
 */
export default function useNotificationCenter({ navigate }) {
  const {
    cachedList,
    connectionVersion,
    markAllRead,
    markNotificationsRead,
    serviceContext,
    setCachedList,
  } = useNotifications();

  const [items, setItems] = useState(() => cachedList?.items ?? []);
  const [nextCursor, setNextCursor] = useState(() => cachedList?.nextCursor ?? null);
  const [status, setStatus] = useState(() =>
    cachedList ? CENTER_STATUS.READY : CENTER_STATUS.LOADING,
  );
  const [isLoadingMore, setIsLoadingMore] = useState(false);
  const [loadMoreFailed, setLoadMoreFailed] = useState(false);
  const [reloadCount, setReloadCount] = useState(0);
  const isMountedRef = useRef(true);
  const isOpeningRef = useRef(false);
  const itemsRef = useRef(items);
  const statusRef = useRef(status);

  useEffect(() => {
    itemsRef.current = items;
    statusRef.current = status;
  }, [items, status]);

  useEffect(() => {
    isMountedRef.current = true;
    return () => {
      isMountedRef.current = false;
    };
  }, []);

  // A última lista fica no provedor para o estado sem conexão (40.06).
  useEffect(() => {
    if (status === CENTER_STATUS.READY) setCachedList({ items, nextCursor });
  }, [items, nextCursor, setCachedList, status]);

  // Primeira página: ao abrir, ao tentar de novo e ao reconectar.
  useEffect(() => {
    let active = true;
    listNotifications({ limit: NOTIFICATIONS_PAGE_SIZE }, serviceContext)
      .then((page) => {
        if (!active) return;
        setItems(page?.items ?? []);
        setNextCursor(page?.nextCursor ?? null);
        setLoadMoreFailed(false);
        setStatus(CENTER_STATUS.READY);
      })
      .catch((error) => {
        if (!active || error?.code === "SESSION_ENDED") return;
        const hasItems = itemsRef.current.length > 0;
        setStatus(isNetworkFailure(error) && hasItems ? CENTER_STATUS.OFFLINE : CENTER_STATUS.ERROR);
      });
    return () => {
      active = false;
    };
  }, [connectionVersion, reloadCount, serviceContext]);

  const retry = useCallback(() => {
    setStatus(CENTER_STATUS.LOADING);
    setItems([]);
    setNextCursor(null);
    setReloadCount((count) => count + 1);
  }, []);

  const loadMore = useCallback(async () => {
    if (!nextCursor || isLoadingMore || statusRef.current !== CENTER_STATUS.READY) return;
    setIsLoadingMore(true);
    setLoadMoreFailed(false);
    try {
      const page = await listNotifications(
        { cursor: nextCursor, limit: NOTIFICATIONS_PAGE_SIZE },
        serviceContext,
      );
      if (!isMountedRef.current) return;
      setItems((current) => appendPage(current, page?.items));
      setNextCursor(page?.nextCursor ?? null);
    } catch (error) {
      if (!isMountedRef.current) return;
      if (isNetworkFailure(error)) setStatus(CENTER_STATUS.OFFLINE);
      else setLoadMoreFailed(true);
    } finally {
      if (isMountedRef.current) setIsLoadingMore(false);
    }
  }, [isLoadingMore, nextCursor, serviceContext]);

  /**
   * Toque num aviso: fica lido, o sino diminui, e o destino abre (cenário 2.3).
   * O aviso cujo destino é a própria central (o convite cancelado e a tela que
   * o aplicativo não conhece) só fica lido: a pessoa continua na central
   * (DEC-115 q1).
   */
  const open = useCallback(
    async (notification) => {
      if (!notification || isOpeningRef.current) return;
      isOpeningRef.current = true;
      if (!notification.isRead) {
        setItems((current) => markItemsAsRead(current, [notification.id]));
      }
      try {
        await openNotification(notification, {
          context: serviceContext,
          markAsRead: markNotificationsRead,
          navigate: (route) => {
            if (route?.pathname !== NOTIFICATION_ROUTES.CENTER) navigate?.(route);
          },
        });
      } finally {
        isOpeningRef.current = false;
      }
    },
    [markNotificationsRead, navigate, serviceContext],
  );

  /** "Marcar todos como lidos" (cenário 2.4). */
  const markAll = useCallback(async () => {
    const ids = itemsRef.current.filter((item) => !item.isRead).map((item) => item.id);
    if (ids.length === 0) return;
    setItems((current) => markItemsAsRead(current, ids));
    try {
      await markAllRead();
    } catch {
      // A marca local fica; a central volta a mostrar o estado do servidor na
      // próxima abertura.
    }
  }, [markAllRead]);

  const hasUnread = items.some((item) => !item.isRead);

  return {
    status,
    items,
    hasUnread,
    hasMore: Boolean(nextCursor),
    isLoadingMore,
    loadMoreFailed,
    retry,
    loadMore,
    open,
    markAll,
  };
}
