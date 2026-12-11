import { apiRequest } from "../http/client";
import { ApiRequestError } from "../http/errors";
import {
  isAcceptedImageContentType,
  normalizeImageContentType,
} from "./file-rules";
import { readLocalFile } from "./local-file";
import { readUploadFileSize, uploadBinary } from "./upload-binary";
import { normalizeUploadPolicy } from "./upload-policy";

// Operações públicas do contrato de Arquivos. O contexto (`{ roles, userId }`)
// existe só para o mock: aqui o servidor obtém o usuário do access token.

function toQueryString(params) {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== "")
    .map(
      ([key, value]) =>
        `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`,
    )
    .join("&");

  return query ? `?${query}` : "";
}

// `searchFiles`
export async function searchFiles({
  page,
  pageSize,
  search,
  contentType,
  uploadedById,
  uploadedFrom,
  uploadedTo,
  sortBy,
  sortOrder,
  folderId,
  withoutFolder,
} = {}) {
  return apiRequest(
    `/files${toQueryString({
      page,
      pageSize,
      search: search?.trim(),
      contentType,
      uploadedById,
      uploadedFrom,
      uploadedTo,
      sortBy,
      sortOrder,
      // SPEC-002: uma pasta, ou só os "Arquivos fora de pastas" (`DEC-066` q2).
      folderId,
      withoutFolder: withoutFolder ? "true" : undefined,
    })}`,
    { authenticated: true },
  );
}

// `getFile`
export async function getFile(fileId) {
  return apiRequest(`/files/${encodeURIComponent(fileId)}`, {
    authenticated: true,
  });
}

// `getFilePreviewUrl`
export async function getFilePreviewUrl(fileId) {
  return apiRequest(`/files/${encodeURIComponent(fileId)}/preview-url`, {
    authenticated: true,
  });
}

// `createFile`: primeira etapa do envio em duas etapas (ADR-015).
export async function createFile({ name, contentType, sizeBytes, purpose, folderId }) {
  return apiRequest("/files", {
    method: "POST",
    authenticated: true,
    // `undefined` sai no `JSON.stringify`: campos ausentes não vão no corpo. Sem
    // `folderId`, o arquivo fica em "Arquivos fora de pastas" (SPEC-002, FR-021).
    body: { name, contentType, sizeBytes, purpose, folderId },
  });
}

// `getFileUploadPolicy`: tipos e limites aceitos em cada finalidade (SPEC-001, R4).
export async function getFileUploadPolicy() {
  return normalizeUploadPolicy(await apiRequest("/files/upload-policy", { authenticated: true }));
}

// `completeFileUpload`: confirma que o conteúdo chegou; a verificação começa no
// servidor (SPEC-001, R1). Devolve o arquivo na situação atual.
export async function completeFileUpload(fileId) {
  return apiRequest(`/files/${encodeURIComponent(fileId)}/upload-completion`, {
    method: "POST",
    authenticated: true,
  });
}

// `renewFileUploadUrl`: nova URL de escrita para o mesmo registro (SPEC-001, R2).
export async function renewFileUploadUrl(fileId) {
  return apiRequest(`/files/${encodeURIComponent(fileId)}/upload-url`, {
    method: "POST",
    authenticated: true,
  });
}

// `getFileUploaderOptions` do contrato: quem enviou arquivos da biblioteca, com o
// nome quando o Serviço de Usuários o informa. As opções do filtro "Responsável
// pelo envio" ainda saem de `getFileUploaderOptions`, abaixo, até a História 5.
export async function listFileUploaders({ page, pageSize } = {}) {
  return apiRequest(`/files/uploaders${toQueryString({ page, pageSize })}`, {
    authenticated: true,
  });
}

// `getFileReadUrls`: URLs de leitura em lote, até 100 arquivos (DEC-025 q2).
export async function getFileReadUrls(fileIds) {
  const { items } = await apiRequest("/files/read-urls", {
    method: "POST",
    authenticated: true,
    body: { fileIds },
  });
  return items;
}

