import { FILTER_FIELD_DISPLAYS } from "@/components/ui/FilterPanel";

// Filtros da lista de propriedades (PROP 05.50, 01.7, 01.8 e 01.9).
//
// "Situação" é o parâmetro `status` de `listProperties` (RN-ORG-168), uma
// situação por vez: "Todas", o padrão, envia `status=all`; "Ativas", `active`; e
// "Inativas", `inactive` (ADR-048, item 2; PROP 19.01; SPEC-019, FR-012 e
// research D3). No estado do filtro, "Todas" é o valor vazio, para não contar
// como filtro aplicado; `toPropertyListFilters` o traduz para `all` no pedido. A
// propriedade só tem Ativa e Inativa (ADR-037).
//
// "Região" não tem lista própria: as opções vêm de `regions` de
// `getPropertyFormOptions` (SPEC-005, D8; DOC-060), e um rótulo novo do
// servidor aparece sem nova versão do aplicativo (SC-007).

export const EMPTY_PROPERTY_FILTERS = Object.freeze({
  type: "",
  region: "",
  status: "",
});

export const PROPERTY_FILTER_FIELDS = Object.freeze([
  {
    key: "type",
    label: "Tipo de propriedade",
    chipLabel: "Tipo",
    placeholder: "Todos os tipos",
    options: [
      { label: "Todos os tipos", value: "" },
      { label: "Hotel", value: "hotel" },
      { label: "Sede", value: "headquarters" },
    ],
  },
  {
    key: "status",
    label: "Situação",
    chipLabel: "Situação",
    placeholder: "Todas",
    options: [
      { label: "Todas", value: "" },
      { label: "Ativas", value: "active" },
      { label: "Inativas", value: "inactive" },
    ],
  },
]);

export const REGION_OPTIONS_STATE = Object.freeze({
  LOADING: "loading",
  READY: "ready",
  ERROR: "error",
});

const ALL_REGIONS_OPTION = Object.freeze({ label: "Todas as regiões", value: "" });

// Textos do campo Região em cada estado das opções (PROP 05.49 a 05.51).
const REGION_PLACEHOLDERS = Object.freeze({
  [REGION_OPTIONS_STATE.LOADING]: "Carregando as opções…",
  [REGION_OPTIONS_STATE.READY]: "Todas as regiões",
  [REGION_OPTIONS_STATE.ERROR]: "Indisponível",
});

const REGION_HINTS = Object.freeze({
  [REGION_OPTIONS_STATE.READY]: "A região vem do estado da propriedade.",
  [REGION_OPTIONS_STATE.ERROR]:
    "Não foi possível carregar as regiões. Os outros filtros e a lista continuam funcionando.",
});

/**
 * Campo "Região" com as opções de `regions`, depois de "Todas as regiões", que
 * não envia `region`. Carregando ou com erro, só "Todas as regiões": a lista e
 * os outros filtros continuam funcionando (SPEC-005, D8).
 */
export function buildRegionField({ state = REGION_OPTIONS_STATE.LOADING, regions = [] } = {}) {
  const isReady = state === REGION_OPTIONS_STATE.READY;

  return {
    key: "region",
    label: "Região",
    chipLabel: "Região",
    placeholder: REGION_PLACEHOLDERS[state] ?? REGION_PLACEHOLDERS[REGION_OPTIONS_STATE.LOADING],
    hint: REGION_HINTS[state],
    options: [ALL_REGIONS_OPTION, ...(isReady ? regions : [])],
  };
}

/**
 * Campos do painel: o tipo num campo que abre e a região com todas as opções à
 * vista (PROP 05.50). Sem as regiões do servidor, a lista teria só "Todas as
 * regiões"; o campo, então, mostra que está carregando ou indisponível (PROP
 * 05.49 e 05.51).
 */
export function buildPropertySelectFilterFields(regionField) {
  const [typeField] = PROPERTY_FILTER_FIELDS;
  const hasRegions = regionField.options.length > 1;

  return [
    { ...typeField, display: FILTER_FIELD_DISPLAYS.SELECT },
    {
      ...regionField,
      display: hasRegions ? FILTER_FIELD_DISPLAYS.LIST : FILTER_FIELD_DISPLAYS.SELECT,
    },
  ];
}

