import { Platform } from "react-native";
import { getNotificationsModule } from "./notifications-native";

// Canais do Android (SPEC-040, D7). O primeiro aviso de um grupo vai pelo canal
// com som; os seguintes, que substituem o cartão com a quantidade, vão pelo
// canal sem som. Quem escolhe o canal de cada push é o servidor, pelo
// `channel_id` da mensagem do FCM: os identificadores abaixo precisam ser os
// mesmos do emissor do `notifications-api`. No iPhone não há canal: o servidor
// manda ou não o campo `sound`.

export const NOTIFICATION_CHANNELS = Object.freeze({
  ALERT: "avisos",
  SILENT: "avisos-sem-som",
});

let channelsReady = null;

/** Cria os dois canais uma vez por execução; nada fora do Android. */
export function ensureNotificationChannels() {
  const Notifications = getNotificationsModule();
  if (Platform.OS !== "android" || !Notifications) return Promise.resolve();

  if (!channelsReady) {
    channelsReady = Promise.all([
      Notifications.setNotificationChannelAsync(NOTIFICATION_CHANNELS.ALERT, {
        name: "Avisos do S.U.R.A.",
        importance: Notifications.AndroidImportance.HIGH,
        sound: "default",
      }),
      Notifications.setNotificationChannelAsync(NOTIFICATION_CHANNELS.SILENT, {
        name: "Avisos agrupados, sem som",
        importance: Notifications.AndroidImportance.DEFAULT,
        sound: null,
        enableVibrate: false,
      }),
    ]).catch((error) => {
      // A próxima tentativa recria os canais.
      channelsReady = null;
      throw error;
    });
  }
  return channelsReady;
}

/** Só para os testes. */
export function resetNotificationChannels() {
  channelsReady = null;
}
