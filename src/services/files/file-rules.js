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

export function isAcceptedImageContentType(contentType) {
  return ACCEPTED_IMAGE_CONTENT_TYPES.includes(
    String(contentType ?? "").toLowerCase(),
  );
}
