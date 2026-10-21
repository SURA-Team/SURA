process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  SECTOR_PRESENCE,
  SECTOR_PRESENCE_METRICS,
  exportSectorsReport,
  getSectorPresenceRanking,
  listSectors,
} = require("../sectors/sectors-service");
const {
  MOCK_SECTORS,
  SECTORS_PAGE_SIZE,
} = require("../mocks/fixtures/sectors-fixtures");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");

describe("listSectors", () => {
  it("pagina a base no mesmo formato da listagem de propriedades", async () => {
    const response = await listSectors();

    expect(response.items).toHaveLength(SECTORS_PAGE_SIZE);
    expect(response.pagination).toEqual({
      page: 1,
      pageSize: SECTORS_PAGE_SIZE,
      totalItems: MOCK_SECTORS.length,
      totalPages: Math.ceil(MOCK_SECTORS.length / SECTORS_PAGE_SIZE),
    });
    expect(response.items[0]).toEqual({
      id: expect.any(String),
      name: expect.any(String),
      type: expect.any(String),
      presence: expect.any(String),
      propertiesCount: expect.any(Number),
      collaboratorsCount: expect.any(Number),
      status: expect.any(String),
    });
  });

  it("leva uma página fora do intervalo para a última", async () => {
    const response = await listSectors({ page: 99 });

    expect(response.pagination.page).toBe(response.pagination.totalPages);
    expect(response.items.length).toBeGreaterThan(0);
  });

  it("busca pelo nome ignorando caixa e acento", async () => {
    const response = await listSectors({ search: "RECEPCAO" });

    expect(response.items.map((sector) => sector.name)).toEqual(["Recepção"]);
  });

  it("filtra por presença e por tipo ao mesmo tempo", async () => {
    const response = await listSectors({
      filters: { presence: SECTOR_PRESENCE.HEADQUARTERS, type: "administrative" },
      pageSize: 50,
    });

    expect(response.items.length).toBeGreaterThan(0);
    response.items.forEach((sector) => {
      expect(sector.presence).toBe(SECTOR_PRESENCE.HEADQUARTERS);
      expect(sector.type).toBe("administrative");
    });
  });

  it("responde vazio, e não com erro, quando nada casa", async () => {
    const response = await listSectors({ search: "inexistente" });

    expect(response.items).toEqual([]);
    expect(response.pagination).toMatchObject({ totalItems: 0, totalPages: 1 });
  });
});

describe("coerência com as propriedades", () => {
  it("conta e localiza cada setor pelas propriedades que o listam", () => {
    MOCK_SECTORS.forEach((sector) => {
      const properties = MOCK_PROPERTIES.filter((property) =>
        property.sectors.some((item) => item.id === sector.id),
      );
      const types = new Set(properties.map((property) => property.type));

      expect(sector.propertiesCount).toBe(properties.length);
      // Nenhum setor fica em hotéis e sedes ao mesmo tempo.
      expect(types.size).toBeLessThanOrEqual(1);
      if (types.has("hotel")) expect(sector.presence).toBe("hotels");
      else if (types.has("headquarters")) expect(sector.presence).toBe("headquarters");
      else expect(sector.presence).toBeNull();
    });
  });

  it("todo setor listado numa propriedade existe na listagem de setores", () => {
    // `SectorRef` do contrato: o id e o nome batem com o setor da listagem.
    const sectorsById = new Map(MOCK_SECTORS.map((sector) => [sector.id, sector]));

    MOCK_PROPERTIES.flatMap((property) => property.sectors).forEach((ref) => {
      expect(sectorsById.get(ref.id)?.name).toBe(ref.name);
    });
  });
});

describe("proporção de colaboradores", () => {
  function sumCollaborators(predicate) {
    return MOCK_SECTORS.filter(predicate).reduce(
      (total, sector) => total + sector.collaboratorsCount,
      0,
    );
  }

  it("segue a rede: ~1600 nos hotéis, ~200 nas sedes e poucos no apoio", () => {
    expect(
      sumCollaborators(
        (sector) => sector.presence === "hotels" && sector.type !== "support",
      ),
    ).toBe(1600);
    expect(
      sumCollaborators(
        (sector) =>
          sector.presence === "headquarters" && sector.type !== "support",
      ),
    ).toBe(200);
    expect(sumCollaborators((sector) => sector.type === "support")).toBeLessThan(
      100,
    );
  });
});

describe("getSectorPresenceRanking", () => {
  it("traz todos os setores ativos, do maior para o menor", async () => {
    const ranking = await getSectorPresenceRanking();

    const hotelsCount = MOCK_PROPERTIES.filter(
      (property) => property.type === "hotel",
    ).length;

    expect(ranking.metric).toBe(SECTOR_PRESENCE_METRICS.PROPERTIES);
    expect(ranking.max).toBe(hotelsCount);
    expect(ranking.items).toHaveLength(
      MOCK_SECTORS.filter((sector) => sector.status === "active").length,
    );
    expect(ranking.items[0]).toMatchObject({ name: "Recepção", value: hotelsCount });
    expect(
      ranking.items.some((item) => item.presence === SECTOR_PRESENCE.HEADQUARTERS),
    ).toBe(true);

    const values = ranking.items.map((item) => item.value);
    expect(values).toEqual([...values].sort((a, b) => b - a));
  });

  it("respeita o limite quando pedido", async () => {
    const ranking = await getSectorPresenceRanking({ limit: 3 });

    expect(ranking.items.map((item) => item.name)).toEqual([
      "Recepção",
      "Governança",
      "Copa",
    ]);
  });

  it("conta colaboradores quando pedido", async () => {
    const ranking = await getSectorPresenceRanking({
      metric: SECTOR_PRESENCE_METRICS.COLLABORATORS,
      limit: 3,
    });

    expect(ranking.metric).toBe(SECTOR_PRESENCE_METRICS.COLLABORATORS);
    expect(ranking.items.map((item) => item.name)).toEqual([
      "Recepção",
      "Copa",
      "Governança",
    ]);
  });

  it("deixa os setores inativos de fora", async () => {
    const ranking = await getSectorPresenceRanking({ limit: 100 });
    const inactive = MOCK_SECTORS.filter((sector) => sector.status !== "active");

    expect(inactive.length).toBeGreaterThan(0);
    inactive.forEach((sector) => {
      expect(ranking.items.some((item) => item.id === sector.id)).toBe(false);
    });
  });

  it("cai em propriedades quando a métrica é desconhecida", async () => {
    const ranking = await getSectorPresenceRanking({ metric: "outra" });

    expect(ranking.metric).toBe(SECTOR_PRESENCE_METRICS.PROPERTIES);
  });
});

describe("exportSectorsReport", () => {
  it("exporta todos os setores filtrados, sem paginar", async () => {
    const report = await exportSectorsReport();
    const lines = report.content.split("\n");

    expect(report.fileName).toMatch(/^relatorio-setores-\d{4}-\d{2}-\d{2}\.csv$/);
    expect(report.totalItems).toBe(MOCK_SECTORS.length);
    expect(lines).toHaveLength(MOCK_SECTORS.length + 1);
    expect(lines[0]).toBe(
      "Setor;Tipo;Presente em;Propriedades;Colaboradores;Status",
    );
  });

  it("respeita a busca e os filtros da tela", async () => {
    const report = await exportSectorsReport({ search: "financeiro" });

    expect(report.totalItems).toBe(1);
    expect(report.content).toContain("Financeiro;administrative;headquarters");
  });
});
