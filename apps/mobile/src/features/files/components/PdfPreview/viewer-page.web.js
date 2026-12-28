import { Asset } from "expo-asset";

/** HTML da página local do visualizador, com o PDF.js embutido. */
export async function loadViewerPage() {
  const asset = Asset.fromModule(require("../../../../../assets/pdf-viewer/viewer.html"));
  const response = await fetch(asset.uri);
  if (!response.ok) throw new Error("Página do visualizador indisponível.");
  return response.text();
}
