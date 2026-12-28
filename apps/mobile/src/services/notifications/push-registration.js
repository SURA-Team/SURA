import Constants from "expo-constants";
import { Platform } from "react-native";
import { getOrCreateDeviceIdentifier } from "../storage/device-identifier";
import { ensureNotificationChannels } from "./notification-channels";
import { registerPushDevice, removePushDevice } from "./notifications-service";
import { getNotificationsModule } from "./notifications-native";

// Registro do aparelho para push (SPEC-040, D9 e D14; ADR-060, itens 4 e 5).
//
// - A permissão é pedida uma vez, depois do primeiro login com o acesso
//   liberado; nas outras vezes o estado só é lido do sistema.
// - Com a permissão, o token nativo (FCM no Android, APNs no iPhone) é
//   registrado depois do login, a cada volta ao primeiro plano e quando o
//   sistema troca o token.
// - Sem a permissão, o aparelho não é registrado, e o registro que existia é
//   apagado.
// - Antes do logout, o registro feito nesta execução é removido, sem prender o
//   logout se a chamada falhar.
// - Na web, e no Android sem a configuração do FCM, nada é registrado.
//
// O token nunca vai a log.

export const PUSH_PERMISSION = Object.freeze({
  GRANTED: "granted",
  DENIED: "denied",
  UNDETERMINED: "undetermined",
  UNSUPPORTED: "unsupported",
});

// O logout espera a remoção no máximo por este tempo.
const REMOVAL_TIMEOUT_MS = 3000;

// Aparelho registrado nesta execução (o `deviceIdentifier`), e o último estado
// da permissão conferido: evita repetir a remoção a cada volta ao primeiro plano.
let registeredDevice = null;
let lastPermission = null;

/** Só para os testes. */
export function resetPushRegistration() {
  registeredDevice = null;
  lastPermission = null;
}

/** Se o aparelho foi registrado nesta execução. */
export function isPushDeviceRegistered() {
  return Boolean(registeredDevice);
}

/**
 * Se o aplicativo tem como receber push nesta plataforma: o iPhone usa o APNs
 * do próprio build; o Android precisa do `google-services.json` do Firebase,
 * que não fica no repositório (plano, contas `PENDENTE`).
 */
export function isPushConfigured() {
  if (Platform.OS === "ios") return true;
  if (Platform.OS === "android") return Boolean(Constants.expoConfig?.android?.googleServicesFile);
  return false;
}

/** Converte a resposta de permissão do `expo-notifications` num `PUSH_PERMISSION`. */
export function permissionFromResponse(response, Notifications = getNotificationsModule()) {
  if (!response) return PUSH_PERMISSION.UNDETERMINED;
  const iosStatus = response.ios?.status;
  const iosStatuses = Notifications?.IosAuthorizationStatus;
  if (
    response.granted ||
    (iosStatuses &&
      [iosStatuses.PROVISIONAL, iosStatuses.EPHEMERAL, iosStatuses.AUTHORIZED].includes(iosStatus))
  ) {
    return PUSH_PERMISSION.GRANTED;
  }
  if (response.status === "denied") return PUSH_PERMISSION.DENIED;
  return PUSH_PERMISSION.UNDETERMINED;
}

/** Estado atual da permissão, lido do sistema, sem pedir nada. */
export async function readPushPermission() {
  const Notifications = getNotificationsModule();
  if (!Notifications) return PUSH_PERMISSION.UNSUPPORTED;
  try {
    return permissionFromResponse(await Notifications.getPermissionsAsync(), Notifications);
  } catch {
    return PUSH_PERMISSION.UNDETERMINED;
  }
}

async function register(pushToken, context) {
  if (!pushToken) return;
  const deviceIdentifier = await getOrCreateDeviceIdentifier();
  if (!deviceIdentifier) return;
  await registerPushDevice({ deviceIdentifier, platform: Platform.OS, pushToken }, context);
  registeredDevice = deviceIdentifier;
}

async function removeRegistration(context) {
  const deviceIdentifier = registeredDevice ?? (await getOrCreateDeviceIdentifier());
  registeredDevice = null;
  if (!deviceIdentifier) return;
  await removePushDevice({ deviceIdentifier }, context);
}

/**
 * Confere a permissão e acerta o registro do aparelho. `requestPermission` pede
 * a permissão se o sistema ainda não perguntou. Devolve o `PUSH_PERMISSION`
 * atual. As falhas de rede não sobem: a próxima volta ao primeiro plano tenta
 * de novo.
 */
export async function syncPushRegistration({ requestPermission = false, context } = {}) {
  const Notifications = getNotificationsModule();
  if (!Notifications) return PUSH_PERMISSION.UNSUPPORTED;

  let response = null;
  try {
    response = await Notifications.getPermissionsAsync();
    if (
      requestPermission &&
      permissionFromResponse(response, Notifications) === PUSH_PERMISSION.UNDETERMINED &&
      response?.canAskAgain !== false
    ) {
      response = await Notifications.requestPermissionsAsync();
    }
  } catch {
    return PUSH_PERMISSION.UNDETERMINED;
  }

  const permission = permissionFromResponse(response, Notifications);
  const previous = lastPermission;
  lastPermission = permission;

  try {
    if (permission !== PUSH_PERMISSION.GRANTED) {
      // Apaga o registro que existia: o feito nesta execução ou, na primeira
      // conferência depois de a permissão ser retirada, o da execução anterior.
      if (permission === PUSH_PERMISSION.DENIED && (registeredDevice || previous !== permission)) {
        await removeRegistration(context);
      }
      return permission;
    }

    if (!isPushConfigured()) return permission;
    await ensureNotificationChannels();
    const token = await Notifications.getDevicePushTokenAsync();
    await register(token?.data, context);
  } catch {
    // Sem rede ou sem o serviço de push: tenta de novo na próxima volta.
  }
  return permission;
}

/**
 * Registra o token novo quando o sistema o troca. Devolve a função que para de
 * ouvir. `getContext` dá o contexto de quem está com a sessão no momento.
 */
export function subscribePushTokenChanges(getContext) {
  const Notifications = getNotificationsModule();
  if (!Notifications || !isPushConfigured()) return () => {};

  const subscription = Notifications.addPushTokenListener((token) => {
    if (lastPermission !== PUSH_PERMISSION.GRANTED) return;
    register(token?.data, getContext?.()).catch(() => {});
  });
  return () => subscription?.remove?.();
}

/**
 * Remove o registro feito nesta execução, antes do logout. Nunca falha e nunca
 * espera mais que alguns segundos: o logout segue de qualquer jeito, e o
 * registro esquecido vence em 7 dias (D9).
 */
export async function unregisterPushDevice({ context, timeoutMs = REMOVAL_TIMEOUT_MS } = {}) {
  if (!registeredDevice) return;
  const deviceIdentifier = registeredDevice;
  registeredDevice = null;

  let timer;
  const timeout = new Promise((resolve) => {
    timer = setTimeout(resolve, timeoutMs);
  });
  try {
    await Promise.race([removePushDevice({ deviceIdentifier }, context).catch(() => {}), timeout]);
  } finally {
    clearTimeout(timer);
  }
}
