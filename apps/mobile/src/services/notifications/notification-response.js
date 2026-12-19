import { pushDataOf } from "./notification-handler";
import { resolveNotificationTarget } from "./notification-targets";
import { NOTIFICATION_SCREENS } from "./notification-types";
import { getNotificationsModule } from "./notifications-native";

// Toque no aviso (SPEC-040, FR-008; cenário 1.2). Com a sessão pronta, o toque
// abre o destino na hora. Sem ela, o destino fica pendente, em memória, e abre
// depois do login. O destino pendente de uma pessoa é descartado quando outra
// entra no aparelho (`data-model.md`, "Aplicativo").

// Parâmetros do destino que o push pode trazer soltos nos dados, porque o FCM
// só aceita texto em `data`. São só identificadores (contrato, `NotificationTarget`).
// `groupId` vem no push agrupado (NOTIF 40.09) e põe os avisos do grupo no
// topo da central (DEC-115 q2). `taskId` vem no aviso de tarefa (SPEC-037, D12), e
// `conversationId`, no push do Chat (SPEC-028).
const TARGET_PARAM_KEYS = ["fileId", "groupId", "taskId", "conversationId"];

let pending = null;
let lastSessionUserId = null;
const handledResponses = new Set();

/** Só para os testes. */
export function resetNotificationResponses() {
  pending = null;
  lastSessionUserId = null;
  handledResponses.clear();
}

/** Guarda quem está com a sessão, para saber de quem é um toque sem sessão. */
export function rememberSessionUser(userId) {
  if (userId) lastSessionUserId = userId;
}

function paramsOf(data) {
  let params = data.params;
  if (typeof params === "string") {
    try {
      params = JSON.parse(params);
    } catch {
      params = null;
    }
  }
  const result = {};
  if (params && typeof params === "object") {
    for (const [key, value] of Object.entries(params)) {
      if (typeof value === "string" || typeof value === "number") result[key] = String(value);
    }
  }
  for (const key of TARGET_PARAM_KEYS) {
    if (data[key] !== undefined && data[key] !== null && result[key] === undefined) {
      result[key] = String(data[key]);
    }
  }
  return result;
}

/**
 * Converte os dados do push (`notificationId`, `type`, `module`, `itemId`,
 * `screen` e os parâmetros) no formato do aviso da central.
 */
export function notificationFromPushData(data = {}) {
  return {
    id: data.notificationId ? String(data.notificationId) : undefined,
    type: data.type,
    module: data.module,
    itemId: data.itemId === undefined || data.itemId === null ? undefined : String(data.itemId),
    target: { screen: data.screen || NOTIFICATION_SCREENS.CENTER, params: paramsOf(data) },
  };
}

/** Guarda o toque recebido sem sessão. */
export function setPendingNotification(notification, expectedUserId = lastSessionUserId) {
  pending = { notification, expectedUserId: expectedUserId ?? null };
}

/** Se há um toque esperando o login. */
export function hasPendingNotification() {
  return Boolean(pending);
}

/**
 * Devolve o toque pendente e o apaga. O toque de outra pessoa é descartado e
 * devolve `null`.
 */
export function takePendingNotification(userId) {
  if (!pending) return null;
  const { notification, expectedUserId } = pending;
  pending = null;
  if (expectedUserId && userId && expectedUserId !== userId) return null;
  return notification;
}

/**
 * Abre o aviso: marca como lido, se for um aviso da central, e navega para o
 * destino conferido. `navigate(route)` recebe `{ pathname, params? }`.
 */
export async function openNotification(notification, { context, navigate, markAsRead } = {}) {
  if (notification?.id && !notification.isRead) {
    Promise.resolve()
      .then(() => markAsRead?.([notification.id]))
      .catch(() => {});
  }
  const route = await resolveNotificationTarget(notification, context);
  navigate?.(route);
  return route;
}

/**
 * Trata a resposta do sistema ao toque no push. `isReady` diz se há sessão com
 * o acesso liberado; `open(notification)` abre o destino. A mesma resposta não
 * é tratada duas vezes (o último toque também chega pela abertura a frio).
 */
export function handleNotificationResponse(response, { isReady, open } = {}) {
  const identifier = response?.notification?.request?.identifier;
  if (identifier) {
    if (handledResponses.has(identifier)) return false;
    handledResponses.add(identifier);
  }

  const Notifications = getNotificationsModule();
  const defaultAction = Notifications?.DEFAULT_ACTION_IDENTIFIER;
  if (defaultAction && response?.actionIdentifier && response.actionIdentifier !== defaultAction) {
    return false;
  }

  const notification = notificationFromPushData(pushDataOf(response?.notification));
  if (isReady) open?.(notification);
  else setPendingNotification(notification);
  return true;
}

/**
 * Ouve os toques: o que abriu o aplicativo a frio e os seguintes. Devolve a
 * função que para de ouvir. Nada na web.
 */
export function subscribeNotificationResponses(listener) {
  const Notifications = getNotificationsModule();
  if (!Notifications) return () => {};

  let active = true;
  Notifications.getLastNotificationResponseAsync?.()
    .then((response) => {
      if (active && response) listener(response);
    })
    .catch(() => {});
  const subscription = Notifications.addNotificationResponseReceivedListener((response) => {
    if (active) listener(response);
  });
  return () => {
    active = false;
    subscription?.remove?.();
  };
}
