import { ApiRequestError } from "../http/errors";
import { readLocalFile } from "./local-file";

// Envio do binário pela URL assinada na web, com o andamento em bytes pelo
// `upload.onprogress` do `XMLHttpRequest` (SPEC-001, FR-008; pesquisa R13). O
// `fetch` não informa o andamento do envio. No Android e no iOS,
// `upload-binary.js`.

/** Envio parado por este tempo, sem nenhum byte novo, vira `REQUEST_TIMEOUT`. */
export const UPLOAD_STALL_TIMEOUT_MS = 60 * 1000;

function uploadError(code, status = 0) {
  return new ApiRequestError("Não foi possível enviar o arquivo.", { status, code });
}

/** Tamanho do arquivo escolhido (`blob:` ou `data:` do seletor). */
export async function readUploadFileSize(uri) {
  try {
    return (await readLocalFile(uri)).size;
  } catch {
    return null;
  }
}

/** @see upload-binary.js */
export async function uploadBinary({ uploadUrl, uri, contentType, onProgress, signal }) {
  // Um sinal já cancelado não dispara o evento `abort`: confere antes de começar.
  if (signal?.aborted) throw uploadError("UPLOAD_CANCELED");
  const { body } = await readLocalFile(uri);
  if (signal?.aborted) throw uploadError("UPLOAD_CANCELED");

  await new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    let stallTimer = null;
    let stalled = false;
    const restartStallTimer = () => {
      clearTimeout(stallTimer);
      stallTimer = setTimeout(() => {
        stalled = true;
        request.abort();
      }, UPLOAD_STALL_TIMEOUT_MS);
    };
    const forwardAbort = () => request.abort();
    const finish = (callback) => {
      clearTimeout(stallTimer);
      signal?.removeEventListener?.("abort", forwardAbort);
      callback();
    };

    request.open("PUT", uploadUrl);
    request.setRequestHeader("Content-Type", contentType);
    request.upload.onprogress = (event) => {
      restartStallTimer();
      onProgress?.({ sentBytes: event.loaded, totalBytes: event.total || body.size });
    };
    request.onload = () =>
      finish(() =>
        request.status >= 200 && request.status < 300
          ? resolve()
          : reject(uploadError("FILE_UPLOAD_FAILED", request.status)),
      );
    request.onerror = () => finish(() => reject(uploadError("NETWORK_ERROR")));
    request.onabort = () =>
      finish(() =>
        reject(
          uploadError(
            signal?.aborted ? "UPLOAD_CANCELED" : stalled ? "REQUEST_TIMEOUT" : "NETWORK_ERROR",
          ),
        ),
      );

    signal?.addEventListener?.("abort", forwardAbort);
    restartStallTimer();
    request.send(body);
  });
}
