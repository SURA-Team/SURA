// Regras de envio de imagem do contrato de Arquivos (`createFile`, ADR-015).
//
// Módulo folha: a fachada, o mock e a interface leem daqui o mesmo limite, para
// que a tela recuse antes de enviar exatamente o que o servidor recusaria.

/** 10 MB, equivalentes a 10.485.760 bytes (`CreateFileInput.sizeBytes`). */
export const FILE_MAX_SIZE_BYTES = 10485760;

/** Tipos aceitos em `FileContentType` (JPEG, PNG, WebP e HEIC). */
export const ACCEPTED_IMAGE_CONTENT_TYPES = Object.freeze([
  "image/jpeg",
  "image/png",
  "image/webp",
  "image/heic",
]);

// Grafias que alguns seletores e navegadores informam para o JPEG.
const CONTENT_TYPE_ALIASES = Object.freeze({
  "image/jpg": "image/jpeg",
  "image/pjpeg": "image/jpeg",
});

/** O tipo na grafia de `FileContentType`: minúsculas e sem os apelidos do JPEG. */
export function normalizeImageContentType(contentType) {
  const normalized = String(contentType ?? "").trim().toLowerCase();
  return CONTENT_TYPE_ALIASES[normalized] ?? normalized;
}

export function isAcceptedImageContentType(contentType) {
  return ACCEPTED_IMAGE_CONTENT_TYPES.includes(
    normalizeImageContentType(contentType),
  );
}
