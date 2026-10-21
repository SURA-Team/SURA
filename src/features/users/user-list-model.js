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

/** Se a lista está restrita por busca ou por algum filtro aplicado. */
export function isListNarrowed(search, appliedFilters) {
  return Boolean(String(search ?? "").trim()) || Object.keys(appliedFilters ?? {}).length > 0;
}
