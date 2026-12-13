import { managerLinkOf, MOCK_PROPERTY_MANAGERS, propertyManagerIdOf } from "./property-form-fixtures";

export const PROPERTIES_PAGE_SIZE = 6;

// O nome de uma propriedade e sempre o prefixo do tipo mais a cidade. Derivar em
// vez de escrever a mao garante que os dois nao divirjam.
const NAME_PREFIX_BY_TYPE = Object.freeze({
  headquarters: "Sede",
  hotel: "Rede Andrade",
});

// Alem das tres sedes que ja existiam, capitais estrategicas tambem usam o
// perfil administrativo. Assim o conjunto cobre todas as quatro fotos de sede
// e ainda preserva um exemplo sem imagem.
const HEADQUARTERS_INDEXES = new Set([0, 1, 2, 15, 19, 27]);

const LOCATION_BY_INDEX = Object.freeze([
  ["PR", "Paraná"],
  ["SP", "São Paulo"],
  ["PE", "Pernambuco"],
  ["AM", "Amazonas"],
  ["PA", "Pará"],
  ["RO", "Rondônia"],
  ["TO", "Tocantins"],
  ["BA", "Bahia"],
  ["CE", "Ceará"],
  ["RN", "Rio Grande do Norte"],
  ["SE", "Sergipe"],
  ["AL", "Alagoas"],
  ["MA", "Maranhão"],
  ["PB", "Paraíba"],
  ["PI", "Piauí"],
  ["DF", "Distrito Federal"],
  ["GO", "Goiás"],
  ["MS", "Mato Grosso do Sul"],
  ["MT", "Mato Grosso"],
  ["RJ", "Rio de Janeiro"],
  ["MG", "Minas Gerais"],
  ["ES", "Espírito Santo"],
  ["SP", "São Paulo"],
  ["SP", "São Paulo"],
  ["SP", "São Paulo"],
  ["MG", "Minas Gerais"],
  ["SC", "Santa Catarina"],
  ["RS", "Rio Grande do Sul"],
  ["PR", "Paraná"],
  ["SC", "Santa Catarina"],
]);

// Os nomes saem do mesmo cadastro que a busca por responsavel consulta, para que
// a edicao consiga reencontrar o identificador de quem ja responde pela
// propriedade e mostrar o campo de responsavel ja preenchido. O nome de cada
// linha e o principal da propriedade; o telefone e o e-mail sao os da
// propriedade.
const MANAGERS = Object.freeze([
  ["Ana Prado", "(41) 99999-0001", "ana.prado"],
  ["Bruno Salgado", "(11) 98888-0003", "bruno.salgado"],
  ["Camila Antunes", "(21) 97777-0004", "camila.antunes"],
  ["Diego Fontes", "(51) 96666-0007", "diego.fontes"],
  ["Helena Vasques", "(41) 99999-0011", "helena.vasques"],
  ["Thiago Albuquerque", "(92) 99432-0022", "thiago.albuquerque"],
]);

// Setores iniciais de cada tipo de propriedade. Toda propriedade do tipo tem
// exatamente esses setores (ADR-017 e `getPropertyTypeSectors`). Os nomes sao os
// de `sectors-fixtures.js`. Manutenção existe nos dois tipos. A
// lista vigente, que `replacePropertyTypeSectors` altera, fica em
// `property-type-sectors-store.js`.
const SECTORS_BY_TYPE = Object.freeze({
  headquarters: Object.freeze([
    "Financeiro",
    "Atendimento",
    "Tarifário",
    "Consistência",
    "Grupos e Eventos",
    "Reservas",
    "Eventos",
    "Compras",
    "Contabilidade",
    "Recursos Humanos",
    "Tecnologia",
    "Operações",
    "Jurídico",
    "Controladoria",
    "Manutenção",
  ]),
  hotel: Object.freeze([
    "Recepção",
    "Governança",
    "Copa",
    "Manutenção",
    "Lavanderia",
  ]),
});

/** Mesmo identificador que `sectors-fixtures.js` gera para o setor. */
export function sectorIdOf(name) {
  return `sector-${name
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "")}`;
}

/** Setores do tipo no formato `SectorRef` do contrato (`{ id, name }`). */
export function sectorsOfType(type) {
  return Object.freeze(
    (SECTORS_BY_TYPE[type] ?? []).map((name) =>
      Object.freeze({ id: sectorIdOf(name), name }),
    ),
  );
}

const PHOTO_KEYS_BY_TYPE = Object.freeze({
  headquarters: Object.freeze([
    "headquarters-1",
    "headquarters-2",
    "headquarters-3",
    "headquarters-4",
  ]),
  hotel: Object.freeze([
    "hotel-1",
    "hotel-2",
    "hotel-3",
    "hotel-4",
    "hotel-5",
    "hotel-6",
  ]),
});

function photoKeyFor(type, ordinal) {
  const keys = PHOTO_KEYS_BY_TYPE[type];
  const cycleLength = keys.length + 1;
  const position = ordinal % cycleLength;

  // O ultimo item de cada ciclo exercita explicitamente o estado sem foto.
  return position === keys.length ? null : keys[position];
}

