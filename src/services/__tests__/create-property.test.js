process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  createProperty,
  getPropertyFormOptions,
  listProperties,
} = require("../properties/properties-service");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const {
  MOCK_PROPERTY_ERROR_NAME,
} = require("../mocks/fixtures/property-form-fixtures");
const { PROPERTY_STATUS } = require("../properties/property-status");
const { ROLES } = require("../permissions/roles");

const ADMIN = { roles: [ROLES.ADMIN] };
const HR = { roles: [ROLES.HR] };

// Cada teste precisa de um CNPJ inédito: o mock guarda em memória tudo o que foi
// criado durante a execução, e um documento repetido responde 409.
let documentCounter = 0;

function buildValues(overrides = {}) {
  documentCounter += 1;
  const sequence = String(documentCounter).padStart(4, "0");

  return {
    name: `Rede Andrade Teste ${sequence}`,
    type: "hotel",
    document: `99.999.999/${sequence}-99`,
    status: "active",
    zipCode: "80420-100",
    state: "PR",
    city: "Curitiba",
    addressLine: "R. Bento Viana, 1250 – Batel",
    managerId: "manager-ana-prado",
    phone: "(41) 99999-0000",
    email: "unidade@redeandrade.com.br",
    notes: "",
    photo: null,
    photoDescription: "Fachada principal",
    ...overrides,
  };
}

describe("getPropertyFormOptions", () => {
  it("entrega as listas que o formulário precisa", async () => {
    const options = await getPropertyFormOptions();

    expect(options.types.length).toBeGreaterThan(0);
    expect(options.statuses.length).toBeGreaterThan(0);
    expect(options.states).toHaveLength(27);
    // Responsáveis saíram daqui: são buscados por nome, não escolhidos numa
    // lista completa.
    expect(options.managers).toBeUndefined();
    expect(options.types[0]).toEqual({
      label: expect.any(String),
      value: expect.any(String),
    });
  });
});

describe("createProperty", () => {
  it("devolve a propriedade no mesmo formato consumido pela listagem", async () => {
    const property = await createProperty(buildValues());

    expect(property).toEqual(expect.objectContaining({
      id: expect.any(String),
      name: expect.any(String),
      document: expect.any(String),
      status: "active",
      collaboratorsCount: 0,
      type: "hotel",
      region: "south",
      city: expect.any(String),
      state: expect.any(String),
      addressLine: expect.any(String),
      managerName: expect.any(String),
      photoKey: null,
    }));
  });

  it("deriva a região a partir do estado escolhido", async () => {
    const property = await createProperty(buildValues({ state: "AM" }));

    expect(property.region).toBe("north");
  });

  it("passa a aparecer na listagem", async () => {
    const values = buildValues({ name: "Rede Andrade Recém Criada" });
    await createProperty(values);

    const response = await listProperties({ search: values.document });

    expect(response.pagination.totalItems).toBe(1);
    expect(response.items[0].name).toBe(values.name);
  });

  describe("validação", () => {
    it.each([
      ["name", { name: "   " }],
      ["type", { type: "" }],
      ["document", { document: "10.039.558/0001" }],
      ["status", { status: "inexistente" }],
      ["zipCode", { zipCode: "8042" }],
      ["state", { state: "ZZ" }],
      ["city", { city: "" }],
      ["addressLine", { addressLine: "" }],
      ["managerId", { managerId: "manager-inexistente" }],
    ])("recusa quando %s é inválido", async (field, overrides) => {
      expect.assertions(3);

      try {
        await createProperty(buildValues(overrides));
      } catch (error) {
        expect(error.status).toBe(400);
        expect(error.code).toBe("VALIDATION_ERROR");
        expect(error.details.field).toBe(field);
      }
    });

    it("recusa uma descrição de foto acima do limite", async () => {
      expect.assertions(2);

      try {
        await createProperty(
          buildValues({ photoDescription: "a".repeat(501) }),
        );
      } catch (error) {
        expect(error.code).toBe("VALIDATION_ERROR");
        expect(error.details.field).toBe("photoDescription");
      }
    });
  });

  describe("status inativa restrita a administrador", () => {
    it("deixa o administrador cadastrar uma propriedade inativa", async () => {
      const property = await createProperty(
        buildValues({ status: PROPERTY_STATUS.INACTIVE }),
        ADMIN,
      );

      expect(property.status).toBe(PROPERTY_STATUS.INACTIVE);
    });

    it("recusa inativa vinda direto do serviço sem papel de administrador", async () => {
      expect.assertions(3);

      try {
        await createProperty(
          buildValues({ status: PROPERTY_STATUS.INACTIVE }),
          HR,
        );
      } catch (error) {
        expect(error.status).toBe(403);
        expect(error.code).toBe("PROPERTY_STATUS_FORBIDDEN");
        expect(error.details.field).toBe("status");
      }
    });

    it.each([
      ["sem contexto", undefined],
      ["sem papéis", {}],
      ["papéis em formato inválido", { roles: "admin" }],
    ])("recusa inativa %s", async (_label, context) => {
      expect.assertions(1);

      try {
        await createProperty(
          buildValues({ status: PROPERTY_STATUS.INACTIVE }),
          context,
        );
      } catch (error) {
        expect(error.status).toBe(403);
      }
    });

    it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
      "deixa quem não é administrador cadastrar com status %s",
      async (status) => {
        const property = await createProperty(buildValues({ status }), HR);

        expect(property.status).toBe(status);
      },
    );

    it("reclama do campo antes de reclamar da permissão", async () => {
      expect.assertions(2);

      try {
        await createProperty(
          buildValues({ status: PROPERTY_STATUS.INACTIVE, city: "" }),
          HR,
        );
      } catch (error) {
        expect(error.status).toBe(400);
        expect(error.details.field).toBe("city");
      }
    });
  });

  describe("cenários de erro determinísticos", () => {
    it("recusa um CNPJ já cadastrado", async () => {
      expect.assertions(2);
      const [existing] = MOCK_PROPERTIES;

      try {
        await createProperty(buildValues({ document: existing.document }));
      } catch (error) {
        expect(error.status).toBe(409);
        expect(error.code).toBe("PROPERTY_ALREADY_EXISTS");
      }
    });

    it("simula erro interno para o nome reservado", async () => {
      expect.assertions(2);

      try {
        await createProperty(buildValues({ name: MOCK_PROPERTY_ERROR_NAME }));
      } catch (error) {
        expect(error.status).toBe(500);
        expect(error.code).toBe("INTERNAL_SERVER_ERROR");
      }
    });
  });
});
