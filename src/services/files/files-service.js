import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./files-service.api";
import * as mockImplementation from "./files-service.mock";

// Fachada pública do Serviço de Arquivos (contrato `arquivos.openapi.yaml`).
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

/**
 * Envia uma imagem e devolve `{ fileId }`, para ser informado à entidade que a
 * usa (por exemplo, `photoFileId` da propriedade).
 */
export async function uploadImage({ uri, name, contentType, sizeBytes }) {
  return implementation().uploadImage({ uri, name, contentType, sizeBytes });
}

export {
  ACCEPTED_IMAGE_CONTENT_TYPES,
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
} from "./file-rules";
