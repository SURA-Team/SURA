const {
  filterStatusOptionsForEditing,
  filterStatusOptionsForRoles,
  isReactivation,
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

describe("filterStatusOptionsForEditing", () => {
  it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
    "esconde Inativa de uma propriedade %s",
    (currentStatus) => {
      const options = filterStatusOptionsForEditing(
        ALL_STATUSES,
        currentStatus,
      );

      expect(valuesOf(options)).toEqual([
        PROPERTY_STATUS.ACTIVE,
        PROPERTY_STATUS.IMPLEMENTATION,
      ]);
    },
  );

  // O papel não entra na conta: inativar é a ação da tela de detalhes, e nem o
  // administrador desativa uma unidade pelo formulário.
  it("esconde Inativa mesmo de quem cadastra propriedades inativas", () => {
    const asAdmin = filterStatusOptionsForRoles(ALL_STATUSES, [ROLES.ADMIN]);
    const editing = filterStatusOptionsForEditing(
      ALL_STATUSES,
      PROPERTY_STATUS.ACTIVE,
    );

    expect(valuesOf(asAdmin)).toContain(PROPERTY_STATUS.INACTIVE);
    expect(valuesOf(editing)).not.toContain(PROPERTY_STATUS.INACTIVE);
  });

  it("mantém Inativa quando esse já é o status gravado", () => {
    const options = filterStatusOptionsForEditing(
      ALL_STATUSES,
      PROPERTY_STATUS.INACTIVE,
    );

    expect(valuesOf(options)).toContain(PROPERTY_STATUS.INACTIVE);
    expect(options).toHaveLength(3);
  });

  it("deixa reativar uma propriedade inativa", () => {
    const options = filterStatusOptionsForEditing(
      ALL_STATUSES,
      PROPERTY_STATUS.INACTIVE,
    );

    expect(valuesOf(options)).toContain(PROPERTY_STATUS.ACTIVE);
  });

  // Um seletor cujo valor não está entre as opções abre vazio, e o usuário
  // teria de trocar o status para poder salvar qualquer outra correção.
  it("sempre oferece o status atual de cada propriedade do dataset", () => {
    MOCK_PROPERTIES.forEach((property) => {
      const { status } = toPropertyFormValues(property);
      const options = filterStatusOptionsForEditing(ALL_STATUSES, status);

      expect(valuesOf(options)).toContain(status);
    });
  });

  it("não altera a lista congelada recebida do serviço", () => {
    const options = filterStatusOptionsForEditing(
      ALL_STATUSES,
      PROPERTY_STATUS.INACTIVE,
    );

    expect(options).not.toBe(ALL_STATUSES);
    expect(ALL_STATUSES).toHaveLength(3);
  });

  it("aceita lista ausente sem quebrar", () => {
    expect(filterStatusOptionsForEditing(undefined)).toEqual([]);
  });
});

describe("isReactivation", () => {
  it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
    "reconhece a saída da inatividade para %s",
    (nextStatus) => {
      expect(isReactivation(PROPERTY_STATUS.INACTIVE, nextStatus)).toBe(true);
    },
  );

  it("não é reativação manter a propriedade inativa", () => {
    expect(
      isReactivation(PROPERTY_STATUS.INACTIVE, PROPERTY_STATUS.INACTIVE),
    ).toBe(false);
  });

  it.each([
    [PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION],
    [PROPERTY_STATUS.IMPLEMENTATION, PROPERTY_STATUS.ACTIVE],
    [PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.ACTIVE],
  ])("não é reativação ir de %s para %s", (currentStatus, nextStatus) => {
    expect(isReactivation(currentStatus, nextStatus)).toBe(false);
  });

  // Inativar não passa pela edição, mas a pergunta aqui é outra: seja qual for
  // o destino, sair de uma propriedade que já estava no ar não é reativação.
  it("não é reativação ir para inativa", () => {
    expect(
      isReactivation(PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.INACTIVE),
    ).toBe(false);
  });

  it("não é reativação quando a propriedade ainda nem carregou", () => {
    expect(isReactivation(undefined, PROPERTY_STATUS.ACTIVE)).toBe(false);
  });
});
