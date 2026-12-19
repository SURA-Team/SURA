import { apiRequest } from "../http/client";
import { toQueryString } from "../http/query-string";

// Implementação real do contrato `notificacoes.openapi.yaml` (SPEC-040). Quem
// pergunta não vai para o servidor, que obtém o colaborador do access token:
// `context` só existe na assinatura para o mock. O cliente HTTP abre o envelope
// `{ success, data }` e transforma `{ success: false, error }` em
// `ApiRequestError`, com o `code` do contrato.

/** `listNotifications`. */
export async function listNotifications({ cursor, limit } = {}) {
  return apiRequest(`/notifications${toQueryString({ cursor, limit })}`, {
    authenticated: true,
  });
}

/** `getNotificationUnreadSummary`. */
export async function getNotificationUnreadSummary() {
  return apiRequest("/notifications/unread-summary", { authenticated: true });
}

/** `listUnreadNotificationItems`. */
export async function listUnreadNotificationItems(module) {
  return apiRequest(`/notifications/unread-items${toQueryString({ module })}`, {
    authenticated: true,
  });
}

/** `markNotificationsAsRead`: o corpo leva uma só das duas formas. */
export async function markNotificationsAsRead(input) {
  return apiRequest("/notifications/read", {
    method: "POST",
    authenticated: true,
    body: input,
  });
}

/** `markAllNotificationsAsRead`: sem corpo. */
export async function markAllNotificationsAsRead() {
  return apiRequest("/notifications/read-all", { method: "POST", authenticated: true });
}

/** `registerPushDevice`: HTTP 204. O token nunca vai a log. */
export async function registerPushDevice({ deviceIdentifier, platform, pushToken }) {
  await apiRequest("/notifications/push-device", {
    method: "PUT",
    authenticated: true,
    body: { deviceIdentifier, platform, pushToken },
  });
}

/** `removePushDevice`: HTTP 204. O identificador vai no corpo, fora dos logs de acesso. */
export async function removePushDevice({ deviceIdentifier }) {
  await apiRequest("/notifications/push-device/remove", {
    method: "POST",
    authenticated: true,
    body: { deviceIdentifier },
  });
}
