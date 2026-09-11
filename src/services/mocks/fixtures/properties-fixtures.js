export const PROPERTIES_PAGE_SIZE = 6;

const PROPERTY_SEEDS = [
  ["Sede Curitiba", "46.905.193/0001-20", "active", 120, "headquarters", "south"],
  ["Rede Andrade Amazônia", "86.039.571/0001-55", "active", 8, "hotel", "north"],
  ["Rede Andrade Aquarius", "28.604.554/0001-17", "implementation", 0, "hotel", "southeast"],
  ["Rede Andrade Aracaju", "37.737.529/0001-00", "active", 15, "hotel", "northeast"],
  ["Rede Andrade Atlântico", "50.696.498/0001-47", "active", 10, "hotel", "south"],
  ["Rede Andrade Araras", "52.905.200/0001-07", "inactive", 0, "hotel", "southeast"],
  ["Rede Andrade Belo Horizonte", "18.321.765/0001-32", "active", 24, "hotel", "southeast"],
  ["Rede Andrade Brasília", "41.702.990/0001-61", "active", 31, "hotel", "midwest"],
  ["Rede Andrade Campinas", "29.113.458/0001-09", "implementation", 4, "hotel", "southeast"],
  ["Rede Andrade Florianópolis", "73.849.205/0001-76", "active", 18, "hotel", "south"],
  ["Rede Andrade Goiânia", "65.403.187/0001-42", "inactive", 0, "hotel", "midwest"],
  ["Rede Andrade Salvador", "10.298.634/0001-85", "active", 27, "hotel", "northeast"],
];

const TOTAL_PROPERTIES = 70;

export const MOCK_PROPERTIES = Object.freeze(
  Array.from({ length: TOTAL_PROPERTIES }, (_, index) => {
    const seed = PROPERTY_SEEDS[index % PROPERTY_SEEDS.length];
    const cycle = Math.floor(index / PROPERTY_SEEDS.length);

    return Object.freeze({
      id: `property-${index + 1}`,
      name: cycle === 0 ? seed[0] : `${seed[0]} ${cycle + 1}`,
      document: seed[1],
      status: seed[2],
      collaboratorsCount: seed[3],
      type: seed[4],
      region: seed[5],
    });
  }),
);
