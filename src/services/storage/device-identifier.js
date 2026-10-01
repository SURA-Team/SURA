import * as Crypto from "expo-crypto";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

// Chave fora de `STORAGE_KEYS` (token-storage.js): logout e `clearSession` não
// apagam o identificador, que é reutilizado em todos os logins do aparelho
// (TASK-AUTH-019, ADR-005 "Refresh token e dispositivo").
const DEVICE_IDENTIFIER_KEY = "sura.device.identifier";

const secureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

/**
 * Devolve o identificador de dispositivo, gerando-o no primeiro uso.
 *
 * O valor é um UUID v4 de fonte criptograficamente segura (`Crypto.randomUUID`),
 * sem relação com identificadores do sistema operacional ou do aparelho. Ele só
 * deve ser enviado à Auth API: não registre o valor em log nem em relatório de
 * erro.
 *
 * Na web devolve `null`: a versão web está fora da TASK-AUTH-019.
 */
export async function getOrCreateDeviceIdentifier() {
  if (Platform.OS === "web") return null;

  const storedIdentifier = await SecureStore.getItemAsync(
    DEVICE_IDENTIFIER_KEY,
    secureStoreOptions,
  );
  if (storedIdentifier) return storedIdentifier;

  const deviceIdentifier = Crypto.randomUUID();
  await SecureStore.setItemAsync(
    DEVICE_IDENTIFIER_KEY,
    deviceIdentifier,
    secureStoreOptions,
  );
  return deviceIdentifier;
}

/** Usado apenas quando o app detecta uma instalação nova (install-marker.js). */
export async function deleteDeviceIdentifier() {
  if (Platform.OS === "web") return;

  await SecureStore.deleteItemAsync(DEVICE_IDENTIFIER_KEY, secureStoreOptions);
}
