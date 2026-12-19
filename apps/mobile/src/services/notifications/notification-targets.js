import { getConversation } from "../chat/chat-service";
import { getFile } from "../files/files-service";
import { getFolderEmergencyAccess } from "../files/folders-service";
import { getTask } from "../tasks/tasks-service";
import { getMyProfile } from "../users/users-service";
import { NOTIFICATION_ROUTES } from "./notification-routes";
import { NOTIFICATION_SCREENS } from "./notification-types";

export { NOTIFICATION_ROUTES };

// Destino do toque no aviso, da central ou do push (SPEC-040, FR-008 e D12).
// Cada `NotificationScreen` tem uma entrada: ela confere o item no serviço do
// módulo antes de navegar e devolve a rota. A regra de quem vê continua no
// servidor do módulo: HTTP 404 ou 403 abre o NOTIF 40.10. Sem conexão, abre a
// tela do item, que já trata esse estado. A tela que o aplicativo não conhece
// abre a central.

const CENTER = Object.freeze({ pathname: NOTIFICATION_ROUTES.CENTER });
const UNAVAILABLE = Object.freeze({ pathname: NOTIFICATION_ROUTES.UNAVAILABLE });
// A tarefa tem o indisponível próprio, que leva a Minhas tarefas (TAR 37.05). Com o
// `taskId`, ele marca como lidos os avisos dela, que não abre mais no detalhe.
const taskUnavailable = (taskId) => ({
  pathname: NOTIFICATION_ROUTES.TASK_UNAVAILABLE,
  ...(taskId ? { params: { taskId } } : {}),
});
const UNAVAILABLE_STATUSES = new Set([403, 404]);

/** Erro que significa "o item não existe mais ou a pessoa não o vê mais". */
export function isItemUnavailable(error) {
  return UNAVAILABLE_STATUSES.has(error?.status);
}

/**
 * Confere o item e devolve a rota dele, o NOTIF 40.10 se ele não está mais
 * disponível, ou a rota do item, sem conferir, quando a conferência não chega
 * ao servidor ou falha por outro motivo: a tela do item mostra o erro.
 */
async function checked(route, check, unavailable = UNAVAILABLE) {
  try {
    await check();
    return route;
  } catch (error) {
    return isItemUnavailable(error) ? unavailable : route;
  }
}

const TARGETS = {
  // O push agrupado traz `groupId`: a central abre com os avisos do grupo no
  // topo (NOTIF 40.09; DEC-115 q2).
  [NOTIFICATION_SCREENS.CENTER]: async ({ params }) =>
    params?.groupId ? { pathname: NOTIFICATION_ROUTES.CENTER, params: { groupId: params.groupId } } : CENTER,

  [NOTIFICATION_SCREENS.FILE]: async ({ params }, context) => {
    const fileId = params?.fileId;
    if (!fileId) return UNAVAILABLE;
    return checked({ pathname: NOTIFICATION_ROUTES.FILE, params: { id: fileId } }, () =>
      getFile(fileId, context),
    );
  },

  // O arquivo recusado já foi removido: o ARQ 01.21 abre sem consulta (D12).
  [NOTIFICATION_SCREENS.REJECTED_FILE]: async ({ params }) => {
    const fileId = params?.fileId;
    return fileId
      ? { pathname: NOTIFICATION_ROUTES.REJECTED_FILE, params: { fileId } }
      : { pathname: NOTIFICATION_ROUTES.REJECTED_FILE };
  },

  // Aviso de tarefa (SPEC-037, D12): o servidor do módulo aplica a regra de quem vê
  // da SPEC-035. Sem conexão, o detalhe abre com os últimos dados ou avisa que
  // precisa de internet (TAR 37.06).
  [NOTIFICATION_SCREENS.TASK_DETAIL]: async ({ params, itemId }, context) => {
    const taskId = params?.taskId ?? itemId;
    if (!taskId) return taskUnavailable();
    return checked(
      { pathname: NOTIFICATION_ROUTES.TASK, params: { id: taskId } },
      () => getTask(taskId, context),
      taskUnavailable(taskId),
    );
  },

  // Aviso aos responsáveis (SPEC-002, FR-018; ARQ 02.43 e 02.44).
  [NOTIFICATION_SCREENS.EMERGENCY_ACCESS]: async ({ params }, context) => {
    const { folderId, emergencyAccessId } = params ?? {};
    if (!folderId || !emergencyAccessId) return UNAVAILABLE;
    return checked(
      { pathname: NOTIFICATION_ROUTES.EMERGENCY_ACCESS, params: { id: folderId, emergencyAccessId } },
      () => getFolderEmergencyAccess(folderId, emergencyAccessId, context),
    );
  },

  // A foto do aviso precisa ser a recusada que está no perfil; a foto já
  // trocada abre o 40.10 (SPEC-040, cenário 5.1; D18).
  [NOTIFICATION_SCREENS.PROFILE_PHOTO]: async ({ itemId }, context) => {
    let profile;
    try {
      profile = await getMyProfile({ userId: context?.userId, email: context?.email });
    } catch (error) {
      return isItemUnavailable(error) ? UNAVAILABLE : CENTER;
    }
    const isCurrentRejectedPhoto =
      profile?.photoStatus === "rejected" && (!itemId || profile?.photoFileId === itemId);
    return isCurrentRejectedPhoto
      ? { pathname: NOTIFICATION_ROUTES.PROFILE_PHOTO, params: { fileId: profile.photoFileId } }
      : UNAVAILABLE;
  },

  // A conversa do Chat (SPEC-028, D7). O Chat diz se a pessoa ainda a vê; a
  // tela já vai à primeira mensagem não lida (SPEC-026).
  [NOTIFICATION_SCREENS.CONVERSATION]: async ({ params }, context) => {
    const conversationId = params?.conversationId;
    if (!conversationId) return UNAVAILABLE;
    return checked({ pathname: NOTIFICATION_ROUTES.CONVERSATION, params: { id: conversationId } }, () =>
      getConversation(conversationId, context),
    );
  },
};

/** Se o aplicativo conhece a tela. */
export function isKnownNotificationScreen(screen) {
  return Object.prototype.hasOwnProperty.call(TARGETS, screen);
}

/**
 * Rota do toque: `{ pathname, params? }`. `notification` traz `target`
 * (`{ screen, params }`) e `itemId`. `context` é `{ userId, email, roles }` de
 * quem está com a sessão; na API, só o token conta.
 */
export async function resolveNotificationTarget(notification, context = {}) {
  const screen = notification?.target?.screen;
  const resolve = isKnownNotificationScreen(screen) ? TARGETS[screen] : TARGETS[NOTIFICATION_SCREENS.CENTER];
  return resolve(
    { params: notification?.target?.params ?? {}, itemId: notification?.itemId },
    context,
  );
}
