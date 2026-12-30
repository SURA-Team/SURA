// Filtros da lista de setores (SET 06.13) e de Vínculos →
// Setores (SPEC-006, D7).
//
// Lista de setores: "Tipo de propriedade" envia `presence` (`hotels` ou
// `headquarters`, DOC-067); "Tipo de setor" usa os tipos de
// `getSectorFormOptions`; "Situação" tem Todas (`all`, padrão, DEC-012), Ativas
// e Inativas, como a lista de propriedades.
//
// Vínculos → Setores (SPEC-008) continua só com os setores ativos por padrão,
// sem "Todas", porque um setor inativo não recebe cargos.

import { FILTER_FIELD_DISPLAYS } from "@/components/ui/FilterPanel";
import { SECTOR_PRESENCE_OPTIONS } from "@/services/sectors/sectors-service";

const ALL_TYPES_OPTION = Object.freeze({ label: "Todos os tipos", value: "" });

function sectorTypeField(typeOptions = []) {
  return {
    key: "type",
    label: "Tipo de setor",
    chipLabel: "Tipo",
    placeholder: "Todos os tipos",
    options: [ALL_TYPES_OPTION, ...typeOptions],
  };
}

/** Filtros da lista de setores; "Todas" é o padrão. */
export const SECTOR_LIST_DEFAULT_FILTERS = Object.freeze({
  presence: "",
  type: "",
  status: "all",
});

/**
 * Campos do painel da lista de setores, na ordem do SET 06.13, com os tipos
 * recebidos do servidor.
 */
export function buildSectorListFilterFields(typeOptions = []) {
  return [
    {
      key: "status",
      label: "Situação",
      chipLabel: "Situação",
      placeholder: "Todas",
      display: FILTER_FIELD_DISPLAYS.CHIPS,
      options: [
        { label: "Todas", value: "all" },
        { label: "Ativas", value: "active" },
        { label: "Inativas", value: "inactive" },
      ],
    },
    {
      key: "presence",
      label: "Tipo de propriedade",
      chipLabel: "Tipo de propriedade",
      display: FILTER_FIELD_DISPLAYS.CHIPS,
      options: [
        { label: "Hotel", value: "hotels" },
        { label: "Sede", value: "headquarters" },
      ],
    },
    { ...sectorTypeField(typeOptions), display: FILTER_FIELD_DISPLAYS.SELECT },
  ];
}

/**
 * Rascunho do painel depois de um toque. "Tipo de propriedade" não tem um botão
 * para "todos": tocar de novo no escolhido desmarca.
 */
export function changeSectorListFilter(filters, key, value) {
  const isUnselecting = key === "presence" && filters.presence === value;

  return { ...filters, [key]: isUnselecting ? "" : value };
}

/** Se algum filtro da lista de setores difere do padrão. */
export function hasActiveSectorListFilters(filters) {
  return Boolean(filters.presence || filters.type || filters.status !== "all");
}

/** "Ver N setores" no painel; sem o total, como na falha, "Ver setores". */
export function formatSectorPreviewLabel(totalItems) {
  if (typeof totalItems !== "number") return "Ver setores";
  return totalItems === 1 ? "Ver 1 setor" : `Ver ${totalItems} setores`;
}

/** Filtros de Vínculos → Setores: "Ativas" é o padrão, sem `status`. */
export const EMPTY_SECTOR_FILTERS = Object.freeze({
  presence: "",
  type: "",
  status: "",
});

/** Campos do painel de Vínculos → Setores, com os tipos recebidos do servidor. */
export function buildSectorFilterFields(typeOptions = []) {
  return [
    {
      key: "presence",
      label: "Presente em",
      chipLabel: "Presente em",
      placeholder: "Todas as propriedades",
      options: [{ label: "Todas as propriedades", value: "" }, ...SECTOR_PRESENCE_OPTIONS],
    },
    sectorTypeField(typeOptions),
    {
      key: "status",
      label: "Situação",
      chipLabel: "Situação",
      placeholder: "Ativas",
      options: [
        { label: "Ativas", value: "" },
        { label: "Inativas", value: "inactive" },
      ],
    },
  ];
}

/**
 * Chips dos filtros aplicados, como "Tipo: Operacional". "Todas" é o padrão da
 * lista de setores e não vira chip.
 */
export function buildSectorFilterChips(filters, fields = buildSectorFilterFields()) {
  return fields
    .filter((field) => filters[field.key] && !(field.key === "status" && filters.status === "all"))
    .map((field) => {
      const option = field.options.find((item) => item.value === filters[field.key]);

      return {
        key: field.key,
        label: `${field.chipLabel}: ${option?.label ?? filters[field.key]}`,
      };
    });
}
