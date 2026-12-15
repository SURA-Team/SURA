import { Asset } from "expo-asset";
import { File } from "expo-file-system";

/**
 * HTML da página local do visualizador, com o PDF.js embutido
 * (`scripts/build-pdf-viewer.mjs`). O que fica em disco é só essa página, que já
 * vem com o aplicativo, nunca o PDF. Na web, `viewer-page.web.js`.
 */
export async function loadViewerPage() {
  const asset = Asset.fromModule(require("../../../../../assets/pdf-viewer/viewer.html"));
  await asset.downloadAsync();
  return new File(asset.localUri ?? asset.uri).text();
}
