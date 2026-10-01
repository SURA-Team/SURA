import { File, Paths } from "expo-file-system";
import { Platform } from "react-native";
import { deleteDeviceIdentifier } from "./device-identifier";
import { clearSession } from "./token-storage";

const INSTALL_MARKER_NAME = "sura-install-marker";

/**
 * Garante que uma reinstalação comece sem identificador nem tokens antigos.
 *
 * No iOS o Keychain sobrevive à desinstalação, e o SecureStore devolveria o
 * identificador e o refresh token da instalação anterior. Os arquivos do app, ao
 * contrário, são apagados. Sem o marcador, o app trata a abertura como primeira
 * instalação: apaga identificador e tokens e só então grava o marcador. O
 * identificador novo é gerado no próximo login (TASK-AUTH-019, critério 3).
 *
 * Precisa terminar antes de qualquer leitura de sessão ou de identificador.
 */
export async function ensureFreshInstallState() {
  if (Platform.OS === "web") return;

  const marker = new File(Paths.document, INSTALL_MARKER_NAME);
  if (marker.exists) return;

  await clearSession();
  await deleteDeviceIdentifier();

  marker.create();
  marker.write("1");
}
