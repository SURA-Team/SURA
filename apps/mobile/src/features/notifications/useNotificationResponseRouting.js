import { router } from "expo-router";
import { useEffect, useRef } from "react";
import useNotifications from "@/features/notifications/useNotifications";
import useAuth from "@/hooks/useAuth";
import { ACCESS_STAGE } from "@/services/auth/access-stage";
import {
  handleNotificationResponse,
  openNotification,
  subscribeNotificationResponses,
  takePendingNotification,
} from "@/services/notifications/notification-response";

// Espera a navegação da entrada assentar antes de abrir o destino guardado.
export const PENDING_OPEN_DELAY_MS = 250;

/**
 * Abre o destino do push tocado (SPEC-040, FR-008 e cenário 1.2). Com a sessão
 * pronta, abre na hora; sem ela, guarda o toque e abre depois do login, só se
 * quem entrou for a mesma pessoa.
 */
export default function useNotificationResponseRouting({
  subscribe = subscribeNotificationResponses,
} = {}) {
  const { accessStage, isAuthenticated, user } = useAuth();
  const { markNotificationsRead, serviceContext } = useNotifications();
  const isReady = Boolean(isAuthenticated && accessStage === ACCESS_STAGE.READY && user?.id);
  const userId = user?.id;

  const stateRef = useRef({ isReady, markNotificationsRead, serviceContext });
  useEffect(() => {
    stateRef.current = { isReady, markNotificationsRead, serviceContext };
  }, [isReady, markNotificationsRead, serviceContext]);

  // Ouve os toques durante toda a vida do aplicativo.
  useEffect(() => {
    if (!subscribe) return undefined;
    const open = (notification) => {
      const current = stateRef.current;
      openNotification(notification, {
        context: current.serviceContext,
        markAsRead: current.markNotificationsRead,
        navigate: (route) => router.push(route),
      }).catch(() => {});
    };
    return subscribe((response) =>
      handleNotificationResponse(response, { isReady: stateRef.current.isReady, open }),
    );
  }, [subscribe]);

  // Depois do login, abre o toque guardado.
  useEffect(() => {
    if (!isReady) return undefined;
    const timer = setTimeout(() => {
      const notification = takePendingNotification(userId);
      if (!notification) return;
      const current = stateRef.current;
      openNotification(notification, {
        context: current.serviceContext,
        markAsRead: current.markNotificationsRead,
        navigate: (route) => router.push(route),
      }).catch(() => {});
    }, PENDING_OPEN_DELAY_MS);
    return () => clearTimeout(timer);
  }, [isReady, userId]);
}
