// Busca e filtros da lista de usuários (seção 9 da Especificação de UX/UI —
// Usuários).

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

export const INVALID_DATE_MESSAGE = "Informe as datas no formato dd/mm/aaaa.";
export const INVALID_PERIOD_MESSAGE = "A data inicial deve ser anterior à data final.";

/**
 * Rascunho do painel → filtros do `listUsers`.
 *
 * Devolve `{ error }` quando o período não pode ser aplicado: data incompleta
 * ou inicial depois da final.
 */
export function toServiceFilters(draft) {
  const filters = {};
  const statuses =
    STATUS_FILTER_OPTIONS.find((option) => option.key === draft.statusKey)?.statuses ?? [];

  if (statuses.length === 1) filters.status = statuses[0];
  else if (statuses.length > 1) filters.status = [...statuses];

  for (const key of ["propertyId", "sectorId", "jobTitleId"]) {
    if (draft[key]) filters[key] = draft[key];
  }

  for (const key of ["createdFrom", "createdTo"]) {
    if (!draft[key]) continue;

    const isoDate = parseDisplayDate(draft[key]);
    if (!isoDate) return { error: INVALID_DATE_MESSAGE };

    filters[key] = isoDate;
  }

  if (filters.createdFrom && filters.createdTo && filters.createdFrom > filters.createdTo) {
    return { error: INVALID_PERIOD_MESSAGE };
  }

  return { filters };
}

// Filtros que outra tela pode aplicar pela rota (`/users?sectorId=…`).
const ROUTE_FILTER_KEYS = Object.freeze(["propertyId", "sectorId", "jobTitleId"]);

/**
 * Rascunho inicial da lista a partir dos parâmetros da rota: só
 * `propertyId`, `sectorId` e `jobTitleId`, como texto não vazio. Função única
 * para quem abre a lista filtrada, como o "Ver colaboradores" das retiradas
 * bloqueadas de Vínculos (DOC-066 b6 a b8; SPEC-008) e as telas da SPEC-005, da
 * SPEC-006 e da SPEC-007 (conflito 7 do plano da SPEC-007).
 */
export function userFiltersFromRouteParams(params = {}) {
  const draft = { ...EMPTY_USER_FILTERS };

  for (const key of ROUTE_FILTER_KEYS) {
    const raw = Array.isArray(params?.[key]) ? params[key][0] : params?.[key];
    const value = typeof raw === "string" ? raw.trim() : "";
    if (value) draft[key] = value;
  }

  return draft;
}

const OPTION_CHIPS = [
  ["sectorId", "Setor", "sectors"],
  ["jobTitleId", "Cargo", "jobTitles"],
  ["propertyId", "Propriedade", "properties"],
];

/**
 * Chips dos filtros aplicados, como "Status: Ativo" e "Setor: Governança".
 * Recebe o rascunho que foi aplicado, para mostrar os nomes e as datas como
 * a pessoa os escolheu.
 */
export function buildUserFilterChips(applied, options) {
  const chips = [];
  const status = STATUS_FILTER_OPTIONS.find((option) => option.key === applied.statusKey);

  if (status && status.statuses.length > 0) {
    chips.push({ key: "statusKey", label: `Status: ${status.label}` });
  }

  for (const [key, label, optionsKey] of OPTION_CHIPS) {
    if (!applied[key]) continue;

    const name = options?.[optionsKey]?.find((item) => item.id === applied[key])?.name;
    chips.push({ key, label: `${label}: ${name ?? applied[key]}` });
  }

  if (applied.createdFrom) {
    chips.push({ key: "createdFrom", label: `Cadastro de: ${applied.createdFrom}` });
  }
  if (applied.createdTo) {
    chips.push({ key: "createdTo", label: `Cadastro até: ${applied.createdTo}` });
  }

  return chips;
}

/** O rascunho aplicado sem o filtro do chip retirado. */
export function removeUserFilter(applied, key) {
  return { ...applied, [key]: EMPTY_USER_FILTERS[key] };
}

/** Se a lista está restrita por busca ou por algum filtro aplicado. */
export function isListNarrowed(search, appliedFilters) {
  return Boolean(String(search ?? "").trim()) || Object.keys(appliedFilters ?? {}).length > 0;
}
