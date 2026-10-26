import { File, Paths } from "expo-file-system";
import { Platform } from "react-native";
import { deleteDeviceIdentifier } from "./device-identifier";
import { clearSession } from "./token-storage";

const INSTALL_MARKER_NAME = "sura-install-marker";

// No iOS, o Keychain sobrevive à desinstalação, mas os arquivos do app não.
// Sem o arquivo marcador, é uma instalação nova: apaga identificador e tokens.
// Rodar antes de qualquer leitura da sessão.
export async function ensureFreshInstallState() {
  if (Platform.OS === "web") return;

  const marker = new File(Paths.document, INSTALL_MARKER_NAME);
  if (marker.exists) return;

  await clearSession();
  await deleteDeviceIdentifier();

  marker.create();
  await marker.write("1");
}
