import {
  isPushForOpenItem,
  pushDataOf,
} from "@/services/notifications/notification-handler";
import { NOTIFICATION_MODULES, NOTIFICATION_SCREENS } from "@/services/notifications/notification-types";

// Aviso no topo do CHAT 28.02 (SPEC-028, FR-009; plano, D9). Com o aplicativo
// aberto, o push do Chat de outra conversa aparece como este aviso, no lugar
// do aviso do sistema. O servidor já aplicou o silêncio, a menção e o @todos;
// o aplicativo só esconde o da conversa aberta. Sem push não há aviso.
//
// Decisões da UX/UI (2026-12-19): o aviso mostra o título do push, que no
// grupo é "Remetente em Nome da conversa", e este texto fixo; o toque abre a
// conversa. No lugar do avatar, o ícone do tipo da conversa, porque o título
// do push não dá as iniciais de ninguém; o aviso some em 5 s; o mesmo texto
// vale para menção, @todos e solicitação.

export const IN_APP_NOTICE_TEXT = "Nova mensagem · toque para abrir";

// Tempo na tela antes de sumir sozinho (UX/UI, 2026-12-19).
export const IN_APP_NOTICE_DURATION_MS = 5000;

// Ícone do tipo da conversa, como em `describeConversation`; a solicitação,
// sem `conversationType`, é sempre 1 pra 1.
const ICON_BY_CONVERSATION_TYPE = { direct: "thread", group: "users", channel: "hash" };

function paramsOf(data) {
  if (typeof data.params !== "string") return data.params ?? null;
  try {
    return JSON.parse(data.params);
  } catch {
    return null;
  }
}

/** Ícone do aviso pelo `conversationType` do push. */
export function inAppNoticeIconOf(data) {
  const type = paramsOf(data)?.conversationType ?? data.conversationType;
  return ICON_BY_CONVERSATION_TYPE[type] ?? "thread";
}

function conversationIdOf(data) {
  const params = paramsOf(data);
  const id = params?.conversationId ?? data.conversationId;
  return id === undefined || id === null || id === "" ? null : String(id);
}

/**
 * O aviso do push recebido com o aplicativo aberto, ou `null` quando ele não
 * vira aviso no topo: outro módulo, outra tela de destino, sem conversa ou a
 * conversa que já está aberta. `{ key, title, icon, data }`.
 */
export function inAppNoticeOf(notification) {
  const data = pushDataOf(notification);
  if (data.module !== NOTIFICATION_MODULES.CHAT) return null;
  if (data.screen !== NOTIFICATION_SCREENS.CONVERSATION) return null;
  if (!conversationIdOf(data)) return null;
  if (isPushForOpenItem(data)) return null;

  const content = notification?.request?.content ?? {};
  return {
    key: notification?.request?.identifier ?? `${data.itemId}-${Date.now()}`,
    title: typeof content.title === "string" ? content.title : "",
    icon: inAppNoticeIconOf(data),
    data,
  };
}
