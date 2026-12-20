import {
  ACCEPTED_IMAGE_CONTENT_TYPES,
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
  normalizeImageContentType,
} from "./file-rules";

// Vocabulário do Serviço de Arquivos, conforme o contrato
// `docs/04-contratos/openapi/arquivos.openapi.yaml`. A grafia dos tipos de imagem
// vem de `file-rules.js`, a mesma da foto da propriedade. Os tipos e os limites
// aceitos em cada ambiente vêm da política de envio (`upload-policy.js`).

// Situação do arquivo (ADR-023). `removed` é definitiva.
export const FILE_STATUS = Object.freeze({
  QUARANTINED: "quarantined",
  RELEASED: "released",
  REMOVED: "removed",
});

// Tipos de `FileContentType` (ADR-015 e ADR-053; SPEC-001). Quais deles cada
// finalidade aceita, e com que tamanho, vem de `getFileUploadPolicy`.
export const FILE_CONTENT_TYPES = Object.freeze({
  JPEG: "image/jpeg",
  PNG: "image/png",
  WEBP: "image/webp",
  HEIC: "image/heic",
  PDF: "application/pdf",
  DOCX: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  XLSX: "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  PPTX: "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  TXT: "text/plain",
  CSV: "text/csv",
  AUDIO_MP4: "audio/mp4",
});

// Imagens: aceitas em toda finalidade e em todo ambiente (reserva da política).
export const ACCEPTED_CONTENT_TYPES = ACCEPTED_IMAGE_CONTENT_TYPES;

export const FILE_CONTENT_TYPE_LABELS = Object.freeze({
  [FILE_CONTENT_TYPES.JPEG]: "JPEG",
  [FILE_CONTENT_TYPES.PNG]: "PNG",
  [FILE_CONTENT_TYPES.WEBP]: "WebP",
  [FILE_CONTENT_TYPES.HEIC]: "HEIC",
  [FILE_CONTENT_TYPES.PDF]: "PDF",
  [FILE_CONTENT_TYPES.DOCX]: "DOCX",
  [FILE_CONTENT_TYPES.XLSX]: "XLSX",
  [FILE_CONTENT_TYPES.PPTX]: "PPTX",
  [FILE_CONTENT_TYPES.TXT]: "TXT",
  [FILE_CONTENT_TYPES.CSV]: "CSV",
  [FILE_CONTENT_TYPES.AUDIO_MP4]: "M4A",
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
  pdf: FILE_CONTENT_TYPES.PDF,
  docx: FILE_CONTENT_TYPES.DOCX,
  xlsx: FILE_CONTENT_TYPES.XLSX,
  pptx: FILE_CONTENT_TYPES.PPTX,
  txt: FILE_CONTENT_TYPES.TXT,
  csv: FILE_CONTENT_TYPES.CSV,
  m4a: FILE_CONTENT_TYPES.AUDIO_MP4,
});

// Grafias que alguns seletores informam para tipos de `FileContentType`.
const CONTENT_TYPE_ALIASES = Object.freeze({
  "application/csv": FILE_CONTENT_TYPES.CSV,
  "text/comma-separated-values": FILE_CONTENT_TYPES.CSV,
  "audio/x-m4a": FILE_CONTENT_TYPES.AUDIO_MP4,
  "audio/m4a": FILE_CONTENT_TYPES.AUDIO_MP4,
});

// Tipos genéricos que alguns seletores informam sem conhecer o arquivo.
const GENERIC_MIME_TYPES = Object.freeze(["", "application/octet-stream"]);

/**
 * Tipo declarado do arquivo escolhido: o informado pelo seletor ou, sem ele ou
 * com um tipo genérico, o deduzido da extensão. O servidor confere o conteúdo
 * real na verificação.
 */
export function resolveContentType({ mimeType, fileName } = {}) {
  // Parâmetros como `; charset=utf-8` não fazem parte do tipo.
  const bareMimeType = String(mimeType ?? "").split(";")[0];
  const normalizedMimeType = normalizeImageContentType(bareMimeType);
  if (normalizedMimeType === "image/heif") return FILE_CONTENT_TYPES.HEIC;
  if (CONTENT_TYPE_ALIASES[normalizedMimeType]) return CONTENT_TYPE_ALIASES[normalizedMimeType];
  if (!GENERIC_MIME_TYPES.includes(normalizedMimeType)) return normalizedMimeType;

  const extension = String(fileName ?? "").split(".").pop()?.toLowerCase();
  return CONTENT_TYPE_BY_EXTENSION[extension] ?? normalizedMimeType;
}

export const isAcceptedContentType = isAcceptedImageContentType;
