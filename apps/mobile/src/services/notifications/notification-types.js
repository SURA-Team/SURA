// Vocabulário do contrato `notificacoes.openapi.yaml` (SPEC-040), compartilhado
// pela fachada, pela API, pelo mock e pelas telas.

/** `NotificationModule`: define o ícone e o nome do módulo na central. */
export const NOTIFICATION_MODULES = Object.freeze({
  CHAT: "chat",
  TASKS: "tasks",
  FILES: "files",
  USERS: "users",
  PROFILE: "profile",
});

/**
 * `NotificationType` do catálogo. O cliente trata um tipo que não conhece como
 * um aviso comum, com o `title` e o `summary` recebidos.
 */
export const NOTIFICATION_TYPES = Object.freeze({
  INVITATION_CANCELLED: "users.invitationCancelled",
  FILE_RELEASED: "files.fileReleased",
  FILE_REJECTED: "files.fileRejected",
  PHOTO_REJECTED: "profile.photoRejected",
  // Avisos de tarefa (SPEC-037): os de mudança e os de prazo.
  TASK_ASSIGNED: "tasks.taskAssigned",
  TASK_COMPLETED: "tasks.taskCompleted",
  TASK_RETURNED: "tasks.taskReturned",
  TASK_REASSIGNED: "tasks.taskReassigned",
  TASK_DUE_DATE_CHANGED: "tasks.dueDateChanged",
  TASK_DUE_EVE: "tasks.dueEve",
  TASK_DUE_TODAY: "tasks.dueToday",
  TASK_OVERDUE: "tasks.taskOverdue",
  EMERGENCY_ACCESS_OPENED: "files.emergencyAccessOpened",
});

/**
 * `NotificationScreen`: a tela que o toque abre. O valor que o aplicativo não
 * conhece abre a central.
 */
export const NOTIFICATION_SCREENS = Object.freeze({
  CENTER: "notificationCenter",
  FILE: "file",
  REJECTED_FILE: "rejectedFile",
  PROFILE_PHOTO: "profilePhoto",
  // Detalhe da tarefa, com `taskId` (SPEC-037, D12).
  TASK_DETAIL: "taskDetail",
  EMERGENCY_ACCESS: "emergencyAccess",
  // A conversa do Chat, com `conversationId` (SPEC-028, D7).
  CONVERSATION: "conversation",
});

/** `PushPlatform`. */
export const PUSH_PLATFORMS = Object.freeze({ ANDROID: "android", IOS: "ios" });

/** Avisos por página da central (D10; padrão do contrato). */
export const NOTIFICATIONS_PAGE_SIZE = 30;
export const NOTIFICATIONS_PAGE_MAX = 100;

/** Limites de `markNotificationsAsRead` e de `listUnreadNotificationItems`. */
export const MARK_AS_READ_MAX_IDS = 100;
export const UNREAD_ITEMS_MAX = 500;

/** Guarda da central (FR-019; DEC-110 q3). */
export const NOTIFICATION_RETENTION_DAYS = 30;
