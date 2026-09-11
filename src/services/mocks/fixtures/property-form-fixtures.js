import {
  PROPERTY_STATUS_LABELS,
  PROPERTY_STATUS_VALUES,
} from "../../properties/property-status";

// Opcoes de preenchimento do cadastro de propriedades.
//
// `type`, `region` e `status` usam exatamente os mesmos valores que
// `properties-fixtures.js` grava em cada propriedade, para que um item recem
// criado continue sendo encontrado pela busca e pelos filtros da listagem.

export const PROPERTY_TYPE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Hotel", value: "hotel" }),
  Object.freeze({ label: "Sede administrativa", value: "headquarters" }),
]);

// Montadas a partir do vocabulario, e nao escritas a mao, para que o rotulo do
// formulario e o do card da listagem nunca divirjam.
export const PROPERTY_STATUS_OPTIONS = Object.freeze(
  PROPERTY_STATUS_VALUES.map((value) =>
    Object.freeze({ label: PROPERTY_STATUS_LABELS[value], value }),
  ),
);

// A regiao nao aparece no formulario: ela e derivada do estado escolhido, com o
// mesmo vocabulario usado pelo filtro de regiao da listagem.
const STATE_SEEDS = [
  ["AC", "Acre", "north"],
  ["AL", "Alagoas", "northeast"],
  ["AM", "Amazonas", "north"],
  ["AP", "Amapá", "north"],
  ["BA", "Bahia", "northeast"],
  ["CE", "Ceará", "northeast"],
  ["DF", "Distrito Federal", "midwest"],
  ["ES", "Espírito Santo", "southeast"],
  ["GO", "Goiás", "midwest"],
  ["MA", "Maranhão", "northeast"],
  ["MG", "Minas Gerais", "southeast"],
  ["MS", "Mato Grosso do Sul", "midwest"],
  ["MT", "Mato Grosso", "midwest"],
  ["PA", "Pará", "north"],
  ["PB", "Paraíba", "northeast"],
  ["PE", "Pernambuco", "northeast"],
  ["PI", "Piauí", "northeast"],
  ["PR", "Paraná", "south"],
  ["RJ", "Rio de Janeiro", "southeast"],
  ["RN", "Rio Grande do Norte", "northeast"],
  ["RO", "Rondônia", "north"],
  ["RR", "Roraima", "north"],
  ["RS", "Rio Grande do Sul", "south"],
  ["SC", "Santa Catarina", "south"],
  ["SE", "Sergipe", "northeast"],
  ["SP", "São Paulo", "southeast"],
  ["TO", "Tocantins", "north"],
];

export const STATE_OPTIONS = Object.freeze(
  STATE_SEEDS.map(([value, name]) =>
    Object.freeze({ label: `${value} — ${name}`, value }),
  ),
);

const REGION_BY_STATE = Object.freeze(
  Object.fromEntries(STATE_SEEDS.map(([value, , region]) => [value, region])),
);

export function findRegionByState(state) {
  return REGION_BY_STATE[String(state ?? "").toUpperCase()] ?? null;
}

export const PROPERTY_MANAGER_OPTIONS = Object.freeze([
  Object.freeze({ label: "Ana Prado", value: "manager-ana-prado" }),
  Object.freeze({ label: "Bruno Salgado", value: "manager-bruno-salgado" }),
  Object.freeze({ label: "Carla Meneses", value: "manager-carla-meneses" }),
  Object.freeze({ label: "Diego Fontes", value: "manager-diego-fontes" }),
  Object.freeze({ label: "Helena Vasques", value: "manager-helena-vasques" }),
]);

// Cenario de erro deterministico do `createProperty`, equivalente ao
// `erro@sura.test` do login. Ver `docs/mocks.md`.
export const MOCK_PROPERTY_ERROR_NAME = "propriedade com erro";

export const MOCK_PHOTO_DESCRIPTION_MAX_LENGTH = 500;
