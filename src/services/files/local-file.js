import { ApiRequestError } from "../http/errors";

// Leitura do arquivo escolhido no aparelho. Não depende do modo (API ou mock):
// é o mesmo `fetch` da `uri` local nos dois casos.

export async function readLocalFile(uri) {
  try {
    return await (await fetch(uri)).blob();
  } catch (error) {
    throw new ApiRequestError("Não foi possível ler o arquivo.", {
      status: 0,
      code: "FILE_READ_FAILED",
      cause: error,
    });
  }
}

/** Tamanho em bytes do arquivo local, ou `null` quando não for possível lê-lo. */
export async function readLocalFileSize(uri) {
  try {
    const { size } = await readLocalFile(uri);
    return Number.isFinite(size) ? size : null;
  } catch {
    return null;
  }
}
