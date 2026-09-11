process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  getPropertyById,
  listProperties,
} = require("../properties/properties-service");
const {
  MOCK_PROPERTIES,
  PROPERTIES_PAGE_SIZE,
} = require("../mocks/fixtures/properties-fixtures");

describe("dataset de propriedades", () => {
  it("nomeia cada propriedade pelo tipo e pela cidade", () => {
    MOCK_PROPERTIES.forEach(({ name, type }) => {
      const prefix = type === "headquarters" ? "Sede " : "Rede Andrade ";

      expect(name.startsWith(prefix)).toBe(true);
      // Sobra cidade depois do prefixo.
      expect(name.length).toBeGreaterThan(prefix.length);
    });
  });

  it("traz os dois tipos de propriedade", () => {
    const types = new Set(MOCK_PROPERTIES.map((property) => property.type));

    expect([...types].sort()).toEqual(["headquarters", "hotel"]);
  });

  it("não repete CNPJ", () => {
    const documents = MOCK_PROPERTIES.map((property) => property.document);

    expect(new Set(documents).size).toBe(documents.length);
  });

  it("cobre todas as regiões usadas pelo filtro", () => {
    const regions = new Set(MOCK_PROPERTIES.map((property) => property.region));

    expect([...regions].sort()).toEqual([
      "midwest",
      "north",
      "northeast",
      "south",
      "southeast",
    ]);
  });
});

describe("listProperties", () => {
  it("mantém o contrato consumido pela tela de propriedades", async () => {
    const response = await listProperties();

    expect(response).toEqual({
      items: expect.any(Array),
      pagination: {
        page: 1,
        pageSize: PROPERTIES_PAGE_SIZE,
        totalItems: MOCK_PROPERTIES.length,
        totalPages: Math.ceil(MOCK_PROPERTIES.length / PROPERTIES_PAGE_SIZE),
      },
    });
    expect(response.items[0]).toEqual(expect.objectContaining({
      id: expect.any(String),
      name: expect.any(String),
      document: expect.any(String),
      status: expect.any(String),
      collaboratorsCount: expect.any(Number),
      type: expect.any(String),
      region: expect.any(String),
      city: expect.any(String),
      state: expect.any(String),
      managerName: expect.any(String),
      sectors: expect.any(Array),
      history: expect.any(Array),
    }));
  });

  describe("paginação", () => {
    it("retorna páginas sem itens repetidos", async () => {
      const first = await listProperties({ page: 1 });
      const second = await listProperties({ page: 2 });

      expect(first.items).toHaveLength(PROPERTIES_PAGE_SIZE);
      expect(second.items).toHaveLength(PROPERTIES_PAGE_SIZE);
      expect(second.items.map((item) => item.id)).not.toEqual(
        first.items.map((item) => item.id),
      );
    });

    it("respeita o pageSize informado", async () => {
      const response = await listProperties({ pageSize: 10 });

      expect(response.items).toHaveLength(10);
      expect(response.pagination.pageSize).toBe(10);
    });

    it("limita a página ao intervalo válido", async () => {
      const tooHigh = await listProperties({ page: 999 });
      const tooLow = await listProperties({ page: 0 });

      expect(tooHigh.pagination.page).toBe(tooHigh.pagination.totalPages);
      expect(tooLow.pagination.page).toBe(1);
    });

    it("retorna ao menos uma página quando nada é encontrado", async () => {
      const response = await listProperties({ search: "inexistente-zzz" });

      expect(response.items).toHaveLength(0);
      expect(response.pagination.totalItems).toBe(0);
      expect(response.pagination.totalPages).toBe(1);
    });
  });

  describe("pesquisa", () => {
    it("filtra por nome ignorando acentos e maiúsculas", async () => {
      const response = await listProperties({ search: "  BRASILIA " });

      expect(response.pagination.totalItems).toBeGreaterThan(0);
      response.items.forEach((item) => {
        expect(item.name).toContain("Brasília");
      });
    });

    it("filtra por documento", async () => {
      const [expected] = MOCK_PROPERTIES;
      const response = await listProperties({ search: expected.document });

      expect(response.pagination.totalItems).toBeGreaterThan(0);
      response.items.forEach((item) => {
        expect(item.document).toBe(expected.document);
      });
    });
  });

  describe("filtros", () => {
    it("filtra por tipo", async () => {
      const response = await listProperties({
        filters: { type: "headquarters" },
      });

      expect(response.pagination.totalItems).toBeGreaterThan(0);
      response.items.forEach((item) => {
        expect(item.type).toBe("headquarters");
      });
    });

    it("filtra por região", async () => {
      const response = await listProperties({ filters: { region: "north" } });

      expect(response.pagination.totalItems).toBeGreaterThan(0);
      response.items.forEach((item) => {
        expect(item.region).toBe("north");
      });
    });

    it("combina pesquisa e filtros", async () => {
      const response = await listProperties({
        search: "rede andrade",
        filters: { type: "hotel", region: "south" },
      });

      expect(response.pagination.totalItems).toBeGreaterThan(0);
      response.items.forEach((item) => {
        expect(item.type).toBe("hotel");
        expect(item.region).toBe("south");
        expect(item.name.toLowerCase()).toContain("rede andrade");
      });
    });

    it("ignora filtros vazios, como os valores padrão da tela", async () => {
      const filtered = await listProperties({
        filters: { type: "", region: "" },
      });
      const unfiltered = await listProperties();

      expect(filtered.pagination.totalItems).toBe(
        unfiltered.pagination.totalItems,
      );
    });
  });
});

describe("getPropertyById", () => {
  it("devolve todos os dados da propriedade selecionada", async () => {
    const [expected] = MOCK_PROPERTIES;
    const property = await getPropertyById(expected.id);

    expect(property).toBe(expected);
    expect(property).toEqual(
      expect.objectContaining({
        city: expect.any(String),
        state: expect.any(String),
        addressLine: expect.any(String),
        managerName: expect.any(String),
        photoDescription: expect.any(String),
      }),
    );
  });

  it("retorna nulo para uma propriedade inexistente", async () => {
    await expect(getPropertyById("property-inexistente")).resolves.toBeNull();
  });

  it("alterna fotos por tipo e mantem propriedades sem imagem", () => {
    const byType = (type) =>
      MOCK_PROPERTIES.filter((property) => property.type === type);

    const headquarters = byType("headquarters");
    const hotels = byType("hotel");

    expect(new Set(headquarters.map(({ photoKey }) => photoKey))).toEqual(
      new Set([
        "headquarters-1",
        "headquarters-2",
        "headquarters-3",
        "headquarters-4",
        null,
      ]),
    );
    expect(new Set(hotels.map(({ photoKey }) => photoKey))).toEqual(
      new Set([
        "hotel-1",
        "hotel-2",
        "hotel-3",
        "hotel-4",
        "hotel-5",
        "hotel-6",
        null,
      ]),
    );
  });
});
