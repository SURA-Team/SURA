import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

const STORAGE_KEYS = Object.freeze({
  ACCESS_TOKEN: "sura.auth.access-token",
  REFRESH_TOKEN: "sura.auth.refresh-token",
  SESSION: "sura.auth.session",
});

const secureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

function getWebStorage() {
  if (Platform.OS !== "web") return null;

  try {
    return globalThis.sessionStorage;
  } catch {
    return null;
  }
}

async function setItem(key, value) {
  const webStorage = getWebStorage();
  if (webStorage) {
    webStorage.setItem(key, value);
    return;
  }

  await SecureStore.setItemAsync(key, value, secureStoreOptions);
}

async function getItem(key) {
  const webStorage = getWebStorage();
  if (webStorage) return webStorage.getItem(key);

  return SecureStore.getItemAsync(key, secureStoreOptions);
}

async function deleteItem(key) {
  const webStorage = getWebStorage();
  if (webStorage) {
    webStorage.removeItem(key);
    return;
  }

  await SecureStore.deleteItemAsync(key, secureStoreOptions);
}

export async function saveSession(session) {
  const sessionMetadata = {
    tokenType: session.tokenType,
    expiresIn: session.expiresIn,
    refreshExpiresIn: session.refreshExpiresIn,
    sessionInactivityTimeout: session.sessionInactivityTimeout,
    sessionAbsoluteTimeout: session.sessionAbsoluteTimeout,
    sessionExpiresAt: session.sessionExpiresAt,
    sessionExpiresIn: session.sessionExpiresIn,
    activityPromptAfter: session.activityPromptAfter,
    requiresActivityConfirmation: session.requiresActivityConfirmation,
    user: session.user,
  };

  try {
    await setItem(STORAGE_KEYS.ACCESS_TOKEN, session.accessToken);

    if (session.refreshToken) {
      await setItem(STORAGE_KEYS.REFRESH_TOKEN, session.refreshToken);
    } else {
      await deleteItem(STORAGE_KEYS.REFRESH_TOKEN);
    }

    await setItem(STORAGE_KEYS.SESSION, JSON.stringify(sessionMetadata));
  } catch (error) {
    await clearSession();
    throw error;
  }
}

export async function getAccessToken() {
  return getItem(STORAGE_KEYS.ACCESS_TOKEN);
}

export async function getRefreshToken() {
  return getItem(STORAGE_KEYS.REFRESH_TOKEN);
}

/**
 * Lê a sessão guardada sem decidir se ela ainda vale.
 *
 * Sem refresh token não há como retomar o acesso, e a função devolve `null`. A
 * validade fica com o servidor: uma sessão encerrada não é apagada aqui, porque
 * o refresh token ainda permite a retomada após o desbloqueio local
 * (ADR-005, "Retorno sem digitar a senha").
 */
export async function restoreSession() {
  const [accessToken, refreshToken, metadataValue] = await Promise.all([
    getAccessToken(),
    getRefreshToken(),
    getItem(STORAGE_KEYS.SESSION),
  ]);

  if (!refreshToken || !metadataValue) return null;

  try {
    const metadata = JSON.parse(metadataValue);

    return { ...metadata, accessToken, refreshToken };
  } catch {
    await clearSession();
    return null;
  }
}

export async function clearSession() {
  await Promise.all(
    Object.values(STORAGE_KEYS).map((key) => deleteItem(key)),
  );
}

