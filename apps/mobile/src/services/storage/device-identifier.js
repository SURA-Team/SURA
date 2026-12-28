import * as Crypto from "expo-crypto";
import * as SecureStore from "expo-secure-store";
import { Platform } from "react-native";

// Fora de `STORAGE_KEYS` (token-storage.js) para o logout não apagar.
const DEVICE_IDENTIFIER_KEY = "sura.device.identifier";

const secureStoreOptions = {
  keychainAccessible: SecureStore.WHEN_UNLOCKED_THIS_DEVICE_ONLY,
};

// Identificador de dispositivo (TASK-AUTH-019): UUID aleatório criado no
// primeiro uso. Só vai para a Auth API; nunca registrar em log. Na web: `null`.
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

// Só para reinstalação (install-marker.js).
export async function deleteDeviceIdentifier() {
  if (Platform.OS === "web") return;

  await SecureStore.deleteItemAsync(DEVICE_IDENTIFIER_KEY, secureStoreOptions);
}
