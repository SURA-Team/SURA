const PAGE_SIZE = 6;

const PROPERTY_SEEDS = [
  ["Sede Curitiba", "46.905.193/0001-20", "active", 120],
  ["Rede Andrade Amazônia", "86.039.571/0001-55", "active", 8],
  ["Rede Andrade Aquarius", "28.604.554/0001-17", "review", 0],
  ["Rede Andrade Aracaju", "37.737.529/0001-00", "active", 15],
  ["Rede Andrade Atlântico", "50.696.498/0001-47", "active", 10],
  ["Rede Andrade Araras", "52.905.200/0001-07", "inactive", 0],
  ["Rede Andrade Belo Horizonte", "18.321.765/0001-32", "active", 24],
  ["Rede Andrade Brasília", "41.702.990/0001-61", "active", 31],
  ["Rede Andrade Campinas", "29.113.458/0001-09", "review", 4],
  ["Rede Andrade Florianópolis", "73.849.205/0001-76", "active", 18],
  ["Rede Andrade Goiânia", "65.403.187/0001-42", "inactive", 0],
  ["Rede Andrade Salvador", "10.298.634/0001-85", "active", 27],
];

const properties = Array.from({ length: 70 }, (_, index) => {
  const seed = PROPERTY_SEEDS[index % PROPERTY_SEEDS.length];
  const cycle = Math.floor(index / PROPERTY_SEEDS.length);

  return {
    id: `property-${index + 1}`,
    name: cycle === 0 ? seed[0] : `${seed[0]} ${cycle + 1}`,
    document: seed[1],
    status: seed[2],
    collaboratorsCount: seed[3],
  };
});

// Simula o payload paginado que sera retornado pelo backend.
export async function listProperties({ page = 1, pageSize = PAGE_SIZE } = {}) {
  const totalItems = properties.length;
  const totalPages = Math.ceil(totalItems / pageSize);
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return Promise.resolve({
    items: properties.slice(start, start + pageSize),
    pagination: {
      page: safePage,
      pageSize,
      totalItems,
      totalPages,
    },
  });
}
