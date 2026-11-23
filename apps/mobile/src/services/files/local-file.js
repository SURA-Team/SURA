import { File } from "expo-file-system";
import { ApiRequestError } from "../http/errors";
import { localFileReadError } from "./local-file-error";

// Leitura do arquivo escolhido no aparelho, no Android e no iOS. Na web,
// `local-file.web.js`. Não depende do modo (API ou mock).
//
// O `fetch(uri).blob()` de um `file://` não serve aqui: no Android, pelo Expo
// Go, a leitura que falha devolve o texto do erro ("File not found") como se
// fosse o arquivo, e esse texto ia para o armazenamento (TASK-ARQ-007). A
// leitura usa a classe `File` do `expo-file-system` (Expo SDK 57) e confere o
// resultado: arquivo inexistente, sem acesso ou vazio é `FILE_READ_FAILED`.

/**
 * Lê o arquivo inteiro. `body` são os bytes lidos (`Uint8Array`), enviados sem
 * conversão pela URL assinada; `size` é o tamanho desses bytes, o mesmo que vai
 * em `sizeBytes`; `type` é o tipo informado pelo sistema, ou vazio.
 *
 * @returns {Promise<{ body: Uint8Array, size: number, type: string }>}
 * @throws {ApiRequestError} `FILE_READ_FAILED`
 */
export async function readLocalFile(uri) {
  let bytes;
  let type;

  try {
    const file = new File(uri);
    if (!file.exists) throw localFileReadError();
    bytes = await file.bytes();
    type = file.type;
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;
    throw localFileReadError(error);
  }

  if (!(bytes instanceof Uint8Array) || bytes.byteLength === 0) {
    throw localFileReadError();
  }

  return { body: bytes, size: bytes.byteLength, type: type || "" };
}

/** Tamanho em bytes do arquivo local, ou `null` quando não for possível lê-lo. */
export async function readLocalFileSize(uri) {
  try {
    return (await readLocalFile(uri)).size;
  } catch {
    return null;
  }
}
