import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import { buildInitialNotifications } from "../mocks/fixtures/notifications-fixtures";
import {
  MARK_AS_READ_MAX_IDS,
  NOTIFICATION_MODULES,
  NOTIFICATION_RETENTION_DAYS,
  NOTIFICATIONS_PAGE_MAX,
  NOTIFICATIONS_PAGE_SIZE,
  PUSH_PLATFORMS,
  UNREAD_ITEMS_MAX,
} from "./notification-types";

// Mock de cliente do Serviço de Notificações (SPEC-040, ADR-021), com o
// comportamento das operações públicas do contrato `notificacoes.openapi.yaml`:
// a central de cada colaborador, os contadores, o lido idempotente e o registro
// do aparelho. Guarda tudo em memória: recarregar o aplicativo volta ao estado
// inicial. Cada colaborador tem a própria central; o aviso de outra pessoa
// nunca é devolvido nem marcado.
//
// `context` é `{ userId }` de quem pergunta; na API, o servidor o obtém do token.

const DAY_MS = 24 * 60 * 60 * 1000;
const RETENTION_MS = NOTIFICATION_RETENTION_DAYS * DAY_MS;
const ANONYMOUS = "sem-usuario";
const MODULES = new Set(Object.values(NOTIFICATION_MODULES));
const PLATFORMS = new Set(Object.values(PUSH_PLATFORMS));
const CURSOR_PATTERN = /^p(\d{1,6})$/;

let centers;
let devices;
let scenario;

/**
 * Variações da central até o próximo `resetNotificationsMock`: `"empty"` (sem
 * avisos), `"error"` (HTTP 503) e `"offline"` (sem conexão, `status: 0`).
 */
export const NOTIFICATIONS_MOCK_SCENARIOS = Object.freeze({
  EMPTY: "empty",
  ERROR: "error",
  OFFLINE: "offline",
});

/** Liga uma variação; `null` desliga. */
export function setNotificationsMockScenario(value) {
  scenario = value;
}

/** Volta ao estado inicial. Só para os testes automatizados. */
export function resetNotificationsMock() {
  centers = new Map();
  devices = new Map();
  scenario = null;
}

resetNotificationsMock();

/**
 * Acrescenta um aviso à central de um colaborador, como se o servidor o
 * tivesse processado agora. Serve aos testes e à simulação de um push.
 */
export function addMockNotification(userId, notification) {
  const center = centerOf(userId);
  center.unshift({ isRead: false, ...notification });
  return notification;
}

/** Registros de aparelho guardados, por `deviceIdentifier`. Só para os testes. */
export function getMockPushDevices() {
  return new Map(devices);
}

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function validationError(field) {
  return error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", { field });
}

async function respond() {
  await mockLatency();
  if (scenario === NOTIFICATIONS_MOCK_SCENARIOS.ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível.");
  }
  if (scenario === NOTIFICATIONS_MOCK_SCENARIOS.OFFLINE) {
    throw error(0, "NETWORK_ERROR", "Sem conexão.");
  }
}

function centerOf(userId) {
  const key = userId || ANONYMOUS;
  if (!centers.has(key)) {
    centers.set(
      key,
      scenario === NOTIFICATIONS_MOCK_SCENARIOS.EMPTY ? [] : buildInitialNotifications(),
    );
  }
  return centers.get(key);
}

/** Avisos dos últimos 30 dias, do mais novo para o mais antigo (FR-019). */
function visibleOf(context) {
  if (scenario === NOTIFICATIONS_MOCK_SCENARIOS.EMPTY) return [];
  const limit = Date.now() - RETENTION_MS;
  return centerOf(context?.userId)
    .filter((item) => Date.parse(item.occurredAt) >= limit)
    .sort((a, b) => {
      const diff = Date.parse(b.occurredAt) - Date.parse(a.occurredAt);
      if (diff !== 0) return diff;
      return a.id < b.id ? 1 : -1;
    });
}

function unreadCountOf(context) {
  return visibleOf(context).filter((item) => !item.isRead).length;
}

function copy(item) {
  const { readAt: _readAt, ...rest } = item;
  return { ...rest, target: { ...item.target, params: { ...item.target.params } } };
}

/** `listNotifications`. */
export async function listNotifications({ cursor, limit } = {}, context = {}) {
  await respond();

  const pageSize = limit === undefined ? NOTIFICATIONS_PAGE_SIZE : limit;
  if (!Number.isInteger(pageSize) || pageSize < 1 || pageSize > NOTIFICATIONS_PAGE_MAX) {
    throw validationError("limit");
  }

  let offset = 0;
  if (cursor !== undefined && cursor !== null) {
    const match = CURSOR_PATTERN.exec(String(cursor));
    if (!match) throw validationError("cursor");
    offset = Number(match[1]);
  }

  const visible = visibleOf(context);
  const items = visible.slice(offset, offset + pageSize).map(copy);
  const next = offset + pageSize;
  return next < visible.length ? { items, nextCursor: `p${next}` } : { items };
}