// Responsáveis de cada propriedade (SPEC-013, ADR-040): de 1 a 5, o principal
// primeiro. Sem entrada aqui, a propriedade tem só o principal de `MANAGERS`.
// Os índices são os de `PROPERTY_SEEDS`.
const MANAGERS_BY_INDEX = Object.freeze({
  // P2 (Rede Andrade Belém): principal e um adicional. Carla e Eduarda também
  // são usuárias no mock de Usuários, para a inativação e a transferência.
  4: Object.freeze(["Carla Meneses", "Eduarda Nogueira"]),
  // R (Gabriel Assunção): vínculo oficial na Sede Curitiba e adicional em dois
  // hotéis, como o gerente regional (RN-ORG-51).
  7: Object.freeze(["Bruno Salgado", "Gabriel Assunção"]),
  8: Object.freeze(["Camila Antunes", "Gabriel Assunção"]),
  // P5 (Rede Andrade Belo Horizonte): o limite de 5 (FR-011).
  20: Object.freeze([
    "Camila Antunes",
    "Fábio Rezende",
    "Inês Carvalho",
    "João Mendonça",
    "Júlia Barreto",
  ]),
});

/** `PropertyManager` do contrato: `{ id, name, primary }`. */
function managersOf(names) {
  return Object.freeze(
    names.map((name, position) => {
      const id =
        MOCK_PROPERTY_MANAGERS.find((manager) => manager.name === name)?.id ??
        propertyManagerIdOf(name);

      // Cargo e propriedade do vínculo, quando a pessoa tem (research D10).
      return Object.freeze({ id, name, primary: position === 0, ...managerLinkOf(id) });
    }),
  );
}

/**
 * Situações da tabela de casos da SPEC-013
 * (`specs/013-responsaveis-de-propriedade-e-setor/contracts/casos-de-teste-dos-responsaveis.md`)
 * que fazem sentido no aplicativo. P1, P2, P5 e PI são propriedades; R, C1, C2
 * e NC são identificadores de responsável.
 */
export const MOCK_MANAGER_CASES = Object.freeze({
  // Ana Prado, única responsável e principal.
  P1: "property-1",
  // Carla Meneses principal e Eduarda Nogueira adicional.
  P2: "property-5",
  // Cinco responsáveis: "Adicionar responsável" desativado.
  P5: "property-21",
  // Inativa, sem responsáveis (RN-ORG-40).
  PI: "property-6",
  // Gabriel Assunção, adicional em `property-8` e `property-9`.
  R: "manager-gabriel-assuncao",
  // Candidatos que não respondem por nenhuma propriedade.
  C1: "manager-andre-bittencourt",
  C2: "manager-cassio-ferreira",
  // Não é candidato: o cadastro, a edição e a reativação o recusam.
  NC: "user-nao-candidato",
});

/** O responsável principal da propriedade, ou `undefined` na inativa. */
export function primaryManagerOf(property) {
  return (property?.managers ?? []).find((manager) => manager.primary);
}

// `occurredAt` em ISO 8601 UTC, como no contrato: a formatação é do cliente.
function buildHistory(index, managerName, firstSector) {
  return Object.freeze([
    Object.freeze({
      occurredAt: `2026-08-${String((index % 24) + 1).padStart(2, "0")}T13:00:00Z`,
      description: `Responsável atualizado para ${managerName}`,
    }),
    Object.freeze({
      occurredAt: `2026-05-${String((index % 20) + 1).padStart(2, "0")}T13:00:00Z`,
      description: `Setor ${firstSector.name} vinculado à propriedade`,
    }),
    Object.freeze({
      occurredAt: "2024-03-15T13:00:00Z",
      description: "Propriedade cadastrada no S.U.R.A.",
    }),
  ]);
}

/**
 * Chave da imagem local de cada arquivo simulado. O mock devolve a `photoUrl`
 * como `mock-asset://<chave>`, e `property-images.js` resolve a imagem do
 * bundle; no modo real a `photoUrl` é a URL temporária do Serviço de Arquivos.
 */
export function mockPhotoFileIdOf(photoKey) {
  return photoKey ? `file-${photoKey}` : null;
}

export const MOCK_PHOTO_URL_SCHEME = "mock-asset://";

