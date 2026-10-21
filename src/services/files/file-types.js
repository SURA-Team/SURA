import { FILE_MAX_SIZE_BYTES, normalizeImageContentType } from "./file-rules";

// Vocabulário do Serviço de Arquivos, conforme o contrato
// `docs/04-contratos/openapi/arquivos.openapi.yaml` do docs-sura. O limite e a
// grafia dos tipos vêm de `file-rules.js`, os mesmos da foto da propriedade.

// Situação do arquivo (ADR-023). `removed` é definitiva.
export const FILE_STATUS = Object.freeze({
  QUARANTINED: "quarantined",
  RELEASED: "released",
  REMOVED: "removed",
});

// Tipos aceitos no envio (ADR-015). O contrato ainda aceita só imagens: os
// tipos de documentos dependem do item `INV-001` (pendência da FEAT-ARQ-001).
export const FILE_CONTENT_TYPES = Object.freeze({
  JPEG: "image/jpeg",
  PNG: "image/png",
  WEBP: "image/webp",
  HEIC: "image/heic",
});

export const ACCEPTED_CONTENT_TYPES = Object.freeze(
  Object.values(FILE_CONTENT_TYPES),
);

export const FILE_CONTENT_TYPE_LABELS = Object.freeze({
  [FILE_CONTENT_TYPES.JPEG]: "JPEG",
  [FILE_CONTENT_TYPES.PNG]: "PNG",
  [FILE_CONTENT_TYPES.WEBP]: "WebP",
  [FILE_CONTENT_TYPES.HEIC]: "HEIC",
});

// 10 MB, equivalentes a 10.485.760 bytes no contrato (`sizeBytes`).
export const FILE_MAX_BYTES = FILE_MAX_SIZE_BYTES;

// Validade do acesso de leitura (ADR-015). O app não guarda a URL além disso.
export const FILE_READ_ACCESS_MS = 15 * 60 * 1000;

// Prazo da verificação (ADR-023): passado ele, o arquivo é removido.
export const FILE_VERIFICATION_DEADLINE_MS = 15 * 60 * 1000;

const CONTENT_TYPE_BY_EXTENSION = Object.freeze({
  jpg: FILE_CONTENT_TYPES.JPEG,
  jpeg: FILE_CONTENT_TYPES.JPEG,
  png: FILE_CONTENT_TYPES.PNG,
  webp: FILE_CONTENT_TYPES.WEBP,
  heic: FILE_CONTENT_TYPES.HEIC,
  heif: FILE_CONTENT_TYPES.HEIC,
});

// Tipos genéricos que alguns seletores informam sem conhecer o arquivo.
const GENERIC_MIME_TYPES = Object.freeze(["", "application/octet-stream"]);

/**
 * Tipo declarado do arquivo escolhido: o informado pelo seletor ou, sem ele ou
 * com um tipo genérico, o deduzido da extensão. O servidor confere o conteúdo
 * real na verificação.
 */
export function resolveContentType({ mimeType, fileName } = {}) {
  const normalizedMimeType = normalizeImageContentType(mimeType);
  if (normalizedMimeType === "image/heif") return FILE_CONTENT_TYPES.HEIC;
  if (!GENERIC_MIME_TYPES.includes(normalizedMimeType)) return normalizedMimeType;

  const extension = String(fileName ?? "").split(".").pop()?.toLowerCase();
  return CONTENT_TYPE_BY_EXTENSION[extension] ?? normalizedMimeType;
}

export function isAcceptedContentType(contentType) {
  return ACCEPTED_CONTENT_TYPES.includes(contentType);
}
