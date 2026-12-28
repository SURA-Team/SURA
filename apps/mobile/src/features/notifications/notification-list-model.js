import {
  NOTIFICATION_MODULES,
  NOTIFICATION_TYPES,
} from "@/services/notifications/notification-types";

// Modelo da central e do sino (SPEC-040, NOTIF 40.01 a 40.03): grupos por dia,
// hora, nome e ícone do módulo e autor de cada linha. Só apresentação: o texto,
// o lido e o contador vêm do servidor.

/** Acima disso, o sino mostra "99+" (contrato, `getNotificationUnreadSummary`). */
export const BELL_COUNT_LIMIT = 99;

const MODULE_LABELS = Object.freeze({
  [NOTIFICATION_MODULES.CHAT]: "Chat",
  [NOTIFICATION_MODULES.TASKS]: "Tarefas",
  [NOTIFICATION_MODULES.FILES]: "Arquivos",
  [NOTIFICATION_MODULES.USERS]: "Usuários",
  [NOTIFICATION_MODULES.PROFILE]: "Perfil",
});

// Ícones das linhas do 40.03, pelo tipo; o tipo que o aplicativo não conhece
// usa o do módulo e, sem ele, o sino.
const TYPE_ICONS = Object.freeze({
  [NOTIFICATION_TYPES.INVITATION_CANCELLED]: "user-plus",
  [NOTIFICATION_TYPES.FILE_RELEASED]: "check-circle",
  [NOTIFICATION_TYPES.FILE_REJECTED]: "x-circle",
  [NOTIFICATION_TYPES.PHOTO_REJECTED]: "user",
  [NOTIFICATION_TYPES.EMERGENCY_ACCESS_OPENED]: "shield",
});

const MODULE_ICONS = Object.freeze({
  [NOTIFICATION_MODULES.CHAT]: "at",
  [NOTIFICATION_MODULES.TASKS]: "task",
  [NOTIFICATION_MODULES.FILES]: "file-text",
  [NOTIFICATION_MODULES.USERS]: "users",
  [NOTIFICATION_MODULES.PROFILE]: "user",
});

const MONTHS = [
  "janeiro",
  "fevereiro",
  "março",
  "abril",
  "maio",
  "junho",
  "julho",
  "agosto",
  "setembro",
  "outubro",
  "novembro",
  "dezembro",
];

const pad = (value) => String(value).padStart(2, "0");

function startOfDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
}

/** Dias entre a data do aviso e hoje, no fuso do aparelho: 0 é hoje, 1 é ontem. */
export function daysAgo(occurredAt, now = new Date()) {
  const date = new Date(occurredAt);
  if (Number.isNaN(date.getTime())) return null;
  return Math.round((startOfDay(now) - startOfDay(date)) / (24 * 60 * 60 * 1000));
}

/**
 * Título do grupo: "HOJE" e "ONTEM", como no 40.03. Os dias anteriores não
 * estão no frame: o texto "12 DE DEZEMBRO" é proposto, no mesmo padrão.
 */
export function dayGroupLabel(occurredAt, now = new Date()) {
  const days = daysAgo(occurredAt, now);
  if (days === 0) return "HOJE";
  if (days === 1) return "ONTEM";
  const date = new Date(occurredAt);
  return `${date.getDate()} DE ${MONTHS[date.getMonth()].toUpperCase()}`;
}

/**
 * Hora da linha: "10:31" hoje e "Ontem, 18:00" ontem, como no 40.03. Antes
 * disso, "12/12, 18:00", proposto.
 */
export function formatNotificationTime(occurredAt, now = new Date()) {
  const date = new Date(occurredAt);
  if (Number.isNaN(date.getTime())) return "";
  const time = `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  const days = daysAgo(occurredAt, now);
  if (days === 0) return time;
  if (days === 1) return `Ontem, ${time}`;
  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}, ${time}`;
}

