import { ACCEPTED_CONTENT_TYPES } from "@/services/files/files-service";
import { formatFileDate, getContentTypeLabel } from "./file-presentation";

// Filtros da busca de arquivos (FEAT-ARQ-007). As datas ficam como digitadas
// (dd/mm/aaaa) até a aplicação, quando viram instantes do contrato.
export const EMPTY_FILE_FILTERS = Object.freeze({
  contentType: "",
  uploadedById: "",
  uploadedFrom: "",
  uploadedTo: "",
});

// Chips de "Tipo de arquivo" no painel (ARQ 01.7). "Todos" é o padrão e
// equivale a não filtrar: `contentType` vazio. Os chips continuam só com as
// imagens: os de documento dependem do frame do painel de filtros, que não é
// desta spec (SPEC-001).
const ALL_CONTENT_TYPES_KEY = "all";

export const CONTENT_TYPE_CHIP_OPTIONS = Object.freeze([
  { key: ALL_CONTENT_TYPES_KEY, label: "Todos" },
  ...ACCEPTED_CONTENT_TYPES.map((contentType) => ({
    key: contentType,
    label: getContentTypeLabel(contentType),
  })),
]);

export function contentTypeChipKey(contentType) {
  return contentType || ALL_CONTENT_TYPES_KEY;
}

export function contentTypeFromChipKey(key) {
  return key === ALL_CONTENT_TYPES_KEY ? "" : key;
}

export const DATE_RANGE_ERROR = "A data inicial não pode ser maior que a final.";
// Sem frame na especificação de UX/UI: data incompleta ou inexistente.
export const INVALID_DATE_ERROR = "Informe a data no formato dd/mm/aaaa.";

// Carga de 10 arquivos por vez, com "Mostrar mais" no lugar da paginação
// numerada (especificação de UX/UI de Arquivos, seção 4.4; TASK-DOC-056).
export const FILE_LIST_PAGE_SIZE = 10;

// "Ordenar" (seção 4.4): critério "Data" (`uploadedAt`) ou "Nome" (`name`) e a
// seta da direção. A lista abre em "Data" com a seta para baixo, dos mais
// recentes para os mais antigos, como o ARQ 01 e o padrão do contrato.
export const FILE_SORT_FIELDS = Object.freeze({ DATE: "uploadedAt", NAME: "name" });
export const FILE_SORT_ORDERS = Object.freeze({ ASC: "asc", DESC: "desc" });

export const DEFAULT_FILE_SORT = Object.freeze({
  sortBy: FILE_SORT_FIELDS.DATE,
  sortOrder: FILE_SORT_ORDERS.DESC,
});

const SORT_FIELD_LABELS = Object.freeze({
  [FILE_SORT_FIELDS.DATE]: "Data",
  [FILE_SORT_FIELDS.NAME]: "Nome",
});

// Direção com que cada critério começa ao ser escolhido: "Data" dos mais
// recentes para os mais antigos e "Nome" de A a Z. A direção ao trocar de
// critério está pendente de UX na seção 4.4 da especificação de Estrutura
// Organizacional; esta é a proposta registrada no pull request da TASK-ARQ-008.
const SORT_FIELD_DEFAULT_ORDER = Object.freeze({
  [FILE_SORT_FIELDS.DATE]: FILE_SORT_ORDERS.DESC,
  [FILE_SORT_FIELDS.NAME]: FILE_SORT_ORDERS.ASC,
});

const SORT_DESCRIPTIONS = Object.freeze({
  [`${FILE_SORT_FIELDS.DATE}:${FILE_SORT_ORDERS.DESC}`]: "mais recentes primeiro",
  [`${FILE_SORT_FIELDS.DATE}:${FILE_SORT_ORDERS.ASC}`]: "mais antigos primeiro",
  [`${FILE_SORT_FIELDS.NAME}:${FILE_SORT_ORDERS.ASC}`]: "de A a Z",
  [`${FILE_SORT_FIELDS.NAME}:${FILE_SORT_ORDERS.DESC}`]: "de Z a A",
});