// Situação na pílula "Situação: Todas" da própria lista, fora do painel
// "Filtrar propriedades" (PROP 19.01, DEC-114 q3, SPEC-019 FR-012). A pílula
// aberta ainda não tem frame: ela mostra estes chips, os mesmos que ficavam no
// painel (PROP 01.1), até a UX/UI desenhá-la.
export const PROPERTY_STATUS_CHIP_OPTIONS = Object.freeze([
  { key: "all", label: "Todas" },
  { key: "active", label: "Ativas" },
  { key: "inactive", label: "Inativas" },
]);

/** Dica abaixo da pílula com "Todas" (PROP 19.01). */
export const STATUS_ALL_HINT = '"Todas" inclui ativos e inativos.';

/** "Situação: Todas", "Situação: Ativas" ou "Situação: Inativas". */
export function formatStatusPillLabel(status) {
  const option = PROPERTY_STATUS_CHIP_OPTIONS.find((item) => item.key === statusChipKey(status));

  return `Situação: ${option.label}`;
}

/** Os filtros do painel (tipo e região) voltam ao padrão; a situação fica. */
export function clearPanelFilters(filters) {
  return { ...EMPTY_PROPERTY_FILTERS, status: filters.status };
}

export function statusChipKey(status) {
  return status === "active" || status === "inactive" ? status : "all";
}

export function statusFromChipKey(key) {
  return key === "active" || key === "inactive" ? key : "";
}

/**
 * Filtros como vão para `listProperties`: a situação vazia ("Todas") vira
 * `status=all` (FR-012).
 */
export function toPropertyListFilters(filters) {
  return { ...filters, status: filters.status || "all" };
}

/**
 * Quantos filtros do painel diferem do padrão: tipo e região. A situação fica na
 * pílula da lista (PROP 19.01) e não conta.
 */
export function countActiveFilters(filters) {
  return [filters.type, filters.region].filter(Boolean).length;
}

/** "Limpar (n)", ou "Limpar" quando nada difere do padrão. */
export function formatClearFiltersLabel(filters) {
  const count = countActiveFilters(filters);
  return count > 0 ? `Limpar (${count})` : "Limpar";
}

/**
 * "Ver N propriedades": o total que o painel vai mostrar. Sem o total, por
 * enquanto ou por falha da consulta, fica "Ver propriedades".
 */
export function formatPreviewLabel(totalItems) {
  if (typeof totalItems !== "number") return "Ver propriedades";
  return totalItems === 1 ? "Ver 1 propriedade" : `Ver ${totalItems} propriedades`;
}

/**
 * Chips dos filtros aplicados no painel, como "Tipo: Hotel" e "Região: Sul". O
 * rótulo da região vem do campo montado com as opções do servidor
 * (`buildRegionField`). A situação aparece na pílula (PROP 19.01), não aqui.
 */
export function buildFilterChips(filters, regionField = buildRegionField()) {
  const [typeField] = PROPERTY_FILTER_FIELDS;

  return [typeField, regionField].filter((field) => filters[field.key]).map(
    (field) => {
      const option = field.options.find(
        (item) => item.value === filters[field.key],
      );

      return {
        key: field.key,
        label: `${field.chipLabel}: ${option?.label ?? filters[field.key]}`,
      };
    },
  );
}

export function hasActiveFilters(filters) {
  return Object.values(filters).some(Boolean);
}

/**
 * A última página existente quando a pedida passou do fim, ou `null` quando ela
 * existe. O contrato não promete devolver a última página: depois de uma
 * inativação, por exemplo, a página aberta pode deixar de existir e voltar
 * vazia.
 */
export function findPageOutOfRange(pagination, page) {
  const lastPage = Math.max(1, pagination?.totalPages ?? 1);

  return page > lastPage ? lastPage : null;
}