/** Nome do módulo na linha; o módulo desconhecido fica sem nome. */
export function moduleLabel(module) {
  return MODULE_LABELS[module] ?? null;
}

/** Ícone da linha. */
export function notificationIcon(notification) {
  return TYPE_ICONS[notification?.type] ?? MODULE_ICONS[notification?.module] ?? "bell";
}

/** O acesso de emergência pede atenção: ícone em âmbar (ARQ 02.43). */
export function isWarningNotification(notification) {
  return notification?.type === NOTIFICATION_TYPES.EMERGENCY_ACCESS_OPENED;
}

/** Linha de apoio: "09:12 · Usuários · Ana Souza" (40.03). */
export function notificationMeta(notification, now = new Date()) {
  return [
    formatNotificationTime(notification?.occurredAt, now),
    moduleLabel(notification?.module),
    notification?.actor?.name,
  ]
    .filter(Boolean)
    .join(" · ");
}

/**
 * Avisos em grupos por dia, na ordem recebida (o servidor já ordena do mais
 * novo para o mais antigo): `[{ key, label, items }]`.
 */
export function groupNotificationsByDay(items, now = new Date()) {
  const groups = [];
  for (const item of items ?? []) {
    const label = dayGroupLabel(item.occurredAt, now);
    const last = groups[groups.length - 1];
    if (last && last.label === label) last.items.push(item);
    else groups.push({ key: `${label}-${groups.length}`, label, items: [item] });
  }
  return groups;
}

/**
 * Grupos da central. Aberta pelo push agrupado (NOTIF 40.09; DEC-115 q2), a
 * central mostra primeiro, num só grupo, os avisos carregados com o `groupId`
 * do push, na ordem recebida e com o título do dia do mais novo deles; o resto
 * segue em grupos por dia. Sem `groupId`, ou sem aviso dele carregado, é o
 * mesmo que `groupNotificationsByDay`.
 */
export function groupNotificationsForCenter(items, { groupId, now = new Date() } = {}) {
  const list = items ?? [];
  const inGroup = groupId ? list.filter((item) => item.groupId === groupId) : [];
  if (inGroup.length === 0) return groupNotificationsByDay(list, now);
  const rest = list.filter((item) => item.groupId !== groupId);
  return [
    {
      key: `push-group-${groupId}`,
      label: dayGroupLabel(inGroup[0].occurredAt, now),
      items: inGroup,
      isPushGroup: true,
    },
    ...groupNotificationsByDay(rest, now),
  ];
}

/** Texto do contador do sino: "" sem não lidos, "99+" acima do limite. */
export function formatBellCount(count) {
  if (!Number.isFinite(count) || count <= 0) return "";
  return count > BELL_COUNT_LIMIT ? `${BELL_COUNT_LIMIT}+` : String(count);
}

/** Rótulo do sino para o leitor de tela, com o total exato. */
export function bellAccessibilityLabel(count) {
  if (!Number.isFinite(count) || count <= 0) return "Notificações, nenhuma não lida";
  return count === 1 ? "Notificações, 1 não lida" : `Notificações, ${count} não lidas`;
}

/** Rótulo da linha para o leitor de tela. */
export function notificationAccessibilityLabel(notification, now = new Date()) {
  return [
    notification?.isRead ? null : "Não lida",
    notification?.title,
    notification?.summary,
    notificationMeta(notification, now),
  ]
    .filter(Boolean)
    .join(". ");
}

/** Os avisos com a marca de lido aplicada, sem mudar a ordem. */
export function markItemsAsRead(items, ids) {
  const set = new Set(ids);
  return (items ?? []).map((item) => (set.has(item.id) ? { ...item, isRead: true } : item));
}

/** Acrescenta a página seguinte, sem repetir aviso. */
export function appendPage(items, nextItems) {
  const known = new Set((items ?? []).map((item) => item.id));
  return [...(items ?? []), ...(nextItems ?? []).filter((item) => !known.has(item.id))];
}
