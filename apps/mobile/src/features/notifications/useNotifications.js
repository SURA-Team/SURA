import { useContext } from "react";
import { NotificationsContext } from "@/providers/notifications-context";

/**
 * Estado das notificações do `NotificationsProvider` (SPEC-040). Fora dele,
 * devolve um valor vazio, sem consultar nada: o sino fica sem contador.
 */
export default function useNotifications() {
  return useContext(NotificationsContext);
}
