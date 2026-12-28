// Busca, filtros e ordem da lista de usuários (SPEC-015, história 1; USR 15.01
// a 15.09).

import { parseDisplayDate } from "@/features/users/invitation-form-model";
import { STATUS_FILTER_OPTIONS } from "@/features/users/user-presentation";

export const EMPTY_USER_FILTERS = Object.freeze({
  statusKey: "all",
  sectorId: "",
  jobTitleId: "",
  propertyId: "",
  // Como digitadas, `dd/mm/aaaa`.
  createdFrom: "",
  createdTo: "",
});

/**
 * Filtros com que a lista abre, a partir dos parâmetros da rota. Com
 * `propertyId`, `sectorId` ou `jobTitleId`, como em "Ver colaboradores" do
 * bloqueio da inativação da propriedade, do setor ou do cargo, a lista abre já
 * filtrada (SPEC-005, D9; SPEC-006, D15; SPEC-007, D12; DOC-066, a13). Uma só função para as três
 * chaves (SPEC-007, plano, conflito 7).
 */
export function initialUserFilters(params = {}) {
  const fromRoute = {};
  for (const key of ["propertyId", "sectorId", "jobTitleId"]) {
    const value = [].concat(params[key] ?? [])[0];
    if (value) fromRoute[key] = value;
  }

  return Object.keys(fromRoute).length > 0
    ? { ...EMPTY_USER_FILTERS, ...fromRoute }
    : EMPTY_USER_FILTERS;
}

// Sem frame: a data incompleta ou que não existe.
export const INVALID_DATE_MESSAGE = "Informe as datas no formato dd/mm/aaaa.";
export const INVALID_PERIOD_MESSAGE = "A data inicial não pode ser depois da final";

const PERIOD_FIELDS = Object.freeze(["createdFrom", "createdTo"]);

/**
 * Rascunho do painel → filtros do `listUsers`. O período é inclusivo: "De" e
 * "Até" vão como escolhidos.
 *
 * Devolve `{ error, fields }` quando o período não pode ser aplicado: data
 * incompleta ou inicial depois da final. `fields` são as datas a corrigir.
 */
export function toServiceFilters(draft) {
  const filters = {};
  const status = STATUS_FILTER_OPTIONS.find((option) => option.key === draft.statusKey)?.status;
  if (status) filters.status = status;

  for (const key of ["propertyId", "sectorId", "jobTitleId"]) {
    if (draft[key]) filters[key] = draft[key];
  }

  const invalidDates = PERIOD_FIELDS.filter((key) => draft[key] && !parseDisplayDate(draft[key]));
  if (invalidDates.length > 0) return { error: INVALID_DATE_MESSAGE, fields: invalidDates };

  for (const key of PERIOD_FIELDS) {
    if (draft[key]) filters[key] = parseDisplayDate(draft[key]);
  }

  if (filters.createdFrom && filters.createdTo && filters.createdFrom > filters.createdTo) {
    return { error: INVALID_PERIOD_MESSAGE, fields: [...PERIOD_FIELDS] };
  }

  return { filters };
}

// Na ordem dos campos do painel (USR 15.06).
const OPTION_CHIPS = [
  ["propertyId", "Propriedade", "properties"],
  ["sectorId", "Setor", "sectors"],
  ["jobTitleId", "Cargo", "jobTitles"],
];

/** Chave do chip e do filtro que reúne "De" e "Até". */
export const PERIOD_FILTER_KEY = "period";

/** "01/11 a 30/11" (USR 15.09) no ano atual; fora dele, as datas completas. */
function formatPeriod({ createdFrom, createdTo }) {
  if (!createdTo) return `Cadastro de: ${createdFrom}`;
  if (!createdFrom) return `Cadastro até: ${createdTo}`;

  const currentYear = String(new Date().getFullYear());
  return [createdFrom, createdTo].every((date) => date.slice(6) === currentYear)
    ? `${createdFrom.slice(0, 5)} a ${createdTo.slice(0, 5)}`
    : `${createdFrom} a ${createdTo}`;
}

/**
 * Chips dos filtros aplicados, só com o valor: "Convite pendente", "Hotel
 * Batel", "01/11 a 30/11" (USR 15.03 e 15.09). Recebe o rascunho que foi
 * aplicado. Enquanto o nome da opção não chega, o chip mostra o nome do filtro.
 */
export function buildUserFilterChips(applied, options) {
  const chips = [];
  const status = STATUS_FILTER_OPTIONS.find((option) => option.key === applied.statusKey);

  if (status?.status) chips.push({ key: "statusKey", label: status.label });

  for (const [key, label, optionsKey] of OPTION_CHIPS) {
    if (!applied[key]) continue;

    const name = options?.[optionsKey]?.find((item) => item.id === applied[key])?.name;
    chips.push({ key, label: name ?? label });
  }

  if (applied.createdFrom || applied.createdTo) {
    chips.push({ key: PERIOD_FILTER_KEY, label: formatPeriod(applied) });
  }

  return chips;
}

