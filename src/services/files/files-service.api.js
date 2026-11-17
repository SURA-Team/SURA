import { apiRequest } from "../http/client";
import { ApiRequestError } from "../http/errors";
import {
  isAcceptedImageContentType,
  normalizeImageContentType,
} from "./file-rules";
import { readLocalFile } from "./local-file";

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
export async function createFile({ name, contentType, sizeBytes, purpose }) {
  return apiRequest("/files", {
    method: "POST",
    authenticated: true,
    // `undefined` sai no `JSON.stringify`: campos ausentes não vão no corpo.
    body: { name, contentType, sizeBytes, purpose },
  });
}

/**
 * Lê o arquivo antes do `createFile`, para que `sizeBytes` seja o tamanho do
 * conteúdo realmente lido, e não o informado pelo seletor (TASK-ARQ-007). A
 * leitura que falha recusa com `FILE_READ_FAILED` sem criar o registro.
 */
export async function readFileContent({ uri }) {
  const content = await readLocalFile(uri);
  return { content, sizeBytes: content.size };
}

/**
 * Segunda etapa: o binário vai direto ao armazenamento pela URL assinada, sem
 * passar pelos serviços (ADR-015). Por isso não usa `apiRequest`: a URL é
 * absoluta e não leva o access token.
 *
 * `content` é o lido por `readFileContent`: os mesmos bytes cujo tamanho foi
 * declarado no `createFile`. O contrato ainda não define o método nem os
 * cabeçalhos exigidos (pendência do contrato de Arquivos); o app envia `PUT`
 * com o mesmo `Content-Type` declarado no `createFile`, que a assinatura das
 * URLs de escrita do S3 exige (ADR-003).
 */
export async function uploadFileContent({ uploadUrl, uri, content, contentType }) {
  const body = content ?? (await readLocalFile(uri));
  await sendBinary(uploadUrl, { content: body, contentType });
}

/**
 * Envio em duas etapas do ADR-015 (`createFile` do contrato de Arquivos):
 *
 * 1. `POST /files` cria o registro e devolve o `fileId` e a URL assinada;
 * 2. o binário vai direto ao armazenamento pela `uploadUrl`, sem token;
 * 3. quem chama informa o `fileId` à entidade, como `photoFileId`.
 *
 * O contrato não fixa o método da URL assinada; usamos `PUT`, o padrão das URLs
 * de escrita assinadas. PENDENTE no contrato de Arquivos.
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
