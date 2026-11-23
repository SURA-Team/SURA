import { safeFileName } from "./safe-file-name";

// Entrega na web de um arquivo recebido no corpo de uma resposta (ADR-018): os
// bytes viram um `Blob` local e um link `download` temporário o salva. O
// navegador não navega até a rota da API, e nenhum token vai para uma URL.
// No Android e no iOS, `deliver-file.js`.

export class FileDeliveryUnavailableError extends Error {
  constructor() {
    super("Este navegador não permite salvar arquivos.");
    this.name = "FileDeliveryUnavailableError";
  }
}

export async function deliverFile({ bytes, fileName, mimeType }) {
  if (typeof document === "undefined" || typeof URL?.createObjectURL !== "function") {
    throw new FileDeliveryUnavailableError();
  }

  const name = safeFileName(fileName);
  const url = URL.createObjectURL(new Blob([bytes], { type: mimeType }));
  const link = document.createElement("a");

  link.href = url;
  link.download = name;
  link.rel = "noopener";
  link.style.display = "none";
  document.body.appendChild(link);

  try {
    link.click();
  } finally {
    link.remove();
    // Depois do clique, para o navegador já ter começado a salvar.
    setTimeout(() => URL.revokeObjectURL(url), 0);
  }

  return { fileName: name };
}
