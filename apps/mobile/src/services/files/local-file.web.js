import { ApiRequestError } from "../http/errors";
import { localFileReadError } from "./local-file-error";

// Leitura do arquivo escolhido no navegador (`blob:` ou `data:` do seletor). No
// Android e no iOS, `local-file.js`. A resposta é conferida: uma leitura que
// falha ou volta vazia é `FILE_READ_FAILED`, e nunca vai para o armazenamento
// (TASK-ARQ-007).

/**
 * @returns {Promise<{ body: Blob, size: number, type: string }>}
 * @throws {ApiRequestError} `FILE_READ_FAILED`
 */
export async function readLocalFile(uri) {
  let blob;

  try {
    const response = await fetch(uri);
    if (!response.ok) throw localFileReadError();
    blob = await response.blob();
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;
    throw localFileReadError(error);
  }

  if (!blob || !Number.isFinite(blob.size) || blob.size === 0) {
    throw localFileReadError();
  }

  return { body: blob, size: blob.size, type: blob.type || "" };
}

/** Tamanho em bytes do arquivo local, ou `null` quando não for possível lê-lo. */
export async function readLocalFileSize(uri) {
  try {
    return (await readLocalFile(uri)).size;
  } catch {
    return null;
  }
}
