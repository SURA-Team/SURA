// Filtros da lista de setores (SET 01.1, 01.7, 01.8 e 01.9).
//
// "Situação" é o parâmetro `status` de `listSectors` (RN-ORG-168): "Ativas", o
// padrão, não envia `status`, e os inativos só aparecem com "Inativas"
// (RN-ORG-167). Não há "Todas": o contrato aceita uma situação por vez (seção
// 4.1 da especificação de UX/UI, TASK-ORG-027).
//
// PENDENTE na especificação de UX/UI (seção 6.1): o filtro "Propriedade" do
// frame não existe no contrato. A tela usa `presence`, que filtra por hotéis ou
// sedes.

import {
  SECTOR_PRESENCE_OPTIONS,
  SECTOR_TYPE_OPTIONS,
} from "@/services/sectors/sectors-service";

export const EMPTY_SECTOR_FILTERS = Object.freeze({
  presence: "",
  type: "",
  status: "",
});

export const SECTOR_FILTER_FIELDS = Object.freeze([
  {
    key: "presence",
    label: "Presente em",
    chipLabel: "Presente em",
    placeholder: "Todas as propriedades",
    options: [{ label: "Todas as propriedades", value: "" }, ...SECTOR_PRESENCE_OPTIONS],
  },
  {
    key: "type",
    label: "Tipo de setor",
    chipLabel: "Tipo",
    placeholder: "Todos os tipos",
    options: [{ label: "Todos os tipos", value: "" }, ...SECTOR_TYPE_OPTIONS],
  },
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
]);

/** Chips dos filtros aplicados, como "Tipo: Operacional". */
export function buildSectorFilterChips(filters) {
  return SECTOR_FILTER_FIELDS.filter((field) => filters[field.key]).map((field) => {
    const option = field.options.find((item) => item.value === filters[field.key]);

    return {
      key: field.key,
      label: `${field.chipLabel}: ${option?.label ?? filters[field.key]}`,
    };
  });
}
