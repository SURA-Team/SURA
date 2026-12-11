import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./files-service.api";
import * as mockImplementation from "./files-service.mock";
import { readLocalFileSize } from "./local-file";
import { localFileReadError } from "./local-file-error";
import { IMAGES_ONLY_POLICY } from "./upload-policy";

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
// Falhas em que a URL de escrita continua valendo: a nova tentativa reaproveita o
// registro (FR-009).
const REUSABLE_UPLOAD_ERRORS = new Set([
  "NETWORK_ERROR",
  "REQUEST_TIMEOUT",
  "FILE_READ_FAILED",
  "UPLOAD_CANCELED",
]);
// Falhas da confirmação em que o conteúdo já está no armazenamento: a nova
// tentativa só confirma de novo.
const RETRYABLE_COMPLETION_ERRORS = new Set([
  "NETWORK_ERROR",
  "REQUEST_TIMEOUT",
  "SERVICE_UNAVAILABLE",
]);

/**
 * O registro criado numa tentativa anterior pode ser reaproveitado na seguinte
 * enquanto a URL de escrita valer. Assim a repetição depois de uma falha só no
 * envio do binário não deixa outro registro órfão em verificação (FR-009).
 */
function canReuseUpload(pendingUpload) {
  const expiresAt = Date.parse(pendingUpload?.uploadUrlExpiresAt ?? "");
  return (
    Boolean(pendingUpload?.uploadUrl) &&
    Number.isFinite(expiresAt) &&
    expiresAt - Date.now() > UPLOAD_URL_SAFETY_MS
  );
}

// Política guardada na sessão do aplicativo (pesquisa R4). A reserva não é
// guardada: a próxima abertura do envio pergunta de novo.
let cachedUploadPolicy = null;

/**
 * Política de envio do ambiente (`getFileUploadPolicy`). Sem resposta, só
 * imagens, que todo ambiente aceita; o servidor confere de novo (pesquisa R4).
 */
export async function getFileUploadPolicy(context) {
  if (cachedUploadPolicy) return cachedUploadPolicy;
  try {
    cachedUploadPolicy = await implementation().getFileUploadPolicy(context);
    return cachedUploadPolicy;
  } catch (error) {
    if (error?.code === "SESSION_ENDED") throw error;
    return IMAGES_ONLY_POLICY;
  }
}

/** Esquece a política guardada, como ao sair da sessão. Usado também pelos testes. */
export function resetUploadPolicyCache() {
  cachedUploadPolicy = null;
}

export async function completeFileUpload(fileId, context) {
  return implementation().completeFileUpload(fileId, context);
}

export async function renewFileUploadUrl(fileId, context) {
  return implementation().renewFileUploadUrl(fileId, context);
}

export async function listFileUploaders(params, context) {
  return implementation().listFileUploaders(params, context);
}

export async function getFileReadUrls(fileIds, context) {
  return implementation().getFileReadUrls(fileIds, context);
}

/**
 * Envio de um arquivo em três chamadas (ADR-015; SPEC-001, R1): cria o registro,
 * envia o binário pela URL assinada, com o andamento em bytes (FR-008), e
 * confirma o envio, quando a verificação começa no servidor. O arquivo volta em
 * verificação (`quarantined`); só o servidor o libera (ADR-023).
 *
 * @param {{ uri: string, name?: string, contentType: string, sizeBytes?: number | null,
 *   purpose?: string }} file `purpose` padrão `general`, a biblioteca. Na API,
 *   `sizeBytes` é sempre o tamanho lido do próprio arquivo; no mock, sem
 *   `sizeBytes`, o tamanho é lido do arquivo.
 * @param {object} context
 * @param {{ pendingUpload?: object,
 *   onProgress?: (progress: { sentBytes: number, totalBytes: number }) => void,
 *   signal?: AbortSignal }} [options] `pendingUpload` é o registro de uma
 *   tentativa que falhou (`error.pendingUpload`), reaproveitado na nova.
 * @returns {Promise<{ fileId: string, status: string }>}
 * @throws a falha que permite nova tentativa leva `pendingUpload`.
 */
export async function sendFile(
  { uri, name, contentType, sizeBytes, purpose },
  context,
  { pendingUpload, onProgress, signal } = {},
) {
  const service = implementation();
  const reusable = canReuseUpload(pendingUpload) ? pendingUpload : null;

  // O conteúdo já chegou numa tentativa anterior: falta só a confirmação.
  if (pendingUpload?.contentSent) {
    return confirmUpload(service, pendingUpload, context);
  }

  // O tamanho vem antes do `createFile`: é o tamanho do próprio arquivo, e uma
  // leitura que falha não cria o registro (TASK-ARQ-007).
  const resolvedSize = await service.readFileSize({ uri, sizeBytes }, context);
  if (!Number.isFinite(resolvedSize) || resolvedSize <= 0) {
    const error = localFileReadError();
    if (reusable) error.pendingUpload = reusable;
    throw error;
  }

  const created =
    reusable ??
    (await service.createFile({ name, contentType, sizeBytes: resolvedSize, purpose }, context));

  try {
    await service.sendFileContent({
      uploadUrl: created.uploadUrl,
      uri,
      contentType,
      sizeBytes: resolvedSize,
      onProgress,
      signal,
    });
  } catch (error) {
    // Só a falha de rede, de leitura ou o cancelamento deixam a URL
    // reaproveitável. Uma recusa do armazenamento (como 403 da URL vencida) pede
    // um registro novo.
    if (REUSABLE_UPLOAD_ERRORS.has(error?.code)) error.pendingUpload = created;
    throw error;
  }

  return confirmUpload(service, created, context);
}

async function confirmUpload(service, upload, context) {
  try {
    const file = await service.completeFileUpload(upload.fileId, context);
    return { fileId: upload.fileId, status: file?.status ?? upload.status };
  } catch (error) {
    if (RETRYABLE_COMPLETION_ERRORS.has(error?.code)) {
      error.pendingUpload = { ...upload, contentSent: true };
    } else if (error?.code === "FILE_CONTENT_NOT_RECEIVED" && canReuseUpload(upload)) {
      // O armazenamento não guardou o conteúdo: a nova tentativa o envia de novo.
      error.pendingUpload = { ...upload, contentSent: false };
    }
    throw error;
  }
}

export { readLocalFileSize };

/**
 * Envia uma imagem e devolve `{ fileId }`, para ser informado à entidade que a
 * usa: `propertyPhoto` para a foto da propriedade (D1) e `profilePhoto` para a
 * foto de perfil.
 */
export async function uploadImage({ uri, name, contentType, sizeBytes, purpose }) {
  return implementation().uploadImage({ uri, name, contentType, sizeBytes, purpose });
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

export {
  FILE_PURPOSES,
  IMAGES_ONLY_POLICY,
  limitFor,
  typesForPurpose,
} from "./upload-policy";
