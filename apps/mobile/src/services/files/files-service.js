import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./files-service.api";
import * as mockImplementation from "./files-service.mock";
import { readLocalFileSize } from "./local-file";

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

// Folga antes do fim da validade da URL de escrita: o envio do binário precisa
// começar e terminar antes dela.
const UPLOAD_URL_SAFETY_MS = 60 * 1000;
const REUSABLE_UPLOAD_ERRORS = new Set([
  "NETWORK_ERROR",
  "REQUEST_TIMEOUT",
  "FILE_READ_FAILED",
]);

/**
 * O registro criado numa tentativa anterior pode ser reaproveitado na seguinte
 * enquanto a URL de escrita valer. Assim a repetição depois de uma falha só no
 * envio do binário não deixa outro registro órfão em verificação (pendência da
 * especificação de UX/UI de Arquivos, seção 5.4).
 */
function canReuseUpload(pendingUpload) {
  const expiresAt = Date.parse(pendingUpload?.uploadUrlExpiresAt ?? "");
  return (
    Boolean(pendingUpload?.uploadUrl) &&
    Number.isFinite(expiresAt) &&
    expiresAt - Date.now() > UPLOAD_URL_SAFETY_MS
  );
}

/**
 * Envio em duas etapas do ADR-015: cria o registro e, com a URL assinada
 * devolvida, envia o binário direto ao armazenamento. O arquivo volta em
 * verificação (`quarantined`); só o servidor o libera (ADR-023).
 *
 * @param {{ uri: string, name?: string, contentType: string, sizeBytes?: number | null,
 *   purpose?: "general" | "profilePhoto" }} file `purpose` padrão `general`;
 *   a foto de perfil usa `profilePhoto` e fica fora da busca (contrato). Na
 *   API, `sizeBytes` é sempre o tamanho do conteúdo lido; no mock, sem
 *   `sizeBytes`, o tamanho é lido do próprio arquivo.
 * @param {object} context
 * @param {{ pendingUpload?: object }} [options] registro de uma tentativa que
 *   falhou no envio do binário (`error.pendingUpload`), para ser reaproveitado.
 * @returns {Promise<{ fileId: string, status: string }>}
 * @throws a falha de rede ou de leitura no envio do binário leva
 *   `pendingUpload`, o registro criado.
 */
export async function sendFile(
  { uri, name, contentType, sizeBytes, purpose },
  context,
  { pendingUpload } = {},
) {
  // A leitura vem antes do `createFile`: `sizeBytes` é o tamanho do conteúdo
  // lido, e uma leitura que falha não cria o registro nem chama o envio
  // (TASK-ARQ-007). No mock, vale o tamanho informado pelo seletor.
  let content;
  let resolvedSize;
  try {
    ({ content, sizeBytes: resolvedSize } = await implementation().readFileContent(
      { uri, sizeBytes },
      context,
    ));
  } catch (error) {
    // O registro de uma tentativa anterior continua reaproveitável.
    if (canReuseUpload(pendingUpload)) error.pendingUpload = pendingUpload;
    throw error;
  }

  const created = canReuseUpload(pendingUpload)
    ? pendingUpload
    : await implementation().createFile(
        { name, contentType, sizeBytes: resolvedSize, purpose },
        context,
      );

  try {
    await implementation().uploadFileContent({
      uploadUrl: created.uploadUrl,
      uri,
      content,
      contentType,
    });
  } catch (error) {
    // Só a falha de rede ou de leitura do arquivo deixa a URL reaproveitável.
    // Uma recusa do armazenamento (como 403 da URL vencida) pede um registro
    // novo.
    if (REUSABLE_UPLOAD_ERRORS.has(error?.code)) error.pendingUpload = created;
    throw error;
  }

  return { fileId: created.fileId, status: created.status };
}

export { readLocalFileSize };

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
