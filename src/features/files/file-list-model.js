import { FILE_CONTENT_TYPES } from "@/services/files/files-service";
import { formatFileDate, getContentTypeLabel } from "./file-presentation";

// Filtros da busca de arquivos (FEAT-ARQ-007). As datas ficam como digitadas
// (dd/mm/aaaa) até a aplicação, quando viram instantes do contrato.
export const EMPTY_FILE_FILTERS = Object.freeze({
  contentType: "",
  uploadedById: "",
  uploadedFrom: "",
  uploadedTo: "",
});

export const CONTENT_TYPE_FILTER_OPTIONS = Object.freeze([
  { label: "Todos os tipos", value: "" },
  ...Object.values(FILE_CONTENT_TYPES).map((contentType) => ({
    label: getContentTypeLabel(contentType),
    value: contentType,
  })),
]);

export const DATE_RANGE_ERROR = "A data inicial não pode ser maior que a final.";
// Sem frame na especificação de UX/UI: data incompleta ou inexistente.
export const INVALID_DATE_ERROR = "Informe a data no formato dd/mm/aaaa.";

/** Máscara dd/mm/aaaa aplicada enquanto a data é digitada. */
export function maskDate(text) {
  const digits = String(text ?? "").replace(/\D/g, "").slice(0, 8);

  return [digits.slice(0, 2), digits.slice(2, 4), digits.slice(4, 8)]
    .filter(Boolean)
    .join("/");
}

/** Início do dia local de uma data dd/mm/aaaa, ou `null` se ela não existe. */
export function parseDisplayDate(text) {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(String(text ?? ""));
  if (!match) return null;

  const [, day, month, year] = match.map(Number);
  const date = new Date(year, month - 1, day);
  const exists =
    date.getFullYear() === year &&
    date.getMonth() === month - 1 &&
    date.getDate() === day;

  return exists ? date : null;
}

// Pelo calendário, e não por 24 h fixas: no dia de mudança de horário de verão
// o dia local tem 23 ou 25 horas.
function startOfNextDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1);
}

/**
 * Converte o rascunho do painel nos parâmetros de `searchFiles`.
 *
 * "De" vira o início do dia escolhido. O contrato trata `uploadedTo` como
 * exclusivo; para que "Até" inclua o dia escolhido, como o colaborador espera,
 * o app envia o início do dia seguinte (a inclusão está pendente na
 * especificação de UX/UI de Arquivos).
 *
 * @returns {{ params: object } | { errors: { uploadedFrom?: string, uploadedTo?: string } }}
 */
export function toSearchParams(draft) {
  const errors = {};
  const from = draft.uploadedFrom ? parseDisplayDate(draft.uploadedFrom) : null;
  const to = draft.uploadedTo ? parseDisplayDate(draft.uploadedTo) : null;

  if (draft.uploadedFrom && !from) errors.uploadedFrom = INVALID_DATE_ERROR;
  if (draft.uploadedTo && !to) errors.uploadedTo = INVALID_DATE_ERROR;
  if (from && to && from > to) errors.uploadedFrom = DATE_RANGE_ERROR;

  if (Object.keys(errors).length > 0) return { errors };

  return {
    params: {
      contentType: draft.contentType || undefined,
      uploadedById: draft.uploadedById || undefined,
      uploadedFrom: from ? from.toISOString() : undefined,
      uploadedTo: to ? startOfNextDay(to).toISOString() : undefined,
    },
  };
}

export function hasAppliedFilters(applied) {
  return Object.values(applied).some(Boolean);
}

/** A busca ou algum filtro restringe o resultado. */
export function isListNarrowed(search, applied) {
  return Boolean(search.trim()) || hasAppliedFilters(applied);
}

/**
 * Um chip por filtro aplicado, como no frame ARQ 01.8. As datas formam um
 * único chip, removido de uma vez.
 */
export function describeAppliedFilters(applied, uploaderOptions = []) {
  const chips = [];

  if (applied.uploadedFrom || applied.uploadedTo) {
    const range =
      applied.uploadedFrom && applied.uploadedTo
        ? `${applied.uploadedFrom} – ${applied.uploadedTo}`
        : applied.uploadedFrom
          ? `a partir de ${applied.uploadedFrom}`
          : `até ${applied.uploadedTo}`;
    chips.push({ key: "date", label: `Data de envio: ${range}` });
  }

  if (applied.uploadedById) {
    const uploader = uploaderOptions.find(
      (option) => option.value === applied.uploadedById,
    );
    chips.push({
      key: "uploadedById",
      label: uploader ? `Enviado por ${uploader.label}` : "Enviado por responsável escolhido",
    });
  }

  if (applied.contentType) {
    chips.push({
      key: "contentType",
      label: `Tipo: ${getContentTypeLabel(applied.contentType)}`,
    });
  }

  return chips;
}

/** Filtros aplicados sem o do chip removido. */
export function removeAppliedFilter(applied, chipKey) {
  if (chipKey === "date") {
    return { ...applied, uploadedFrom: "", uploadedTo: "" };
  }

  return { ...applied, [chipKey]: "" };
}

/** "Enviado em dd/mm/aaaa". */
export function describeUploadDate(file) {
  return `Enviado em ${formatFileDate(file.uploadedAt)}`;
}
