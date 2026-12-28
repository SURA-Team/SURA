import { File, UploadType } from "expo-file-system";
import { ApiRequestError } from "../http/errors";
import { localFileReadError } from "./local-file-error";

// Envio do binário pela URL assinada de escrita, no Android e no iOS, com o
// andamento em bytes (SPEC-001, FR-008; pesquisa R13). O arquivo vai direto do
// disco, sem carregar 25 MB na memória, pelo `File.createUploadTask` da API nova
// do `expo-file-system` do Expo SDK 58. Na web, `upload-binary.web.js`.

/**
 * Envio parado por este tempo, sem nenhum byte novo, vira `REQUEST_TIMEOUT`. O
 * limite conta a falta de andamento, e não a duração total: 25 MB numa conexão
 * lenta podem levar vários minutos sem estar travados.
 */
export const UPLOAD_STALL_TIMEOUT_MS = 60 * 1000;

function uploadError(code, status = 0, cause) {
  return new ApiRequestError("Não foi possível enviar o arquivo.", { status, code, cause });
}

/** Tamanho do arquivo escolhido, lido do próprio arquivo, sem ler o conteúdo. */
export async function readUploadFileSize(uri) {
  try {
    const file = new File(uri);
    if (!file.exists || !Number.isFinite(file.size) || file.size <= 0) return null;
    return file.size;
  } catch {
    return null;
  }
}

/**
 * `PUT` do arquivo, com o `Content-Type` declarado no `createFile`, que a
 * assinatura da URL exige (ADR-003).
 *
 * @param {{ uploadUrl: string, uri: string, contentType: string,
 *   onProgress?: (progress: { sentBytes: number, totalBytes: number }) => void,
 *   signal?: AbortSignal }} options
 * @throws {ApiRequestError} `FILE_READ_FAILED`, `NETWORK_ERROR`,
 *   `REQUEST_TIMEOUT`, `UPLOAD_CANCELED` ou `FILE_UPLOAD_FAILED` (recusa do
 *   armazenamento, com o `status` da resposta).
 */
export async function uploadBinary({ uploadUrl, uri, contentType, onProgress, signal }) {
  // Um sinal já cancelado não dispara o evento `abort`: confere antes de começar.
  if (signal?.aborted) throw uploadError("UPLOAD_CANCELED");
  let file;
  try {
    file = new File(uri);
  } catch (error) {
    throw localFileReadError(error);
  }
  if (!file.exists) throw localFileReadError();

  const controller = new AbortController();
  let stalled = false;
  let stallTimer = null;
  const restartStallTimer = () => {
    clearTimeout(stallTimer);
    stallTimer = setTimeout(() => {
      stalled = true;
      controller.abort();
    }, UPLOAD_STALL_TIMEOUT_MS);
  };
  const forwardAbort = () => controller.abort();
  signal?.addEventListener?.("abort", forwardAbort);

  const task = file.createUploadTask(uploadUrl, {
    httpMethod: "PUT",
    uploadType: UploadType.BINARY_CONTENT,
    headers: { "Content-Type": contentType },
    signal: controller.signal,
    onProgress: ({ bytesSent, totalBytes }) => {
      restartStallTimer();
      onProgress?.({ sentBytes: bytesSent, totalBytes });
    },
  });

  restartStallTimer();
  let result;
  try {
    result = await task.uploadAsync();
  } catch (error) {
    if (signal?.aborted) throw uploadError("UPLOAD_CANCELED", 0, error);
    if (stalled) throw uploadError("REQUEST_TIMEOUT", 0, error);
    throw uploadError("NETWORK_ERROR", 0, error);
  } finally {
    clearTimeout(stallTimer);
    signal?.removeEventListener?.("abort", forwardAbort);
  }

  if (result.status < 200 || result.status >= 300) {
    throw uploadError("FILE_UPLOAD_FAILED", result.status);
  }
}
