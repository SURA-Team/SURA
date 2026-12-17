// Gera `assets/pdf-viewer/viewer.html`, a página local do visualizador de PDF
// (SPEC-001, pesquisa R10): o PDF.js de `node_modules`, os decodificadores de
// imagem e as fontes de símbolos que ele usa, e `pdf-viewer-page.js`, tudo num
// arquivo só. Rode `npm run build:pdf-viewer` ao atualizar o `pdfjs-dist` ou ao
// alterar `pdf-viewer-page.js`; um teste confere se a página está em dia.
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const pdfjs = join(root, "node_modules", "pdfjs-dist");
export const VIEWER_PATH = join(root, "assets", "pdf-viewer", "viewer.html");

// JBIG2 e JPEG 2000 são comuns em documento digitalizado. As fontes cobrem os
// símbolos e marcadores que o aparelho não tem.
const EMBEDDED = [
  "wasm/jbig2.wasm",
  "wasm/openjpeg.wasm",
  "standard_fonts/FoxitSymbol.pfb",
  "standard_fonts/FoxitDingbats.pfb",
];

// Sem rede nenhuma: só o código do próprio arquivo e o WebAssembly embutido.
const POLICY = [
  "default-src 'none'",
  "script-src 'unsafe-inline' 'wasm-unsafe-eval'",
  "style-src 'unsafe-inline'",
  "font-src data: blob:",
  "img-src data: blob:",
].join("; ");

const STYLE = `
html, body { margin: 0; height: 100%; background: #f1f0ff; }
#scroller { position: relative; height: 100%; overflow: auto; -webkit-overflow-scrolling: touch; }
#pages { display: flex; flex-direction: column; gap: 8px; padding: 8px; box-sizing: border-box; }
.page { width: 100%; background: #fff; overflow: hidden; -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; }
.page canvas { display: block; width: 100%; height: 100%; }
`;

function inline(source) {
  return source.replaceAll("</script", "<\\/script").replaceAll("<!--", "\\x3C!--");
}

export async function buildViewer() {
  const { version } = JSON.parse(await readFile(join(pdfjs, "package.json"), "utf8"));
  // O worker, carregado na mesma página, dispensa um arquivo e uma URL à parte.
  const library = await readFile(join(pdfjs, "legacy", "build", "pdf.min.mjs"), "utf8");
  const worker = await readFile(join(pdfjs, "legacy", "build", "pdf.worker.min.mjs"), "utf8");
  const page = (await readFile(join(root, "scripts", "pdf-viewer-page.js"), "utf8")).replaceAll("\r\n", "\n");
  const data = {};
  for (const file of EMBEDDED) {
    data[file.split("/").pop()] = (await readFile(join(pdfjs, file))).toString("base64");
  }

  return `<!doctype html>
<!-- Gerado por scripts/build-pdf-viewer.mjs a partir do pdfjs-dist ${version} (Apache 2.0). Não edite. -->
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="${POLICY}">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=4">
<title>Pré-visualização</title>
<style>${STYLE}</style>
</head>
<body>
<div id="scroller"><div id="pages"></div></div>
<script>window.SURA_PDF_DATA = ${JSON.stringify(data)};</script>
<script type="module">${inline(library)}</script>
<script type="module">${inline(worker)}</script>
<script type="module">${inline(page)}</script>
</body>
</html>
`;
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  await mkdir(dirname(VIEWER_PATH), { recursive: true });
  await writeFile(VIEWER_PATH, await buildViewer());
  console.log(`Página gerada em ${VIEWER_PATH}`);
}
