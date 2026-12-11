import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./files-service.api";
import * as mockImplementation from "./files-service.mock";
import { readLocalFileSize } from "./local-file";
import { ApiRequestError } from "../http/errors";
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
// Respostas em que o registro não serve mais para uma nova tentativa: ele não
// existe, foi encerrado ou é de outra pessoa. A nova tentativa cria outro.
const CLOSED_UPLOAD_ERRORS = new Set(["FILE_NOT_FOUND", "FILE_UPLOAD_CLOSED", "FORBIDDEN"]);

/** A URL de escrita do registro ainda vale, com folga para o envio terminar. */
function canReuseUpload(pendingUpload) {
  const expiresAt = Date.parse(pendingUpload?.uploadUrlExpiresAt ?? "");
  return (
    Boolean(pendingUpload?.uploadUrl) &&
    Number.isFinite(expiresAt) &&
    expiresAt - Date.now() > UPLOAD_URL_SAFETY_MS
  );
}

/**
 * Falha em que a resposta não chegou ou o servidor falhou (rede, prazo, 5xx do
 * serviço ou do gateway, sem código): o registro continua valendo para a nova
 * tentativa.
 */
function isTransientFailure(error) {
  const status = Number(error?.status ?? 0);
  return status === 0 || status >= 500;
}

function canceledError() {
  return new ApiRequestError("Envio cancelado.", { status: 0, code: "UPLOAD_CANCELED" });
}

// O cancelamento é conferido entre as etapas: um "Cancelar" durante o
// `createFile` não deixa o envio do binário nem a confirmação começarem.
function throwIfCanceled(signal, pendingUpload) {
  if (!signal?.aborted) return;
  const error = canceledError();
  if (pendingUpload) error.pendingUpload = pendingUpload;
  throw error;
}

// Política guardada na sessão do aplicativo (pesquisa R4). A reserva não é
// guardada: a próxima abertura do envio pergunta de novo.
let cachedUploadPolicy = null;

/**
 * Política de envio do ambiente (`getFileUploadPolicy`). Sem resposta, ou com
 * uma resposta sem a lista de finalidades, só imagens, que todo ambiente aceita;
 * o servidor confere de novo (pesquisa R4).
 */
export async function getFileUploadPolicy(context) {
  if (cachedUploadPolicy) return cachedUploadPolicy;
  try {
    const policy = await implementation().getFileUploadPolicy(context);
    // A reserva não é guardada: a próxima abertura do envio pergunta de novo.
    if (policy !== IMAGES_ONLY_POLICY) cachedUploadPolicy = policy;
    return policy;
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
 * A nova tentativa de um envio que falhou reaproveita o registro (FR-009;
 * pesquisa R2): primeiro confirma, porque o conteúdo pode ter chegado; se não
 * chegou, envia de novo, pedindo outra URL de escrita se a anterior venceu. Só
 * cria outro registro se o anterior não existir mais ou estiver encerrado.
 *
 * @param {{ uri: string, name?: string, contentType: string, sizeBytes?: number | null,
 *   purpose?: string, folderId?: string }} file `purpose` padrão `general`, a
 *   biblioteca; `folderId` é a pasta de destino, sem ela o arquivo fica fora de
 *   pastas (SPEC-002, FR-021). Na API,
 *   `sizeBytes` é sempre o tamanho lido do próprio arquivo; no mock, sem
 *   `sizeBytes`, o tamanho é lido do arquivo.
 * @param {object} context
 * @param {{ pendingUpload?: object,
 *   onProgress?: (progress: { sentBytes: number, totalBytes: number }) => void,
 *   signal?: AbortSignal }} [options] `pendingUpload` é o registro de uma
 *   tentativa que falhou (`error.pendingUpload`), reaproveitado na nova.
 * @returns {Promise<{ fileId: string, status: string }>}
 * @throws a falha que permite nova tentativa no mesmo registro leva `pendingUpload`.
 */
export async function sendFile(
  { uri, name, contentType, sizeBytes, purpose, folderId },
  context,
  { pendingUpload, onProgress, signal } = {},
) {
  const service = implementation();
  throwIfCanceled(signal, pendingUpload);

  let upload = null;
  if (pendingUpload?.fileId) {
    upload = await resumeUpload(service, pendingUpload, context);
    if (upload?.confirmed) return upload.confirmed;
  }

  // O tamanho vem antes do `createFile`: é o tamanho do próprio arquivo, e uma
  // leitura que falha não cria o registro (TASK-ARQ-007).
  const resolvedSize = await service.readFileSize({ uri, sizeBytes }, context);
  if (!Number.isFinite(resolvedSize) || resolvedSize <= 0) {
    const error = localFileReadError();
    if (upload) error.pendingUpload = upload;
    throw error;
  }

  throwIfCanceled(signal, upload);
  const created =
    upload ??
    (await service.createFile(
      { name, contentType, sizeBytes: resolvedSize, purpose, folderId },
      context,
    ));
  throwIfCanceled(signal, created);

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
    // Qualquer falha no envio do binário mantém o registro: a nova tentativa
    // confirma antes e, se a URL venceu, pede outra.
    error.pendingUpload = created;
    throw error;
  }

  throwIfCanceled(signal, { ...created, contentSent: true });
  return confirmUpload(service, created, context);
}

/**
 * Retoma o registro de uma tentativa anterior. Devolve `{ confirmed }` se o
 * conteúdo já tinha chegado, o registro com uma URL de escrita válida se falta
 * enviá-lo, ou `null` se é preciso criar outro registro.
 */
async function resumeUpload(service, pendingUpload, context) {
  try {
    return { confirmed: await confirmUpload(service, pendingUpload, context) };
  } catch (error) {
    if (error?.code !== "FILE_CONTENT_NOT_RECEIVED") {
      if (CLOSED_UPLOAD_ERRORS.has(error?.code)) return null;
      throw error;
    }
  }

  if (canReuseUpload(pendingUpload)) return pendingUpload;
  try {
    return await service.renewFileUploadUrl(pendingUpload.fileId, context);
  } catch (error) {
    if (isTransientFailure(error)) {
      error.pendingUpload = pendingUpload;
      throw error;
    }
    // Registro encerrado, inexistente ou recusado: a nova tentativa cria outro.
    return null;
  }
}

async function confirmUpload(service, upload, context) {
  try {
    const file = await service.completeFileUpload(upload.fileId, context);
    return { fileId: upload.fileId, status: file?.status ?? upload.status };
  } catch (error) {
    if (isTransientFailure(error)) {
      // A resposta não chegou ou o servidor falhou: o conteúdo pode já estar no
      // armazenamento, e a nova tentativa confirma de novo.
      error.pendingUpload = { ...upload, contentSent: true };
    } else if (error?.code === "FILE_CONTENT_NOT_RECEIVED") {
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
