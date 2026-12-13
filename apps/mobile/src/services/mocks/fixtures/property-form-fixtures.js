// Opcoes de preenchimento do cadastro de propriedades.
//
// `type` e `region` usam exatamente os mesmos valores que
// `properties-fixtures.js` grava em cada propriedade, para que um item recem
// criado continue sendo encontrado pela busca e pelos filtros da listagem.

export const PROPERTY_TYPE_OPTIONS = Object.freeze([
  Object.freeze({ label: "Hotel", value: "hotel" }),
  Object.freeze({ label: "Sede", value: "headquarters" }),
]);

// As cinco regioes do contrato (`PropertyRegion`), sempre todas e na ordem do
// filtro, com os rotulos de `getPropertyFormOptions` (DOC-060; SPEC-005, D8).
export const REGION_OPTIONS = Object.freeze([
  Object.freeze({ label: "Norte", value: "north" }),
  Object.freeze({ label: "Nordeste", value: "northeast" }),
  Object.freeze({ label: "Centro-Oeste", value: "center_west" }),
  Object.freeze({ label: "Sudeste", value: "southeast" }),
  Object.freeze({ label: "Sul", value: "south" }),
]);

// A regiao nao aparece no formulario: ela e derivada do estado escolhido, com o
// mesmo vocabulario usado pelo filtro de regiao da listagem.
const STATE_SEEDS = [
  ["AC", "Acre", "north"],
  ["AL", "Alagoas", "northeast"],
  ["AM", "Amazonas", "north"],
  ["AP", "Amapá", "north"],
  ["BA", "Bahia", "northeast"],
  ["CE", "Ceará", "northeast"],
  ["DF", "Distrito Federal", "center_west"],
  ["ES", "Espírito Santo", "southeast"],
  ["GO", "Goiás", "center_west"],
  ["MA", "Maranhão", "northeast"],
  ["MG", "Minas Gerais", "southeast"],
  ["MS", "Mato Grosso do Sul", "center_west"],
  ["MT", "Mato Grosso", "center_west"],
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

// Base simulada da busca por responsavel. Grande o bastante para que o limite de
// resultados e a busca parcial signifiquem alguma coisa, e com acento suficiente
// para exercitar a normalizacao.
//
// Telefone vem so com digitos, como um backend costuma devolver: quem exibe
// aplica a mascara.
const MANAGER_SEEDS = [
  ["Ana Prado", "41999990001"],
  ["André Bittencourt", "41999990002"],
  ["Bruno Salgado", "11988880003"],
  ["Camila Antunes", "21977770004"],
  ["Carla Meneses", "41999990005"],
  ["Cássio Ferreira", "4133330006"],
  ["Diego Fontes", "51966660007"],
  ["Eduarda Nogueira", "31955550008"],
  ["Fábio Rezende", "71944440009"],
  ["Gabriel Assunção", "81933330010"],
  ["Helena Vasques", "41999990011"],
  ["Inês Carvalho", "48922220012"],
  ["João Mendonça", "62911110013"],
  ["Júlia Barreto", "85900000014"],
  ["Luciana Peçanha", "2133330015"],
  ["Marcos Vinícius Alencar", "11987650016"],
  ["Natália Siqueira", "47998760017"],
  ["Otávio Bastos", "61987650018"],
  ["Patrícia Coimbra", "27996540019"],
  ["Rafael Quintanilha", "19995430020"],
  ["Sônia Delgado", "1633330021"],
  ["Thiago Albuquerque", "92994320022"],
  ["Vanessa Portilho", "65993210023"],
];

function toSlug(name) {
  return name
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-|-$/g, "");
}

/**
 * Identificador de responsavel de uma pessoa pelo nome, como as fixtures o
 * montam. O mock de Usuarios o usa para achar, nas propriedades, as
 * responsabilidades de um usuario (SPEC-013).
 */
export function propertyManagerIdOf(name) {
  return `manager-${toSlug(name)}`;
}

// Cargo e propriedade do vinculo oficial de cada pessoa, que Estrutura
// Organizacional devolve como `jobTitleName` e `linkPropertyName` (SPEC-013,
// research D10). A cada sete pessoas, uma fica sem vinculo, sem os dois campos.
const LINK_JOB_TITLES = [
  "Gerente de Hospedagem",
  "Gerente Geral",
  "Supervisora de Recepção",
  "Coordenador de Operações",
];
const LINK_PROPERTIES = [
  "Sede Curitiba",
  "Rede Andrade Vitória",
  "Rede Andrade Santos",
  "Rede Andrade Florianópolis",
  "Rede Andrade Porto Alegre",
];

function linkOf(position) {
  if (position % 7 === 6) return {};

  return {
    jobTitleName: LINK_JOB_TITLES[position % LINK_JOB_TITLES.length],
    linkPropertyName: LINK_PROPERTIES[position % LINK_PROPERTIES.length],
  };
}

/** Cadastro simulado dos responsaveis, com os contatos e o vinculo de cada um. */
export const MOCK_PROPERTY_MANAGERS = Object.freeze(
  MANAGER_SEEDS.map(([name, phone], position) =>
    Object.freeze({
      id: propertyManagerIdOf(name),
      name,
      phone,
      email: `${toSlug(name)}@redeandrade.com.br`,
      ...linkOf(position),
    }),
  ),
);

/** `jobTitleName` e `linkPropertyName` de um responsavel simulado, se houver. */
export function managerLinkOf(id) {
  const person = MOCK_PROPERTY_MANAGERS.find((manager) => manager.id === id);

  return {
    ...(person?.jobTitleName ? { jobTitleName: person.jobTitleName } : {}),
    ...(person?.linkPropertyName
      ? { linkPropertyName: person.linkPropertyName }
      : {}),
  };
}

/** Mesma base no formato `{ label, value }` usado pela validacao do cadastro. */
export const PROPERTY_MANAGER_OPTIONS = Object.freeze(
  MOCK_PROPERTY_MANAGERS.map((manager) =>
    Object.freeze({ label: manager.name, value: manager.id }),
  ),
);

// Cenario de erro deterministico do `createProperty`, equivalente ao
// `erro@sura.test` do login. Ver `docs/mocks.md`.
export const MOCK_PROPERTY_ERROR_NAME = "propriedade com erro";

// Salvar a edição com este nome simula outra pessoa salvando antes: a resposta
// é o HTTP 412 `PRECONDITION_FAILED` do controle otimista (ADR-017).
export const MOCK_PROPERTY_CONFLICT_NAME = "conflito";

export const MOCK_PHOTO_DESCRIPTION_MAX_LENGTH = 500;
