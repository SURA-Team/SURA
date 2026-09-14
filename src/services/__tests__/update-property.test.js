process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  createProperty,
  getPropertyById,
  listProperties,
  updateProperty,
} = require("../properties/properties-service");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const {
  MOCK_PROPERTY_ERROR_NAME,
} = require("../mocks/fixtures/property-form-fixtures");
const { PROPERTY_STATUS } = require("../properties/property-status");
const { ROLES } = require("../permissions/roles");
const {
  toPropertyFormValues,
} = require("../../features/properties/property-form-model");

const ADMIN = { roles: [ROLES.ADMIN] };
const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

// Assim como no cadastro, cada teste precisa de um CNPJ inédito: o mock guarda
// em memória o que foi escrito durante a execução, e documento repetido é 409.
let documentCounter = 0;

function buildValues(overrides = {}) {
  documentCounter += 1;
  const sequence = String(documentCounter).padStart(4, "0");

  return {
    name: `Rede Andrade Editada ${sequence}`,
    type: "hotel",
    document: `88.888.888/${sequence}-88`,
    status: "active",
    zipCode: "80420-100",
    state: "PR",
    city: "Curitiba",
    addressLine: "R. Bento Viana, 1250 – Batel",
    managerId: "manager-ana-prado",
    phone: "(41) 99999-0000",
    email: "unidade@redeandrade.com.br",
    notes: "",
    photo: { isCurrent: true },
    photoDescription: "Fachada principal",
    ...overrides,
  };
}

/** Uma propriedade recém-criada, para editar sem afetar as outras baterias. */
async function givenAProperty(overrides) {
  return createProperty(buildValues(overrides), ADMIN);
}

// O mock guarda a edição na memória da execução, então uma propriedade das
// fixtures só pode ser usada uma vez: depois de editada, ela já não é mais o que
// a fixture descreve. Cada teste retira a próxima ainda intocada.
let fixtureCursor = 0;

function takeFixtureProperty(predicate = () => true) {
  const property = MOCK_PROPERTIES.slice(fixtureCursor).find(predicate);

  fixtureCursor = MOCK_PROPERTIES.indexOf(property) + 1;

  return property;
}

