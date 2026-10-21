import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import {
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
} from "./file-rules";

// Arquivos "enviados" na execução atual: `fileId` -> URI local. Não há
// armazenamento nem quarentena; o mock de propriedades usa este registro para
// devolver a `photoUrl` de uma foto recém-enviada.
const uploadedFiles = new Map();

function validationError(field) {
  return new ApiRequestError("Um ou mais campos são inválidos.", {
    status: 400,
    code: "VALIDATION_ERROR",
    details: { field },
  });
}

/** Mesmas recusas do `createFile` real: tipo e tamanho (ADR-015). */
// Sem tipo ou tamanho informados, o mock assume uma imagem pequena: a API real
// os lê do próprio arquivo.
export async function uploadImage({ uri, contentType: informedType, sizeBytes: informedSize }) {
  await mockLatency();

  const contentType = informedType || "image/jpeg";
  const sizeBytes = informedSize ?? 1;

  if (!isAcceptedImageContentType(contentType)) {
    throw validationError("contentType");
  }

  if (!Number.isFinite(sizeBytes) || sizeBytes < 1 || sizeBytes > FILE_MAX_SIZE_BYTES) {
    throw validationError("sizeBytes");
  }

  const fileId = `file-upload-${uploadedFiles.size + 1}`;
  uploadedFiles.set(fileId, uri);

  return { fileId };
}

/** URI local de um arquivo enviado nesta execução, ou `null`. */
export function findMockUploadedFileUri(fileId) {
  return uploadedFiles.get(fileId) ?? null;
}