/** Rótulo do critério, "Data" ou "Nome". */
export function formatSortFieldLabel(sort) {
  return SORT_FIELD_LABELS[sort.sortBy];
}

/** Ordem por extenso para leitores de tela, como "Data, mais recentes primeiro". */
export function describeSort(sort) {
  return `${formatSortFieldLabel(sort)}, ${SORT_DESCRIPTIONS[`${sort.sortBy}:${sort.sortOrder}`]}`;
}

/** Troca o critério entre "Data" e "Nome", com a direção inicial dele. */
export function toggleSortField(sort) {
  const sortBy =
    sort.sortBy === FILE_SORT_FIELDS.DATE ? FILE_SORT_FIELDS.NAME : FILE_SORT_FIELDS.DATE;
  return { sortBy, sortOrder: SORT_FIELD_DEFAULT_ORDER[sortBy] };
}

/** Inverte a seta, mantendo o critério. */
export function toggleSortOrder(sort) {
  return {
    ...sort,
    sortOrder:
      sort.sortOrder === FILE_SORT_ORDERS.DESC ? FILE_SORT_ORDERS.ASC : FILE_SORT_ORDERS.DESC,
  };
}

function pluralizeFiles(count) {
  return count === 1 ? "arquivo" : "arquivos";
}

/** Total acima da lista, como "48 arquivos" (ARQ 01) e "3 arquivos" (ARQ 01.8). */
export function formatFileListTotal(totalItems) {
  return `${totalItems} ${pluralizeFiles(totalItems)}`;
}

/** Contagem acumulada, como "Mostrando 10 de 48 arquivos". */
export function formatLoadedSummary(loadedCount, totalItems) {
  return `Mostrando ${loadedCount} de ${totalItems} ${pluralizeFiles(totalItems)}`;
}

/**
 * "Mostrar mais N": os que a próxima página traz, até 10. Conta pelas páginas,
 * e não pelos itens na tela, que podem ter perdido repetidos.
 */
export function formatLoadMoreLabel(loadedPages, totalItems) {
  const remaining = totalItems - loadedPages * FILE_LIST_PAGE_SIZE;
  return `Mostrar mais ${Math.min(FILE_LIST_PAGE_SIZE, Math.max(1, remaining))}`;
}

/** Há página seguinte enquanto a última carregada não é a última do contrato. */
export function hasMoreFiles(loadedPages, totalPages) {
  return loadedPages < totalPages;
}

/**
 * Junta a página carregada às anteriores, sem repetir arquivos: um envio entre
 * duas cargas desloca a ordem e pode trazer de volta um arquivo já na tela.
 */
export function mergeFilePages(currentItems, nextItems) {
  const loadedIds = new Set(currentItems.map((item) => item.id));
  return [...currentItems, ...nextItems.filter((item) => !loadedIds.has(item.id))];
}

/**
 * "Ver N arquivos" do painel (seção 4.4): o total que a lista terá com os
 * filtros escolhidos. Sem o total, por enquanto ou por falha, "Ver arquivos".
 */
export function formatPreviewLabel(totalItems) {
  if (typeof totalItems !== "number") return "Ver arquivos";
  return `Ver ${totalItems} ${pluralizeFiles(totalItems)}`;
}

/**
 * "Limpar (n)": quantos filtros o rascunho tem. As datas contam como um só
 * filtro, como no ARQ 01.9.
 */
export function formatClearFiltersLabel(draft) {
  const count = [
    draft.contentType,
    draft.uploadedById,
    draft.uploadedFrom || draft.uploadedTo,
  ].filter(Boolean).length;
  return count > 0 ? `Limpar (${count})` : "Limpar";
}

/**
 * Erro do período mostrado enquanto o colaborador escolhe as datas (ARQ 01.9):
 * só quando as duas datas existem e a inicial é maior. A data incompleta só é
 * recusada ao aplicar, para o erro não aparecer a cada dígito.
 */
export function findDateRangeErrors(draft) {
  const from = parseDisplayDate(draft.uploadedFrom);
  const to = parseDisplayDate(draft.uploadedTo);
  return from && to && from > to ? { uploadedFrom: DATE_RANGE_ERROR } : {};
}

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
