import { FILE_PURPOSES, sendFile } from "@/services/files/files-service";

// Envio dos arquivos de uma mensagem com anexo ao armazenamento (SPEC-029,
// T028; pesquisa, R8): cada arquivo pelo fluxo da SPEC-001 (`sendFile`, com o
// andamento em bytes), no máximo 3 ao mesmo tempo. A mensagem só vai ao Chat
// depois que todos terminaram (`useConversationMessages`, `sendAttachments`).
//
// A nova tentativa reaproveita o que já foi feito: o arquivo com `fileId` não
// é enviado de novo, e o que falhou no meio retoma o registro
// (`error.pendingUpload`, SPEC-001, R2).

/** Envios ao armazenamento ao mesmo tempo (pesquisa, R8). */
export const ATTACHMENT_UPLOAD_CONCURRENCY = 3;

/**
 * Envia os arquivos ainda sem `fileId`. `onItem(index, changes)` recebe o
 * andamento (`{ sentBytes, totalBytes }`), o `fileId` no fim e o
 * `pendingUpload` da falha. Termina quando todos acabaram; rejeita com a
 * primeira falha, depois que os em andamento terminaram.
 *
 * @param {{ uri: string, name?: string, contentType: string, sizeBytes?: number,
 *   fileId?: string, pendingUpload?: object }[]} items
 * @param {object} context quem envia (`{ roles, userId }`).
 * @param {{ upload?: typeof sendFile, onItem?: (index: number, changes: object) => void,
 *   concurrency?: number }} [options]
 * @returns {Promise<string[]>} os `fileId`, na ordem dos itens.
 */
export async function uploadAttachments(
  items,
  context,
  { upload = sendFile, onItem = () => {}, concurrency = ATTACHMENT_UPLOAD_CONCURRENCY } = {},
) {
  const fileIds = items.map((item) => item.fileId ?? null);
  const queue = items.map((_, index) => index).filter((index) => !fileIds[index]);
  let failure = null;

  async function worker() {
    while (queue.length > 0 && !failure) {
      const index = queue.shift();
      const item = items[index];
      try {
        const { fileId } = await upload(
          {
            uri: item.uri,
            name: item.name,
            contentType: item.contentType,
            sizeBytes: item.sizeBytes,
            purpose: FILE_PURPOSES.CHAT_ATTACHMENT,
          },
          context,
          {
            pendingUpload: item.pendingUpload,
            onProgress: ({ sentBytes, totalBytes }) => onItem(index, { sentBytes, totalBytes }),
          },
        );
        fileIds[index] = fileId;
        onItem(index, { fileId, pendingUpload: null });
      } catch (error) {
        onItem(index, { pendingUpload: error?.pendingUpload ?? item.pendingUpload ?? null });
        failure = failure ?? error;
      }
    }
  }

  const workers = Array.from({ length: Math.min(concurrency, queue.length) }, () => worker());
  await Promise.all(workers);
  if (failure) throw failure;

  return fileIds;
}
