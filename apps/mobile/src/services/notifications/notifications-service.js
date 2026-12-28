import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./notifications-service.api";
import * as mockImplementation from "./notifications-service.mock";

// Fachada do Serviço de Notificações (SPEC-040): as sete operações públicas do
// contrato `notificacoes.openapi.yaml`, pela API ou pelo mock de cliente
// (ADR-021). A operação interna `publishNotifications` é dos serviços e não
// existe no aplicativo.
//
// O último argumento é o contexto de quem pergunta (`{ userId }`). Na API, o
// servidor obtém o colaborador do token; o mock o recebe por parâmetro porque
// não tem sessão para consultar. O contador, o lido e os textos são os da
// resposta (constituição, princípio VIII).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * `listNotifications`: página da central, do mais novo para o mais antigo, no
 * formato `{ items: Notification[], nextCursor? }`.
 */
export async function listNotifications({ cursor, limit } = {}, context = {}) {
  return implementation().listNotifications({ cursor, limit }, context);
}

/** `getNotificationUnreadSummary`: `{ unreadCount, modules }`. */
export async function getNotificationUnreadSummary(context = {}) {
  return implementation().getNotificationUnreadSummary(context);
}

/** `listUnreadNotificationItems`: `{ module, itemIds, hasMore }`. */
export async function listUnreadNotificationItems(module, context = {}) {
  return implementation().listUnreadNotificationItems(module, context);
}

/**
 * `markNotificationsAsRead`: `{ notificationIds }` ou `{ items: { module,
 * itemIds } }`, nunca os dois. Devolve `{ unreadCount }` já atualizado.
 */
export async function markNotificationsAsRead(input, context = {}) {
  return implementation().markNotificationsAsRead(input, context);
}

/** `markAllNotificationsAsRead`: devolve `{ unreadCount }`. */
export async function markAllNotificationsAsRead(context = {}) {
  return implementation().markAllNotificationsAsRead(context);
}

/** `registerPushDevice`: `{ deviceIdentifier, platform, pushToken }`; sem corpo na resposta. */
export async function registerPushDevice(input, context = {}) {
  return implementation().registerPushDevice(input, context);
}

/** `removePushDevice`: `{ deviceIdentifier }`; sem corpo na resposta. */
export async function removePushDevice(input, context = {}) {
  return implementation().removePushDevice(input, context);
}

export {
  MARK_AS_READ_MAX_IDS,
  NOTIFICATION_MODULES,
  NOTIFICATION_RETENTION_DAYS,
  NOTIFICATION_SCREENS,
  NOTIFICATION_TYPES,
  NOTIFICATIONS_PAGE_SIZE,
  PUSH_PLATFORMS,
} from "./notification-types";
