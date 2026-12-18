// Código da página do visualizador de PDF (SPEC-001, FR-018; pesquisa R10). Roda
// no navegador: dentro da WebView no Android e no iOS, e de um `iframe` isolado na
// web. `build-pdf-viewer.mjs` o junta ao PDF.js em `assets/pdf-viewer/viewer.html`;
// ao alterá-lo, gere a página de novo com `npm run build:pdf-viewer`.
//
// A página só desenha: recebe os bytes do aplicativo, não acessa a rede (a
// política de conteúdo do HTML bloqueia) e não tem barra, link nem "baixar"
// (FR-019).

// Nitidez sem passar do limite de memória do canvas em aparelhos modestos.
const MAX_PIXEL_RATIO = 2;
const MAX_CANVAS_PIXELS = 8 * 1024 * 1024;

const pages = document.getElementById("pages");
const scroller = document.getElementById("scroller");
let chunks = [];
let currentPage = 0;

function send(message) {
  const text = JSON.stringify(message);
  if (window.ReactNativeWebView) window.ReactNativeWebView.postMessage(text);
  else window.parent.postMessage(text, "*");
}

function decodeBase64(text) {
  const binary = window.atob(text);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) bytes[index] = binary.charCodeAt(index);
  return bytes;
}

// Decodificadores e fontes que o PDF.js buscaria por URL: aqui vêm embutidos.
class EmbeddedDataFactory {
  async fetch({ filename }) {
    const data = window.SURA_PDF_DATA[filename];
    if (!data) throw new Error(`Sem o dado ${filename}.`);
    return decodeBase64(data);
  }
}

function canvasScale(viewport) {
  const ratio = Math.min(window.devicePixelRatio || 1, MAX_PIXEL_RATIO);
  const pixels = viewport.width * viewport.height * ratio * ratio;
  return pixels > MAX_CANVAS_PIXELS ? ratio * Math.sqrt(MAX_CANVAS_PIXELS / pixels) : ratio;
}

/** Desenha a página na largura disponível. Devolve como desfazer o desenho. */
function drawPage(pdf, holder, number) {
  let task = null;
  let canceled = false;

  (async () => {
    const page = await pdf.getPage(number);
    if (canceled) return;
    const base = page.getViewport({ scale: 1 });
    holder.style.aspectRatio = `${base.width} / ${base.height}`;
    const fit = page.getViewport({ scale: holder.clientWidth / base.width });
    const viewport = page.getViewport({ scale: fit.scale * canvasScale(fit) });
    const canvas = document.createElement("canvas");
    canvas.width = Math.max(1, Math.floor(viewport.width));
    canvas.height = Math.max(1, Math.floor(viewport.height));
    holder.replaceChildren(canvas);
    task = page.render({ canvas, viewport });
    await task.promise;
  })().catch((error) => {
    // Sem a primeira página não há pré-visualização; nas demais, o espaço fica em branco.
    if (!canceled && number === 1) send({ type: "failed", reason: String(error?.name ?? error) });
  });

  return () => {
    canceled = true;
    task?.cancel();
    const canvas = holder.firstChild;
    // Zerar o canvas libera a memória dele na hora, em vez de esperar a coleta.
    if (canvas) canvas.width = canvas.height = 0;
    holder.replaceChildren();
  };
}

function reportPage(total) {
  // A página atual é a que cruza o meio da área visível.
  const middle = scroller.scrollTop + scroller.clientHeight / 2;
  let low = 0;
  let high = total - 1;
  while (low < high) {
    const index = Math.ceil((low + high) / 2);
    if (pages.children[index].offsetTop <= middle) low = index;
    else high = index - 1;
  }
  if (low + 1 === currentPage) return;
  currentPage = low + 1;
  send({ type: "page", page: currentPage, pages: total });
}

async function open(data) {
  try {
    const pdf = await window.pdfjsLib.getDocument({
      data,
      BinaryDataFactory: EmbeddedDataFactory,
      disableWorkerRendering: true,
      enableXfa: false,
      verbosity: 0,
    }).promise;
    const first = (await pdf.getPage(1)).getViewport({ scale: 1 });

    const drawn = new Map();
    const observer = new IntersectionObserver(
      (entries) => {
        for (const entry of entries) {
          const holder = entry.target;
          if (entry.isIntersecting && !drawn.has(holder)) {
            drawn.set(holder, drawPage(pdf, holder, Number(holder.dataset.page)));
          } else if (!entry.isIntersecting && drawn.has(holder)) {
            drawn.get(holder)();
            drawn.delete(holder);
          }
        }
      },
      { root: scroller, rootMargin: "100% 0px" },
    );

    for (let number = 1; number <= pdf.numPages; number += 1) {
      const holder = document.createElement("div");
      holder.className = "page";
      holder.dataset.page = String(number);
      holder.style.aspectRatio = `${first.width} / ${first.height}`;
      pages.append(holder);
    }
    for (const holder of pages.children) observer.observe(holder);
    scroller.addEventListener("scroll", () => reportPage(pdf.numPages), { passive: true });
    reportPage(pdf.numPages);
  } catch (error) {
    // Inclui o PDF com senha: sem quem a informe, a abertura falha.
    send({ type: "failed", reason: String(error?.name ?? error) });
  }
}

// Android e iOS: o aplicativo manda os bytes em partes de base64.
window.suraPdf = {
  append(text) {
    chunks.push(decodeBase64(text));
    send({ type: "next" });
  },
  open() {
    const data = new Uint8Array(chunks.reduce((total, chunk) => total + chunk.length, 0));
    let offset = 0;
    for (const chunk of chunks) {
      data.set(chunk, offset);
      offset += chunk.length;
    }
    chunks = [];
    open(data);
  },
};

// Web: o aplicativo, que é a janela de fora, manda os bytes de uma vez.
window.addEventListener("message", (event) => {
  if (event.source === window.parent && event.data instanceof ArrayBuffer) {
    open(new Uint8Array(event.data));
  }
});
document.addEventListener("contextmenu", (event) => event.preventDefault());

send({ type: "next" });
