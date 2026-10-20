import { FILE_READ_ACCESS_MS, FILE_STATUS } from "@/services/files/files-service";

// Estados da pré-visualização (especificação de UX/UI de Arquivos, seção 7).
export const PREVIEW_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  UNSUPPORTED: "unsupported",
  QUARANTINED: "quarantined",
  FORBIDDEN: "forbidden",
  EXPIRED: "expired",
  UNAVAILABLE: "unavailable",
  ERROR: "error",
});

/**
 * Tipos exibidos na área de pré-visualização. Quais tipos têm pré-visualização
 * ainda está pendente na FEAT-ARQ-002; os quatro tipos aceitos são imagens, e
 * o HEIC é servido convertido para JPEG (ADR-015).
 */
export function canPreviewContentType(contentType) {
  return String(contentType ?? "").startsWith("image/");
}

/** Estado da tela para uma recusa de `getFile` ou de `getFilePreviewUrl`. */
export function previewStateForError(error) {
  switch (error?.code) {
    case "FORBIDDEN":
      return PREVIEW_STATE.FORBIDDEN;
    case "FILE_NOT_FOUND":
      return PREVIEW_STATE.UNAVAILABLE;
    case "FILE_IN_QUARANTINE":
      return PREVIEW_STATE.QUARANTINED;
    default:
      return PREVIEW_STATE.ERROR;
  }
}

/** Estado da tela a partir da situação devolvida por `getFile`. */
export function previewStateForFile(file) {
  if (file.status === FILE_STATUS.REMOVED) return PREVIEW_STATE.UNAVAILABLE;
  if (file.status === FILE_STATUS.QUARANTINED) return PREVIEW_STATE.QUARANTINED;
  if (!canPreviewContentType(file.contentType)) return PREVIEW_STATE.UNSUPPORTED;
  return null;
}

/**
 * Quanto falta para o acesso de leitura expirar. Nunca passa dos 15 minutos do
 * ADR-015, mesmo que `expiresAt` venha maior ou o relógio do aparelho difira.
 */
export function msUntilAccessExpires(expiresAt, receivedAt = Date.now()) {
  const remaining = Date.parse(expiresAt) - receivedAt;
  if (Number.isNaN(remaining)) return FILE_READ_ACCESS_MS;
  return Math.max(0, Math.min(remaining, FILE_READ_ACCESS_MS));
}