describe("updateProperty", () => {
  it("grava os campos do formulário e devolve a propriedade atualizada", async () => {
    const property = await givenAProperty();

    const updated = await updateProperty(
      property.id,
      buildValues({
        name: "Rede Andrade Renomeada",
        city: "Manaus",
        state: "AM",
        notes: "Unidade em reforma.",
      }),
      ADMIN,
    );

    expect(updated).toEqual(
      expect.objectContaining({
        id: property.id,
        name: "Rede Andrade Renomeada",
        city: "Manaus",
        stateCode: "AM",
        state: "Amazonas",
        // A região acompanha o estado escolhido, como no cadastro.
        region: "north",
        notes: "Unidade em reforma.",
      }),
    );
  });

  // O caminho mais comum da tela: abrir a edição e salvar sem mexer em nada.
  // Se o formulário e o serviço discordassem sobre o formato de algum campo,
  // seria aqui que apareceria.
  it("aceita de volta o que o formulário recebeu, sem alteração", async () => {
    const existing = takeFixtureProperty();

    const updated = await updateProperty(
      existing.id,
      toPropertyFormValues(existing),
      ADMIN,
    );

    expect(updated).toEqual(
      expect.objectContaining({
        name: existing.name,
        document: existing.document,
        status: existing.status,
        city: existing.city,
        stateCode: existing.stateCode,
        state: existing.state,
        managerId: existing.managerId,
        managerName: existing.managerName,
        phone: existing.phone,
        email: existing.email,
        photoKey: existing.photoKey,
        photoDescription: existing.photoDescription,
      }),
    );
  });

  it("preserva o que não passa pelo formulário", async () => {
    const existing = takeFixtureProperty();

    const updated = await updateProperty(
      existing.id,
      buildValues({ name: "Sede Curitiba Revisada" }),
      ADMIN,
    );

    expect(updated.collaboratorsCount).toBe(existing.collaboratorsCount);
    expect(updated.sectors).toEqual(existing.sectors);
    expect(updated.rolesCount).toBe(existing.rolesCount);
  });

  it("registra a edição no histórico, sem apagar o que já havia", async () => {
    const existing = takeFixtureProperty();

    const updated = await updateProperty(existing.id, buildValues(), ADMIN);

    expect(updated.history[0].description).toMatch(/atualizados/i);
    expect(updated.history).toHaveLength(existing.history.length + 1);
  });

  it("passa a ser o que a consulta e a listagem devolvem", async () => {
    const property = await givenAProperty();
    const values = buildValues({ name: "Rede Andrade Já Editada" });

    await updateProperty(property.id, values, ADMIN);

    await expect(getPropertyById(property.id)).resolves.toEqual(
      expect.objectContaining({ name: values.name, document: values.document }),
    );

    const response = await listProperties({ search: values.document });

    expect(response.pagination.totalItems).toBe(1);
    expect(response.items[0].name).toBe(values.name);
  });

  describe("foto", () => {
    const withAPhoto = (property) => Boolean(property.photoKey);

    it("mantém a foto atual quando ela não é tocada", async () => {
      const withPhoto = takeFixtureProperty(withAPhoto);

      const updated = await updateProperty(
        withPhoto.id,
        buildValues({ photo: { isCurrent: true } }),
        ADMIN,
      );

      expect(updated.photoKey).toBe(withPhoto.photoKey);
    });

    it("troca pela imagem escolhida", async () => {
      const withPhoto = takeFixtureProperty(withAPhoto);

      const updated = await updateProperty(
        withPhoto.id,
        buildValues({ photo: { uri: "file:///nova.jpg" } }),
        ADMIN,
      );

      expect(updated.photoUri).toBe("file:///nova.jpg");
      expect(updated.photoKey).toBeNull();
    });

    it("deixa a propriedade sem foto quando ela é removida", async () => {
      const withPhoto = takeFixtureProperty(withAPhoto);

      const updated = await updateProperty(
        withPhoto.id,
        buildValues({ photo: null }),
        ADMIN,
      );

      expect(updated.photoKey).toBeNull();
      expect(updated.photoUri).toBeNull();
    });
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
      ["photoDescription", { photoDescription: "a".repeat(501) }],
    ])("recusa quando %s é inválido", async (field, overrides) => {
      expect.assertions(3);
      const property = await givenAProperty();

      try {
        await updateProperty(property.id, buildValues(overrides), ADMIN);
      } catch (error) {
        expect(error.status).toBe(400);
        expect(error.code).toBe("VALIDATION_ERROR");
        expect(error.details.field).toBe(field);
      }
    });

    it("responde 404 para um identificador que não existe", async () => {
      expect.assertions(2);

      try {
        await updateProperty("property-inexistente", buildValues(), ADMIN);
      } catch (error) {
        expect(error.status).toBe(404);
        expect(error.code).toBe("PROPERTY_NOT_FOUND");
      }
    });
  });

  describe("autorização", () => {
    it.each([ROLES.ADMIN, ROLES.HR])("deixa %s editar", async (role) => {
      const property = await givenAProperty();

      const updated = await updateProperty(property.id, buildValues(), {
        roles: [role],
      });

      expect(updated.id).toBe(property.id);
    });

    it.each([
      ["gerente", MANAGER],
      ["sem contexto", undefined],
      ["sem papéis", {}],
      ["papéis em formato inválido", { roles: "admin" }],
    ])("recusa a edição vinda %s", async (_label, context) => {
      expect.assertions(2);
      const property = await givenAProperty();

      try {
        await updateProperty(property.id, buildValues(), context);
      } catch (error) {
        expect(error.status).toBe(403);
        expect(error.code).toBe("PROPERTY_UPDATE_FORBIDDEN");
      }
    });

    // O que é privilégio de administrador é inativar, não ter uma propriedade
    // inativa em mãos: quem já está inativa continua assim enquanto o RH
    // corrige os outros dados.
    describe("inativar", () => {
      it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
        "deixa o administrador inativar uma propriedade %s",
        async (status) => {
          const property = await givenAProperty({ status });

          const updated = await updateProperty(
            property.id,
            buildValues({ status: PROPERTY_STATUS.INACTIVE }),
            ADMIN,
          );

          expect(updated.status).toBe(PROPERTY_STATUS.INACTIVE);
        },
      );

      it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
        "recusa o RH inativando uma propriedade %s",
        async (status) => {
          expect.assertions(3);
          const property = await givenAProperty({ status });

          try {
            await updateProperty(
              property.id,
              buildValues({ status: PROPERTY_STATUS.INACTIVE }),
              HR,
            );
          } catch (error) {
            expect(error.status).toBe(403);
            expect(error.code).toBe("PROPERTY_STATUS_FORBIDDEN");
            expect(error.details.field).toBe("status");
          }
        },
      );

      it("deixa o RH editar os outros dados de uma propriedade já inativa", async () => {
        const property = await givenAProperty({
          status: PROPERTY_STATUS.INACTIVE,
        });

        const updated = await updateProperty(
          property.id,
          buildValues({
            status: PROPERTY_STATUS.INACTIVE,
            name: "Rede Andrade Desativada",
            phone: "(41) 3333-0190",
          }),
          HR,
        );

        expect(updated.status).toBe(PROPERTY_STATUS.INACTIVE);
        expect(updated.name).toBe("Rede Andrade Desativada");
        expect(updated.phone).toBe("(41) 3333-0190");
      });

      it("deixa o RH reativar uma propriedade inativa", async () => {
        const property = await givenAProperty({
          status: PROPERTY_STATUS.INACTIVE,
        });

        const updated = await updateProperty(
          property.id,
          buildValues({ status: PROPERTY_STATUS.ACTIVE }),
          HR,
        );

        expect(updated.status).toBe(PROPERTY_STATUS.ACTIVE);
      });

      it("recusa o RH inativando de volta o que ele acabou de reativar", async () => {
        expect.assertions(1);
        const property = await givenAProperty({
          status: PROPERTY_STATUS.INACTIVE,
        });

        await updateProperty(
          property.id,
          buildValues({ status: PROPERTY_STATUS.ACTIVE }),
          HR,
        );

        try {
          await updateProperty(
            property.id,
            buildValues({ status: PROPERTY_STATUS.INACTIVE }),
            HR,
          );
        } catch (error) {
          expect(error.code).toBe("PROPERTY_STATUS_FORBIDDEN");
        }
      });
    });

    it("reclama do campo antes de reclamar do status", async () => {
      expect.assertions(2);
      const property = await givenAProperty();

      try {
        await updateProperty(
          property.id,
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
    it("recusa um CNPJ que já é de outra propriedade", async () => {
      expect.assertions(3);
      const other = await givenAProperty();
      const property = await givenAProperty();

      try {
        await updateProperty(
          property.id,
          buildValues({ document: other.document }),
          ADMIN,
        );
      } catch (error) {
        expect(error.status).toBe(409);
        expect(error.code).toBe("PROPERTY_ALREADY_EXISTS");
        expect(error.details.field).toBe("document");
      }
    });

    it("aceita salvar mantendo o próprio CNPJ", async () => {
      const property = await givenAProperty();

      const updated = await updateProperty(
        property.id,
        buildValues({ document: property.document, name: "Outro nome" }),
        ADMIN,
      );

      expect(updated.document).toBe(property.document);
      expect(updated.name).toBe("Outro nome");
    });

    it("simula erro interno para o nome reservado", async () => {
      expect.assertions(2);
      const property = await givenAProperty();

      try {
        await updateProperty(
          property.id,
          buildValues({ name: MOCK_PROPERTY_ERROR_NAME }),
          ADMIN,
        );
      } catch (error) {
        expect(error.status).toBe(500);
        expect(error.code).toBe("INTERNAL_SERVER_ERROR");
      }
    });
  });
});
