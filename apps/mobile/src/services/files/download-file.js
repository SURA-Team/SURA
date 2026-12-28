import { ApiRequestError } from "../http/errors";
import { readLocalFile } from "./local-file";

// Prazo para baixar o arquivo inteiro: 25 MB, o máximo de um documento, numa
// conexão lenta. Sem ele, um armazenamento inacessível deixa a tela carregando.
export const DOWNLOAD_TIMEOUT_MS = 120 * 1000;

/**
 * Baixa o conteúdo pela URL assinada para a memória, sem gravar no aparelho nem
 * no cache (SPEC-001, pesquisa R10; ADR-015). Não envia o access token: a URL já
 * traz a autorização. No modo mock, um arquivo enviado nesta execução tem uma
 * `uri` local, lida do próprio aparelho.
 *
 * @param {string} url
 * @param {{ signal?: AbortSignal }} [options] `signal` interrompe o download.
 * @returns {Promise<Uint8Array>}
 */
export async function downloadFileBytes(url, { signal } = {}) {
  if (/^file:/i.test(url)) return (await readLocalFile(url)).body;

  const controller = new AbortController();
  const abort = () => controller.abort();
  if (signal?.aborted) abort();
  signal?.addEventListener("abort", abort);
  const timeoutId = setTimeout(abort, DOWNLOAD_TIMEOUT_MS);

  try {
    const response = await fetch(url, {
      cache: "no-store",
      credentials: "omit",
      signal: controller.signal,
    });
    if (!response.ok) {
      throw new ApiRequestError("Não foi possível carregar o arquivo.", {
        status: response.status,
        code: "FILE_DOWNLOAD_FAILED",
      });
    }
    return new Uint8Array(await response.arrayBuffer());
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;
    throw new ApiRequestError("Não foi possível carregar o arquivo.", {
      status: 0,
      code: error?.name === "AbortError" ? "REQUEST_TIMEOUT" : "NETWORK_ERROR",
      cause: error,
    });
  } finally {
    clearTimeout(timeoutId);
    signal?.removeEventListener("abort", abort);
  }
}
