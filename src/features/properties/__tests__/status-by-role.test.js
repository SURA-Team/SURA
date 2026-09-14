const {
  filterStatusOptionsForRoles,
  toPropertyFormValues,
} = require("../property-form-model");
const { ROLES } = require("@/services/permissions/permissions-service");
const {
  PROPERTY_STATUS,
} = require("@/services/properties/properties-service");
const {
  MOCK_PROPERTIES,
} = require("@/services/mocks/fixtures/properties-fixtures");

const ALL_STATUSES = Object.freeze([
  Object.freeze({ label: "Ativa", value: PROPERTY_STATUS.ACTIVE }),
  Object.freeze({ label: "Em implantação", value: PROPERTY_STATUS.IMPLEMENTATION }),
  Object.freeze({ label: "Inativa", value: PROPERTY_STATUS.INACTIVE }),
]);

const valuesOf = (options) => options.map((option) => option.value);

describe("filterStatusOptionsForRoles", () => {
  it("mostra Inativa para administrador", () => {
    const options = filterStatusOptionsForRoles(ALL_STATUSES, [ROLES.ADMIN]);

    expect(valuesOf(options)).toContain(PROPERTY_STATUS.INACTIVE);
    expect(options).toHaveLength(3);
  });

  it("esconde Inativa do RH, que cadastra mas não desativa", () => {
    const options = filterStatusOptionsForRoles(ALL_STATUSES, [ROLES.HR]);

    expect(valuesOf(options)).toEqual([
      PROPERTY_STATUS.ACTIVE,
      PROPERTY_STATUS.IMPLEMENTATION,
    ]);
  });

  // Na edição o que restringe é a transição, não o status final.
  describe("com um status já gravado", () => {
    it("mantém Inativa para o RH quando a propriedade já está inativa", () => {
      const options = filterStatusOptionsForRoles(
        ALL_STATUSES,
        [ROLES.HR],
        PROPERTY_STATUS.INACTIVE,
      );

      expect(valuesOf(options)).toContain(PROPERTY_STATUS.INACTIVE);
      expect(options).toHaveLength(3);
    });

    it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
      "esconde Inativa do RH quando a propriedade está %s",
      (currentStatus) => {
        const options = filterStatusOptionsForRoles(
          ALL_STATUSES,
          [ROLES.HR],
          currentStatus,
        );

        expect(valuesOf(options)).not.toContain(PROPERTY_STATUS.INACTIVE);
      },
    );

    it("não muda nada para o administrador, que escolhe qualquer status", () => {
      const options = filterStatusOptionsForRoles(
        ALL_STATUSES,
        [ROLES.ADMIN],
        PROPERTY_STATUS.ACTIVE,
      );

      expect(options).toHaveLength(3);
    });

    // Um seletor cujo valor não está entre as opções abre vazio, e o usuário
    // teria de trocar o status para poder salvar qualquer outra correção.
    it("sempre oferece ao RH o status atual de cada propriedade do dataset", () => {
      MOCK_PROPERTIES.forEach((property) => {
        const { status } = toPropertyFormValues(property);
        const options = filterStatusOptionsForRoles(
          ALL_STATUSES,
          [ROLES.HR],
          status,
        );

        expect(valuesOf(options)).toContain(status);
      });
    });

    it("continua escondendo Inativa no cadastro, onde não há status anterior", () => {
      const options = filterStatusOptionsForRoles(
        ALL_STATUSES,
        [ROLES.HR],
        undefined,
      );

      expect(valuesOf(options)).not.toContain(PROPERTY_STATUS.INACTIVE);
    });
  });

  it("basta conter admin entre vários papéis", () => {
    const options = filterStatusOptionsForRoles(ALL_STATUSES, [
      ROLES.HR,
      ROLES.ADMIN,
    ]);

    expect(valuesOf(options)).toContain(PROPERTY_STATUS.INACTIVE);
  });

  it.each([
    ["ausentes", undefined],
    ["nulos", null],
    ["lista vazia", []],
    ["formato inválido", "admin"],
    ["objeto", { admin: true }],
  ])("trata papéis %s como não administrador", (_label, roles) => {
    const options = filterStatusOptionsForRoles(ALL_STATUSES, roles);

    expect(valuesOf(options)).not.toContain(PROPERTY_STATUS.INACTIVE);
  });

  it("não altera a lista congelada recebida do serviço", () => {
    const options = filterStatusOptionsForRoles(ALL_STATUSES, [ROLES.ADMIN]);

    expect(options).not.toBe(ALL_STATUSES);
    expect(ALL_STATUSES).toHaveLength(3);
    expect(valuesOf(ALL_STATUSES)).toContain(PROPERTY_STATUS.INACTIVE);
  });

  it("aceita lista ausente sem quebrar", () => {
    expect(filterStatusOptionsForRoles(undefined, [ROLES.ADMIN])).toEqual([]);
  });
});
