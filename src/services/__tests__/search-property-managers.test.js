process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  MANAGER_SEARCH_DEFAULT_LIMIT,
  searchPropertyManagers,
} = require("../properties/properties-service");
const {
  MOCK_PROPERTY_MANAGERS,
} = require("../mocks/fixtures/property-form-fixtures");

const namesOf = (results) => results.map((manager) => manager.name);

describe("searchPropertyManagers", () => {
  it("devolve identificador, nome e o contato cadastrado", async () => {
    const [manager] = await searchPropertyManagers({ query: "Ana Prado" });

    expect(manager).toEqual({
      id: expect.any(String),
      name: "Ana Prado",
      phone: expect.stringMatching(/^\d{10,11}$/),
      email: expect.stringContaining("@"),
    });
  });

  it("não entrega a mesma referência da fixture", async () => {
    const [manager] = await searchPropertyManagers({ query: "Ana Prado" });

    expect(manager).not.toBe(MOCK_PROPERTY_MANAGERS[0]);
    manager.name = "alterado";

    const [again] = await searchPropertyManagers({ query: "Ana Prado" });
    expect(again.name).toBe("Ana Prado");
  });

  describe("normalização", () => {
    it("ignora a caixa", async () => {
      expect(namesOf(await searchPropertyManagers({ query: "ANA" }))).toContain(
        "Ana Prado",
      );
    });

    it("ignora acentos no texto buscado", async () => {
      const results = await searchPropertyManagers({ query: "joao" });

      expect(namesOf(results)).toContain("João Mendonça");
    });

    it("ignora acentos no nome cadastrado", async () => {
      const results = await searchPropertyManagers({ query: "mendonca" });

      expect(namesOf(results)).toContain("João Mendonça");
    });

    it("ignora espaços ao redor", async () => {
      const results = await searchPropertyManagers({ query: "   helena  " });

      expect(namesOf(results)).toContain("Helena Vasques");
    });
  });

  describe("busca parcial", () => {
    it("encontra por pedaço do começo do nome", async () => {
      expect(namesOf(await searchPropertyManagers({ query: "car" }))).toEqual(
        expect.arrayContaining(["Carla Meneses", "Inês Carvalho"]),
      );
    });

    it("encontra por pedaço do meio", async () => {
      const results = await searchPropertyManagers({ query: "vinicius" });

      expect(namesOf(results)).toEqual(["Marcos Vinícius Alencar"]);
    });

    it("devolve lista vazia quando nada casa", async () => {
      await expect(
        searchPropertyManagers({ query: "zzzz-inexistente" }),
      ).resolves.toEqual([]);
    });
  });

  describe("limite de resultados", () => {
    it("aplica o limite padrão", async () => {
      const results = await searchPropertyManagers({ query: "a" });

      expect(results).toHaveLength(MANAGER_SEARCH_DEFAULT_LIMIT);
    });

    it("respeita o limite informado", async () => {
      const results = await searchPropertyManagers({ query: "a", limit: 3 });

      expect(results).toHaveLength(3);
    });

    it("nunca expõe a fixture inteira sem texto", async () => {
      const results = await searchPropertyManagers();

      expect(results.length).toBe(MANAGER_SEARCH_DEFAULT_LIMIT);
      expect(results.length).toBeLessThan(MOCK_PROPERTY_MANAGERS.length);
    });

    it("trata limite negativo ou quebrado como nenhum resultado", async () => {
      await expect(
        searchPropertyManagers({ query: "a", limit: -5 }),
      ).resolves.toEqual([]);
      await expect(
        searchPropertyManagers({ query: "a", limit: 0 }),
      ).resolves.toEqual([]);
    });
  });
});
