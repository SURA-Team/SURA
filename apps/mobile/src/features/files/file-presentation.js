import { colors } from "@/theme";
import {
  FILE_CONTENT_TYPE_LABELS,
  FILE_STATUS,
} from "@/services/files/files-service";

// Rótulos da situação no resultado do envio (especificação de UX/UI de
// Arquivos, seção 4.1). Na lista e na pré-visualização, o arquivo liberado não
// tem selo de situação.
export const FILE_STATUS_LABELS = Object.freeze({
  [FILE_STATUS.QUARANTINED]: "Em verificação",
  [FILE_STATUS.RELEASED]: "Liberado",
  [FILE_STATUS.REMOVED]: "Recusado",
  // Arquivo que deixou de existir durante o acompanhamento (ARQ 01.30, "Arquivo
  // indisponível").
  unavailable: "Indisponível",
});

// Selo "Em verificação" do cartão e da pré-visualização: o texto acompanha a
// cor, para a situação não depender só dela.
export const QUARANTINED_BADGE = Object.freeze({
  label: FILE_STATUS_LABELS[FILE_STATUS.QUARANTINED],
  background: colors.status.warningBackground,
  color: colors.status.warningText,
});

export const CONTENT_TYPE_BADGE = Object.freeze({
  background: colors.surface.tint,
  color: colors.brand.primary,
});

function pad(value) {
  return String(value).padStart(2, "0");
}

/** Data de envio no fuso do aparelho, em dd/mm/aaaa. */
export function formatFileDate(isoDate) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  return `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`;
}

/** Tamanho com uma casa decimal e vírgula, como "2,4 MB". */
export function formatFileSize(bytes) {
  if (!Number.isFinite(bytes) || bytes < 0) return "";

  const units = ["bytes", "KB", "MB"];
  let value = bytes;
  let unit = 0;
  // Compara já arredondado: 1.048.575 bytes é "1 MB", e não "1024 KB".
  while (Math.round(value * 10) / 10 >= 1024 && unit < units.length - 1) {
    value /= 1024;
    unit += 1;
  }

  const rounded = unit === 0 ? String(value) : value.toFixed(1).replace(".", ",");
  return `${rounded.replace(/,0$/, "")} ${units[unit]}`;
}

/** Rótulo curto do tipo, como "JPEG". Tipo desconhecido mostra o subtipo. */
export function getContentTypeLabel(contentType) {
  return (
    FILE_CONTENT_TYPE_LABELS[contentType] ??
    String(contentType ?? "").split("/").pop().toUpperCase()
  );
}

/**
 * Nome do responsável pelo envio. O contrato devolve só `uploadedById`; o nome
 * vem das opções do filtro "Responsável pelo envio", e fica `null` quando elas
 * não o trazem (a origem do nome é pendência da especificação de UX/UI).
 */
export function findUploaderName(file, uploaderOptions = []) {
  return (
    uploaderOptions.find((option) => option.value === file?.uploadedById)?.label ??
    null
  );
}

/** Nome exibido. O contrato permite registro sem nome. */
export function getFileDisplayName(file) {
  return file?.name?.trim() || "Arquivo sem nome";
}
