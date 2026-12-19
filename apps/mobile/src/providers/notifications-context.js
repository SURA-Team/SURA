import { createContext } from "react";

// Contexto das notificações (SPEC-040), à parte do provedor para o sino do
// cabeçalho não carregar o push nem os serviços.

/** Estados da permissão de notificação do celular (D14). */
export const NOTIFICATION_PERMISSION = Object.freeze({
  GRANTED: "granted",
  DENIED: "denied",
  UNDETERMINED: "undetermined",
  UNSUPPORTED: "unsupported",
});

const resolved = () => Promise.resolve(null);

/** Valor sem provedor (fora da sessão e nos testes de tela): nada é consultado. */
export const DEFAULT_NOTIFICATIONS_VALUE = Object.freeze({
  isEnabled: false,
  unreadCount: 0,
  modules: [],
  permission: NOTIFICATION_PERMISSION.UNSUPPORTED,
  connectionVersion: 0,
  readVersion: 0,
  cachedList: null,
  serviceContext: {},
  setCachedList: () => {},
  refreshSummary: resolved,
  refreshOnMainScreen: resolved,
  markNotificationsRead: resolved,
  markItemsRead: resolved,
  markAllRead: resolved,
});

export const NotificationsContext = createContext(DEFAULT_NOTIFICATIONS_VALUE);
