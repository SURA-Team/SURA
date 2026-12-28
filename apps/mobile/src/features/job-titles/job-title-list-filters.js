// Filtro da lista de cargos (CARG 01.1, 01.7 e 01.8; SPEC-007, D6): só
// "Situação", com Todas (`all`, padrão, DEC-012), Ativas e Inativas. O filtro
// "Setor" do frame saiu da spec (FR-006, clarificação de 2026-11-27).
//
// Vínculos → Cargos (SPEC-008) continua sem "Todas" e sem `status` por padrão.

export const JOB_TITLE_LIST_DEFAULT_FILTERS = Object.freeze({ status: "all" });

export const JOB_TITLE_STATUS_FIELD = Object.freeze({
  key: "status",
  label: "Situação",
  chipLabel: "Situação",
  placeholder: "Todas",
  options: Object.freeze([
    Object.freeze({ label: "Todas", value: "all" }),
    Object.freeze({ label: "Ativas", value: "active" }),
    Object.freeze({ label: "Inativas", value: "inactive" }),
  ]),
});

/** Campos do painel "Filtrar cargos". */
export const JOB_TITLE_LIST_FILTER_FIELDS = Object.freeze([JOB_TITLE_STATUS_FIELD]);

/** Se a situação escolhida difere de "Todas". */
export function hasActiveJobTitleListFilters(filters) {
  return Boolean(filters?.status) && filters.status !== "all";
}

/** Chip da situação aplicada; "Todas" é o padrão e não vira chip. */
export function buildJobTitleFilterChips(filters) {
  if (!hasActiveJobTitleListFilters(filters)) return [];

  const option = JOB_TITLE_STATUS_FIELD.options.find((item) => item.value === filters.status);
  // CARG 07.05: o chip mostra só a situação escolhida ("Inativas").
  return [{ key: "status", label: option?.label ?? filters.status }];
}

/** "Ver N cargos" no painel; sem o total, como na falha, "Ver cargos". */
export function formatJobTitlePreviewLabel(totalItems) {
  if (typeof totalItems !== "number") return "Ver cargos";
  return totalItems === 1 ? "Ver 1 cargo" : `Ver ${totalItems} cargos`;
}
