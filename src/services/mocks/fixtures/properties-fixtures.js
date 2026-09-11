export const PROPERTIES_PAGE_SIZE = 6;

// O nome de uma propriedade e sempre o prefixo do tipo mais a cidade. Derivar em
// vez de escrever a mao garante que os dois nao divirjam.
const NAME_PREFIX_BY_TYPE = Object.freeze({
  headquarters: "Sede",
  hotel: "Rede Andrade",
});

// [cidade, CNPJ, status, colaboradores, tipo, regiao]
//
// A regiao acompanha a cidade de verdade, porque o filtro de regiao da listagem
// usa esse campo e um dado incoerente faria a tela parecer quebrada. Cada CNPJ e
// unico: `createProperty` recusa documento repetido, e uma base com repeticao
// tornaria o cenario de 409 confuso.
const PROPERTY_SEEDS = [
  ["Curitiba", "46.905.193/0001-20", "active", 120, "headquarters", "south"],
  ["São Paulo", "58.112.470/0001-93", "active", 86, "headquarters", "southeast"],
  ["Recife", "24.733.906/0001-18", "implementation", 12, "headquarters", "northeast"],
  ["Manaus", "86.039.571/0001-55", "active", 8, "hotel", "north"],
  ["Belém", "31.480.622/0001-74", "active", 14, "hotel", "north"],
  ["Porto Velho", "49.215.803/0001-60", "inactive", 0, "hotel", "north"],
  ["Palmas", "77.304.158/0001-32", "implementation", 3, "hotel", "north"],
  ["Salvador", "10.298.634/0001-85", "active", 27, "hotel", "northeast"],
  ["Fortaleza", "63.851.240/0001-09", "active", 22, "hotel", "northeast"],
  ["Natal", "19.746.385/0001-41", "active", 16, "hotel", "northeast"],
  ["Aracaju", "37.737.529/0001-00", "active", 15, "hotel", "northeast"],
  ["Maceió", "52.018.947/0001-27", "implementation", 5, "hotel", "northeast"],
  ["São Luís", "84.360.172/0001-56", "inactive", 0, "hotel", "northeast"],
  ["João Pessoa", "26.593.418/0001-73", "active", 11, "hotel", "northeast"],
  ["Teresina", "70.185.236/0001-14", "active", 9, "hotel", "northeast"],
  ["Brasília", "41.702.990/0001-61", "active", 31, "hotel", "midwest"],
  ["Goiânia", "65.403.187/0001-42", "inactive", 0, "hotel", "midwest"],
  ["Campo Grande", "33.926.071/0001-88", "active", 13, "hotel", "midwest"],
  ["Cuiabá", "57.640.312/0001-05", "implementation", 4, "hotel", "midwest"],
  ["Rio de Janeiro", "28.604.554/0001-17", "active", 34, "hotel", "southeast"],
  ["Belo Horizonte", "18.321.765/0001-32", "active", 24, "hotel", "southeast"],
  ["Vitória", "72.458.093/0001-66", "active", 10, "hotel", "southeast"],
  ["Campinas", "29.113.458/0001-09", "implementation", 4, "hotel", "southeast"],
  ["Santos", "45.870.216/0001-30", "active", 17, "hotel", "southeast"],
  ["Araras", "52.905.200/0001-07", "inactive", 0, "hotel", "southeast"],
  ["Uberlândia", "61.239.748/0001-52", "active", 12, "hotel", "southeast"],
  ["Florianópolis", "73.849.205/0001-76", "active", 18, "hotel", "south"],
  ["Porto Alegre", "50.696.498/0001-47", "active", 20, "hotel", "south"],
  ["Londrina", "38.017.564/0001-91", "implementation", 6, "hotel", "south"],
  ["Joinville", "14.562.839/0001-23", "inactive", 0, "hotel", "south"],
];

export const MOCK_PROPERTIES = Object.freeze(
  PROPERTY_SEEDS.map(
    ([city, document, status, collaboratorsCount, type, region], index) =>
      Object.freeze({
        id: `property-${index + 1}`,
        name: `${NAME_PREFIX_BY_TYPE[type]} ${city}`,
        document,
        status,
        collaboratorsCount,
        type,
        region,
      }),
  ),
);