// [cidade, CNPJ, status, porte da equipe, tipo, regiao]
//
// O porte dimensiona `jobTitlesCount` e os cenários dos mocks de setores. Os
// colaboradores e os convites pendentes da propriedade vêm dos usuários do mock
// (`countPropertyLinks`).
//
// A regiao acompanha a cidade de verdade, porque o filtro de regiao da listagem
// usa esse campo e um dado incoerente faria a tela parecer quebrada. Cada CNPJ e
// unico: `createProperty` recusa documento repetido, e uma base com repeticao
// tornaria o cenario de 409 confuso.
const PROPERTY_SEEDS = [
  ["Curitiba", "46.905.193/0001-20", "active", 120, "headquarters", "south"],
  ["São Paulo", "58.112.470/0001-27", "active", 86, "headquarters", "southeast"],
  ["Recife", "24.733.906/0001-83", "active", 12, "headquarters", "northeast"],
  ["Manaus", "86.039.571/0001-55", "active", 8, "hotel", "north"],
  ["Belém", "31.480.622/0001-98", "active", 14, "hotel", "north"],
  ["Porto Velho", "49.215.803/0001-52", "inactive", 0, "hotel", "north"],
  ["Palmas", "77.304.158/0001-80", "active", 3, "hotel", "north"],
  ["Salvador", "10.298.634/0001-26", "active", 27, "hotel", "northeast"],
  ["Fortaleza", "63.851.240/0001-10", "active", 22, "hotel", "northeast"],
  ["Natal", "19.746.385/0001-69", "active", 16, "hotel", "northeast"],
  ["Aracaju", "37.737.529/0001-00", "active", 15, "hotel", "northeast"],
  ["Maceió", "52.018.947/0001-23", "active", 5, "hotel", "northeast"],
  ["São Luís", "84.360.172/0001-66", "inactive", 0, "hotel", "northeast"],
  ["João Pessoa", "26.593.418/0001-43", "active", 11, "hotel", "northeast"],
  ["Teresina", "70.185.236/0001-25", "active", 9, "hotel", "northeast"],
  ["Brasília", "41.702.990/0001-97", "active", 31, "hotel", "center_west"],
  ["Goiânia", "65.403.187/0001-10", "inactive", 0, "hotel", "center_west"],
  ["Campo Grande", "33.926.071/0001-79", "active", 13, "hotel", "center_west"],
  ["Cuiabá", "57.640.312/0001-87", "active", 4, "hotel", "center_west"],
  ["Rio de Janeiro", "28.604.554/0001-17", "active", 34, "hotel", "southeast"],
  ["Belo Horizonte", "18.321.765/0001-99", "active", 24, "hotel", "southeast"],
  ["Vitória", "72.458.093/0001-03", "active", 10, "hotel", "southeast"],
  ["Campinas", "29.113.458/0001-39", "active", 4, "hotel", "southeast"],
  ["Santos", "45.870.216/0001-46", "active", 17, "hotel", "southeast"],
  ["Araras", "52.905.200/0001-97", "inactive", 0, "hotel", "southeast"],
  ["Uberlândia", "61.239.748/0001-36", "active", 12, "hotel", "southeast"],
  ["Florianópolis", "73.849.205/0001-10", "active", 18, "hotel", "south"],
  ["Porto Alegre", "50.696.498/0001-47", "active", 20, "hotel", "south"],
  ["Londrina", "38.017.564/0001-00", "active", 6, "hotel", "south"],
  ["Joinville", "14.562.839/0001-28", "inactive", 0, "hotel", "south"],
];

let headquartersOrdinal = 0;
let hotelOrdinal = 0;

export const MOCK_PROPERTIES = Object.freeze(
  PROPERTY_SEEDS.map(
    ([city, document, status, teamSize, seedType, region], index) => {
      const type = HEADQUARTERS_INDEXES.has(index) ? "headquarters" : seedType;
      const ordinal =
        type === "headquarters" ? headquartersOrdinal++ : hotelOrdinal++;
      const [stateCode, state] = LOCATION_BY_INDEX[index];
      const [defaultManagerName, phone, emailPrefix] = MANAGERS[index % MANAGERS.length];
      const managerNames = MANAGERS_BY_INDEX[index] ?? [defaultManagerName];
      const sectors = sectorsOfType(type);

      return Object.freeze({
        id: `property-${index + 1}`,
        // Código interno (RN-ORG-02): existe no contrato, mas não vai para a tela.
        code: `PRO-${String(index + 1).padStart(4, "0")}`,
        name: `${NAME_PREFIX_BY_TYPE[type]} ${city}`,
        // O contrato guarda o CNPJ só com dígitos; a máscara é da interface.
        document: document.replace(/\D/g, ""),
        status,
        // Porte da equipe, só para os cenários dos mocks de setores. Não é o
        // `collaboratorsCount`: o mock de propriedades o conta dos usuários do
        // mock (`countPropertyLinks`), para bater com a lista de usuários.
        teamSize,
        type,
        region,
        city,
        state,
        stateCode,
        zipCode: `${String(80000 + index * 137).padStart(5, "0")}${String(100 + index).slice(-3)}`,
        addressLine: `Avenida Central, ${120 + index * 17} — Centro`,
        // A propriedade inativa não tem responsáveis: a inativação os encerra
        // (RN-ORG-21 e RN-ORG-40).
        managers: status === "inactive" ? Object.freeze([]) : managersOf(managerNames),
        phone: phone.replace(/\D/g, ""),
        email: `${emailPrefix}@redeandrade.com.br`,
        notes: "",
        photoFileId: mockPhotoFileIdOf(photoKeyFor(type, ordinal)),
        photoDescription: `Fachada da ${NAME_PREFIX_BY_TYPE[type].toLowerCase()} em ${city}`,
        sectors,
        jobTitlesCount: Math.max(1, Math.ceil(teamSize / 15)),
        history: buildHistory(index, managerNames[0], sectors[0]),
      });
    },
  ),
);
