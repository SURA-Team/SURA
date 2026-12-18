// Partes comuns da imagem da prévia de link (SPEC-032), usadas por
// `link-preview-image.js` (Android e iOS) e `link-preview-image.web.js`.

/** Caminho da rota `getLinkPreviewImage`, sem o prefixo `/api/v1`. */
export function linkPreviewImagePath(linkPreviewId) {
  return `/chat/link-previews/${encodeURIComponent(linkPreviewId)}/image`;
}

/** `cachePolicy` do `expo-image`: a imagem fica só na memória (DEC-017 q4; N9). */
export const LINK_PREVIEW_IMAGE_CACHE_POLICY = "memory";
