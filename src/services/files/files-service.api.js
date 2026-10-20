import { apiRequest } from "../http/client";
import { ApiRequestError } from "../http/errors";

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
 * Segunda etapa: o binário vai direto ao armazenamento pela URL assinada, sem
 * passar pelos serviços (ADR-015). Por isso não usa `apiRequest`: a URL é
 * absoluta e não leva o access token.
 *
 * O contrato ainda não define o método nem os cabeçalhos exigidos (pendência
 * do contrato de Arquivos); o app envia `PUT` com o `Content-Type` declarado,
 * que é o padrão das URLs assinadas de escrita do S3 (ADR-003).
 */
export async function uploadFileContent({ uploadUrl, uri, contentType }) {
  try {
    const content = await (await fetch(uri)).blob();
    const response = await fetch(uploadUrl, {
      method: "PUT",
      headers: { "Content-Type": contentType },
      body: content,
    });

    if (!response.ok) {
      throw new ApiRequestError("O armazenamento recusou o conteúdo.", {
        status: response.status,
        code: "UPLOAD_FAILED",
      });
    }
  } catch (error) {
    if (error instanceof ApiRequestError) throw error;

    throw new ApiRequestError("Não foi possível enviar o conteúdo.", {
      status: 0,
      code: "NETWORK_ERROR",
      cause: error,
    });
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
