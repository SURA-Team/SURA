import { apiRequest } from "../http/client";
import { ApiRequestError } from "../http/errors";
import {
  isAcceptedImageContentType,
  normalizeImageContentType,
} from "./file-rules";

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
export async function uploadImage({ uri, name, contentType, sizeBytes }) {
  // O seletor nem sempre informa tipo e tamanho; o próprio arquivo informa.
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
      sizeBytes: sizeBytes ?? content.size,
      purpose: "general",
    },
  });

  await sendBinary(upload.uploadUrl, { content, contentType: resolvedType });

  return { fileId: upload.fileId };
}

async function readLocalFile(uri) {
  try {
    return await (await fetch(uri)).blob();
  } catch (error) {
    throw new ApiRequestError("Não foi possível ler o arquivo.", {
      status: 0,
      code: "FILE_READ_FAILED",
      cause: error,
    });
  }
}

async function sendBinary(uploadUrl, { content, contentType }) {
  try {
    const response = await fetch(uploadUrl, {
      method: "PUT",
      headers: { "Content-Type": contentType },
      body: content,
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
      code: "NETWORK_ERROR",
      cause: error,
    });
  }
}
