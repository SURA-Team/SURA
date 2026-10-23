// Filtros da lista de propriedades (PROP 01.1, 01.7, 01.8 e 01.9).
//
// "Situação" é o parâmetro `status` de `listProperties` (RN-ORG-168). "Ativas",
// o padrão, não envia `status`, e o servidor devolve as ativas e as em
// implantação; "Inativas" envia `status=inactive` (RN-ORG-167). Não há "Todas":
// o contrato aceita uma situação por vez (seção 4.1 da especificação de UX/UI,
// TASK-ORG-027). PENDENTE na especificação: as opções não incluem "Em
// implantação".
//
// PENDENTE no contrato: o vocabulário de `region`. As opções abaixo seguem o
// que o mock deriva da UF.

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
    key: "region",
    label: "Região",
    chipLabel: "Região",
    placeholder: "Todas as regiões",
    options: [
      { label: "Todas as regiões", value: "" },
      { label: "Norte", value: "north" },
      { label: "Nordeste", value: "northeast" },
      { label: "Centro-Oeste", value: "midwest" },
      { label: "Sudeste", value: "southeast" },
      { label: "Sul", value: "south" },
    ],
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

/** Chips dos filtros aplicados, como "Tipo: Hotel" e "Região: Sul". */
export function buildFilterChips(filters) {
  return PROPERTY_FILTER_FIELDS.filter((field) => filters[field.key]).map(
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
