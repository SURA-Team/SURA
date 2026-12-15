import { Asset } from "expo-asset";
import { File } from "expo-file-system";

const VIEWER_PAGE = require("../../../../../assets/pdf-viewer/viewer.html");

/**
 * HTML da página local do visualizador, com o PDF.js embutido
 * (`scripts/build-pdf-viewer.mjs`). O que fica em disco é só essa página, que já
 * vem com o aplicativo, nunca o PDF. Na web, `viewer-page.web.js`.
 *
 * No Expo Go, a página vem do Metro por HTTP, e o `downloadAsync` do
 * `expo-asset` pode falhar sempre depois de criar uma pasta no lugar do arquivo
 * de cache (`EISDIR`). Nesse caso, a página é lida direto da rede, sem gravar
 * nada no aparelho. No aplicativo instalado, a página vem embutida e o caminho
 * normal vale.
 */
export async function loadViewerPage() {
  const asset = Asset.fromModule(VIEWER_PAGE);
  try {
    await asset.downloadAsync();
    return await new File(asset.localUri ?? asset.uri).text();
  } catch (error) {
    if (!/^https?:/i.test(asset.uri)) throw error;
    const response = await fetch(asset.uri, { cache: "no-store", credentials: "omit" });
    if (!response.ok) throw error;
    return response.text();
  }
}