/**
 * Tamanho do arquivo escolhido, lido do próprio arquivo, sem carregar o conteúdo
 * na memória (SPEC-001, R13). É o `sizeBytes` do `createFile` nas telas de
 * Arquivos.
 */
export async function readFileSize({ uri }) {
  return readUploadFileSize(uri);
}

/**
 * Envio do binário das telas de Arquivos, com o andamento em bytes (FR-008).
 */
export async function sendFileContent({ uploadUrl, uri, contentType, onProgress, signal }) {
  await uploadBinary({ uploadUrl, uri, contentType, onProgress, signal });
}

/**
 * Envio de uma imagem em três chamadas (ADR-015; SPEC-001, R1):
 *
 * 1. `POST /files` cria o registro e devolve o `fileId` e a URL assinada;
 * 2. o binário vai direto ao armazenamento pela `uploadUrl`, por `PUT`, sem token;
 * 3. `completeFileUpload` confirma o envio, e a verificação começa no servidor;
 * 4. quem chama informa o `fileId` à entidade, como `photoFileId`.
 *
 * `purpose` é a finalidade: `propertyPhoto` na foto da propriedade (D1) e
 * `profilePhoto` na foto de perfil.
 */
export async function uploadImage({ uri, name, contentType, purpose = "general" }) {
  // O tipo pode vir do seletor; o tamanho vem sempre do conteúdo lido, que é o
  // que vai ao armazenamento (TASK-ARQ-007). A leitura que falha recusa com
  // `FILE_READ_FAILED` antes do `POST /files`.
  const content = await readLocalFile(uri);
  const resolvedType = normalizeImageContentType(contentType || content.type);

  // Tipo vazio ou fora de `FileContentType` seria recusado pelo servidor com
  // 400; recusa aqui, com o mesmo erro, sem criar o registro.
  if (!isAcceptedImageContentType(resolvedType)) {
    throw new ApiRequestError("Um ou mais campos são inválidos.", {
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "contentType" },
    });
  }

  const upload = await apiRequest("/files", {
    method: "POST",
    authenticated: true,
    body: {
      ...(name ? { name } : {}),
      contentType: resolvedType,
      sizeBytes: content.size,
      purpose,
    },
  });

  await sendBinary(upload.uploadUrl, { content, contentType: resolvedType });
  await completeFileUpload(upload.fileId);

  return { fileId: upload.fileId };
}

// Limite do envio do binário. Sem ele, um armazenamento que o aparelho não
// alcança (porta bloqueada, endereço da URL assinada errado) deixa a tela em
// "Enviando…" para sempre. Folga para 10 MB (`FILE_MAX_SIZE_BYTES`) em uma
// conexão lenta.
export const UPLOAD_TIMEOUT_MS = 120 * 1000;

async function sendBinary(uploadUrl, { content, contentType }) {
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), UPLOAD_TIMEOUT_MS);

  try {
    const response = await fetch(uploadUrl, {
      method: "PUT",
      headers: { "Content-Type": contentType },
      body: content.body,
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new ApiRequestError("Não foi possível enviar o arquivo.", {
        status: response.status,
        code: "FILE_UPLOAD_FAILED",
      });
    }
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;

    throw new ApiRequestError("Não foi possível enviar o arquivo.", {
      status: 0,
      code: error?.name === "AbortError" ? "REQUEST_TIMEOUT" : "NETWORK_ERROR",
      cause: error,
    });
  } finally {
    clearTimeout(timeoutId);
  }
}

/**
 * Opções do filtro "Responsável pelo envio". O contrato devolve só
 * `uploadedById`, e o nome pertence ao Serviço de Usuários (ADR-001); a forma de
 * obtê-lo ainda não foi definida (pendência da especificação de UX/UI de
 * Arquivos). Até lá, o filtro oferece apenas "Todos os responsáveis".
 */
export async function getFileUploaderOptions() {
  return [];
}