/** `getNotificationUnreadSummary`. */
export async function getNotificationUnreadSummary(context = {}) {
  await respond();

  const unread = visibleOf(context).filter((item) => !item.isRead);
  const byModule = new Map();
  for (const item of unread) {
    const entry = byModule.get(item.module) ?? { count: 0, items: new Set() };
    entry.count += 1;
    entry.items.add(item.itemId);
    byModule.set(item.module, entry);
  }

  return {
    unreadCount: unread.length,
    modules: [...byModule.entries()].map(([module, entry]) => ({
      module,
      unreadCount: entry.count,
      unreadItemCount: entry.items.size,
    })),
  };
}

/** `listUnreadNotificationItems`. */
export async function listUnreadNotificationItems(module, context = {}) {
  await respond();
  if (!MODULES.has(module)) throw validationError("module");

  const itemIds = [];
  for (const item of visibleOf(context)) {
    if (item.module === module && !item.isRead && !itemIds.includes(item.itemId)) {
      itemIds.push(item.itemId);
    }
  }
  return {
    module,
    itemIds: itemIds.slice(0, UNREAD_ITEMS_MAX),
    hasMore: itemIds.length > UNREAD_ITEMS_MAX,
  };
}

function validateIds(values, field) {
  if (!Array.isArray(values) || values.length < 1 || values.length > MARK_AS_READ_MAX_IDS) {
    throw validationError(field);
  }
  if (values.some((value) => typeof value !== "string" || !value || value.length > 64)) {
    throw validationError(field);
  }
}

function markRead(predicate, context) {
  const now = new Date().toISOString();
  for (const item of visibleOf(context)) {
    if (!item.isRead && predicate(item)) {
      item.isRead = true;
      // A primeira hora de leitura não muda na repetição.
      item.readAt = now;
    }
  }
}

/** `markNotificationsAsRead`: exatamente uma das duas formas. */
export async function markNotificationsAsRead(input = {}, context = {}) {
  await respond();

  const keys = Object.keys(input ?? {});
  if (keys.length !== 1) throw validationError(keys.length ? keys[1] : "notificationIds");

  if (keys[0] === "notificationIds") {
    validateIds(input.notificationIds, "notificationIds");
    const ids = new Set(input.notificationIds);
    markRead((item) => ids.has(item.id), context);
  } else if (keys[0] === "items") {
    const { module, itemIds } = input.items ?? {};
    if (!MODULES.has(module)) throw validationError("items.module");
    validateIds(itemIds, "items.itemIds");
    const ids = new Set(itemIds);
    markRead((item) => item.module === module && ids.has(item.itemId), context);
  } else {
    throw validationError(keys[0]);
  }

  return { unreadCount: unreadCountOf(context) };
}

/** `markAllNotificationsAsRead`. */
export async function markAllNotificationsAsRead(context = {}) {
  await respond();
  markRead(() => true, context);
  return { unreadCount: unreadCountOf(context) };
}

function validateDeviceIdentifier(deviceIdentifier) {
  if (typeof deviceIdentifier !== "string" || !deviceIdentifier || deviceIdentifier.length > 256) {
    throw validationError("deviceIdentifier");
  }
}

/**
 * `registerPushDevice`: um registro por aparelho. O mesmo aparelho com outra
 * pessoa, ou o mesmo token em outro aparelho, substitui o anterior.
 */
export async function registerPushDevice(
  { deviceIdentifier, platform, pushToken } = {},
  context = {},
) {
  await respond();
  validateDeviceIdentifier(deviceIdentifier);
  if (!PLATFORMS.has(platform)) throw validationError("platform");
  if (typeof pushToken !== "string" || !pushToken || pushToken.length > 4096) {
    throw validationError("pushToken");
  }

  for (const [key, device] of devices) {
    if (device.pushToken === pushToken && key !== deviceIdentifier) devices.delete(key);
  }
  devices.set(deviceIdentifier, {
    userId: context?.userId ?? ANONYMOUS,
    platform,
    pushToken,
    registeredAt: new Date().toISOString(),
  });
}

/** `removePushDevice`: só apaga o registro de quem pede; o resto responde igual. */
export async function removePushDevice({ deviceIdentifier } = {}, context = {}) {
  await respond();
  validateDeviceIdentifier(deviceIdentifier);

  const device = devices.get(deviceIdentifier);
  if (device && device.userId === (context?.userId ?? ANONYMOUS)) devices.delete(deviceIdentifier);
}