/** Quantos filtros o rascunho tem. "De" e "Até" contam como um. */
export function countUserFilters(draft) {
  return buildUserFilterChips(draft).length;
}

/** O rascunho aplicado sem o filtro do chip retirado. */
export function removeUserFilter(applied, key) {
  if (key === PERIOD_FILTER_KEY) return { ...applied, createdFrom: "", createdTo: "" };

  return { ...applied, [key]: EMPTY_USER_FILTERS[key] };
}

/** "Filtros", ou "Filtros (2)" com filtros aplicados (USR 15.03). */
export function formatFiltersButtonLabel(applied) {
  const count = countUserFilters(applied);
  return count > 0 ? `Filtros (${count})` : "Filtros";
}

/** "Limpar", ou "Limpar (4)" com o rascunho preenchido (USR 15.07). */
export function formatClearFiltersLabel(draft) {
  const count = countUserFilters(draft);
  return count > 0 ? `Limpar (${count})` : "Limpar";
}

/**
 * "Ver N usuários" do painel: o total que a lista terá com os filtros
 * escolhidos. Sem o total, por enquanto ou por falha, "Ver usuários".
 */
export function formatPreviewLabel(totalItems) {
  if (typeof totalItems !== "number") return "Ver usuários";
  return `Ver ${totalItems} ${totalItems === 1 ? "usuário" : "usuários"}`;
}

/** Se a lista está restrita por busca ou por algum filtro aplicado. */
export function isListNarrowed(search, appliedFilters) {
  return Boolean(String(search ?? "").trim()) || Object.keys(appliedFilters ?? {}).length > 0;
}

// "Ordenar" (DOC-056; research D8): o critério, "Nome" ou "Data", e a seta da
// direção, como na lista de arquivos. A lista abre de A a Z.
export const USER_SORT_FIELDS = Object.freeze({ NAME: "name", DATE: "createdAt" });
export const USER_SORT_ORDERS = Object.freeze({ ASC: "asc", DESC: "desc" });

export const DEFAULT_USER_SORT = Object.freeze({
  sortBy: USER_SORT_FIELDS.NAME,
  sortOrder: USER_SORT_ORDERS.ASC,
});

const SORT_FIELD_LABELS = Object.freeze({
  [USER_SORT_FIELDS.NAME]: "Nome",
  [USER_SORT_FIELDS.DATE]: "Data",
});

const SORT_DESCRIPTIONS = Object.freeze({
  [`${USER_SORT_FIELDS.NAME}:${USER_SORT_ORDERS.ASC}`]: "de A a Z",
  [`${USER_SORT_FIELDS.NAME}:${USER_SORT_ORDERS.DESC}`]: "de Z a A",
  [`${USER_SORT_FIELDS.DATE}:${USER_SORT_ORDERS.DESC}`]: "mais recentes primeiro",
  [`${USER_SORT_FIELDS.DATE}:${USER_SORT_ORDERS.ASC}`]: "mais antigos primeiro",
});

/** Rótulo do critério, "Nome" ou "Data". */
export function formatSortFieldLabel(sort) {
  return SORT_FIELD_LABELS[sort.sortBy];
}

/** Ordem por extenso para leitores de tela, como "Nome, de A a Z". */
export function describeSort(sort) {
  return `${formatSortFieldLabel(sort)}, ${SORT_DESCRIPTIONS[`${sort.sortBy}:${sort.sortOrder}`]}`;
}

/**
 * Se a lista está na ordem inversa da inicial do critério, que é de A a Z em
 * "Nome" e a dos mais recentes em "Data". Decide a ponta da seta (AJUSTE-016).
 */
export function isSortReversed(sort) {
  return (
    sort.sortOrder !==
    (sort.sortBy === USER_SORT_FIELDS.NAME ? USER_SORT_ORDERS.ASC : USER_SORT_ORDERS.DESC)
  );
}

/** Troca o critério: "Nome" começa de A a Z e "Data", dos mais recentes. */
export function toggleSortField(sort) {
  return sort.sortBy === USER_SORT_FIELDS.NAME
    ? { sortBy: USER_SORT_FIELDS.DATE, sortOrder: USER_SORT_ORDERS.DESC }
    : DEFAULT_USER_SORT;
}

/** Inverte a seta, mantendo o critério. */
export function toggleSortOrder(sort) {
  return {
    ...sort,
    sortOrder:
      sort.sortOrder === USER_SORT_ORDERS.DESC ? USER_SORT_ORDERS.ASC : USER_SORT_ORDERS.DESC,
  };
}
