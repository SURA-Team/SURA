import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./files-service.api";
import * as mockImplementation from "./files-service.mock";

// Fachada pública do Serviço de Arquivos. As telas importam sempre este módulo;
// a escolha entre API real e mock acontece aqui.
//
// O segundo argumento das operações é o contexto do usuário (`{ roles,
// userId }`), usado só pelo mock: na API o servidor obtém o usuário do token.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

export async function searchFiles(params, context) {
  return implementation().searchFiles(params, context);
}

export async function getFile(fileId, context) {
  return implementation().getFile(fileId, context);
}

export async function getFilePreviewUrl(fileId, context) {
  return implementation().getFilePreviewUrl(fileId, context);
}

export async function getFileUploaderOptions(context) {
  return implementation().getFileUploaderOptions(context);
}

/**
 * Envio em duas etapas do ADR-015: cria o registro e, com a URL assinada
 * devolvida, envia o binário direto ao armazenamento. O arquivo volta em
 * verificação (`quarantined`); só o servidor o libera (ADR-023).
 *
 * @param {{ uri: string, name?: string, contentType: string, sizeBytes: number,
 *   purpose?: "general" | "profilePhoto" }} file `purpose` padrão `general`;
 *   a foto de perfil usa `profilePhoto` e fica fora da busca (contrato).
 * @returns {Promise<{ fileId: string, status: string }>}
 */
export async function sendFile(
  { uri, name, contentType, sizeBytes, purpose },
  context,
) {
  const created = await implementation().createFile(
    { name, contentType, sizeBytes, purpose },
    context,
  );

  await implementation().uploadFileContent({
    uploadUrl: created.uploadUrl,
    uri,
    contentType,
  });

  return { fileId: created.fileId, status: created.status };
}

/**
 * Envia uma imagem e devolve `{ fileId }`, para ser informado à entidade que a
 * usa (por exemplo, `photoFileId` da propriedade).
 */
export async function uploadImage({ uri, name, contentType, sizeBytes }) {
  return implementation().uploadImage({ uri, name, contentType, sizeBytes });
}

export {
  ACCEPTED_CONTENT_TYPES,
  FILE_CONTENT_TYPES,
  FILE_CONTENT_TYPE_LABELS,
  FILE_MAX_BYTES,
  FILE_READ_ACCESS_MS,
  FILE_STATUS,
  FILE_VERIFICATION_DEADLINE_MS,
  isAcceptedContentType,
  resolveContentType,
} from "./file-types";

export {
  ACCEPTED_IMAGE_CONTENT_TYPES,
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
} from "./file-rules";
