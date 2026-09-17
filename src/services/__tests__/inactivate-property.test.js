process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const {
  createProperty,
  getPropertyById,
  inactivateLinkedUsers,
  inactivateProperty,
  listPropertyLinkedUsers,
  moveLinkedUsers,
  updateProperty,
} = require("../properties/properties-service");
const { MOCK_PROPERTIES } = require("../mocks/fixtures/properties-fixtures");
const { PROPERTY_STATUS } = require("../properties/property-status");
const { ROLES } = require("../permissions/roles");
const {
  toPropertyFormValues,
} = require("../../features/properties/property-form-model");

const ADMIN = { roles: [ROLES.ADMIN] };
const HR = { roles: [ROLES.HR] };
const MANAGER = { roles: [ROLES.MANAGER] };

let documentCounter = 0;

/** Propriedade recém-criada: nasce ativa e sem ninguém vinculado. */
async function givenAPropertyWithoutUsers(overrides = {}) {
  documentCounter += 1;
  const sequence = String(documentCounter).padStart(4, "0");

  return createProperty(
    {
      name: `Rede Andrade Inativável ${sequence}`,
      type: "hotel",
      document: `77.777.777/${sequence}-77`,
      status: PROPERTY_STATUS.ACTIVE,
      zipCode: "80420-100",
      state: "PR",
      city: "Curitiba",
      addressLine: "R. Bento Viana, 1250 – Batel",
      managerId: "manager-ana-prado",
      photo: null,
      ...overrides,
    },
    ADMIN,
  );
}

// O mock guarda na memória o que cada teste altera, então cada um retira a
// próxima propriedade das fixtures que ainda não foi usada.
let fixtureCursor = 0;

function takeFixtureProperty(predicate) {
  const property = MOCK_PROPERTIES.slice(fixtureCursor).find(predicate);

  fixtureCursor = MOCK_PROPERTIES.indexOf(property) + 1;

  return property;
}

const withUsers = (property) =>
  property.status !== PROPERTY_STATUS.INACTIVE &&
  property.collaboratorsCount > 0;

// Validação escrita à parte do fixture, de propósito: conferir o CPF com a
// mesma função que o gerou não provaria nada.
function isValidCpf(cpf) {
  const digits = cpf.replace(/\D/g, "").split("").map(Number);
  if (digits.length !== 11) return false;

  const checkDigit = (length) => {
    let sum = 0;
    for (let index = 0; index < length; index += 1) {
      sum += digits[index] * (length + 1 - index);
    }
    const rest = (sum * 10) % 11;
    return rest === 10 ? 0 : rest;
  };

  return checkDigit(9) === digits[9] && checkDigit(10) === digits[10];
}

async function captureError(promise) {
  try {
    await promise;
  } catch (error) {
    return error;
  }

  throw new Error("A operação deveria ter sido recusada.");
}

describe("listPropertyLinkedUsers", () => {
  it("devolve tantos usuários quanto a propriedade declara", async () => {
    const property = takeFixtureProperty(withUsers);

    const users = await listPropertyLinkedUsers(property.id);

    expect(users).toHaveLength(property.collaboratorsCount);
    expect(new Set(users.map((user) => user.id)).size).toBe(users.length);
  });

  it("gera CPFs formatados, válidos e sem repetição", async () => {
    const property = takeFixtureProperty(withUsers);

    const users = await listPropertyLinkedUsers(property.id, ADMIN);

    users.forEach((user) => {
      expect(user.cpf).toMatch(/^\d{3}\.\d{3}\.\d{3}-\d{2}$/);
      expect(isValidCpf(user.cpf)).toBe(true);
    });
    expect(new Set(users.map((user) => user.cpf)).size).toBe(users.length);
  });

  describe("dados pessoais", () => {
    // Só leitura: listar não altera nada, então todos os casos daqui podem
    // usar a mesma propriedade sem gastar fixtures das outras baterias.
    let property;

    beforeAll(() => {
      property = takeFixtureProperty(withUsers);
    });

    it.each([
      ["o administrador", ADMIN],
      ["o RH", HR],
    ])("entrega CPF e e-mail para %s", async (_label, context) => {
      const [first] = await listPropertyLinkedUsers(property.id, context);

      expect(first.cpf).toEqual(expect.any(String));
      expect(first.email).toEqual(expect.any(String));
    });

    // Esconder só na tela deixaria o dado trafegando; quem não pode ver nem
    // recebe os campos.
    it.each([
      ["o gerente", MANAGER],
      ["o colaborador comum", { roles: [ROLES.EMPLOYEE] }],
      ["quem vem sem contexto", undefined],
    ])("omite CPF e e-mail para %s", async (_label, context) => {
      const users = await listPropertyLinkedUsers(property.id, context);

      expect(users.length).toBeGreaterThan(0);
      users.forEach((user) => {
        expect(user).not.toHaveProperty("cpf");
        expect(user).not.toHaveProperty("email");
        expect(user).toEqual(
          expect.objectContaining({
            id: expect.any(String),
            name: expect.any(String),
            sector: expect.any(String),
          }),
        );
      });
    });
  });

  it("gera e-mails sem acento", async () => {
    const property = takeFixtureProperty(withUsers);

    const users = await listPropertyLinkedUsers(property.id, ADMIN);

    users.forEach((user) => expect(user.email).toMatch(/^[\x20-\x7e]+$/));
  });

  it("não expõe a lista interna por referência", async () => {
    const property = takeFixtureProperty(withUsers);

    const [first] = await listPropertyLinkedUsers(property.id);
    first.name = "Alterado por fora";

    const [again] = await listPropertyLinkedUsers(property.id);

    expect(again.name).not.toBe("Alterado por fora");
  });

  it("responde 404 para uma propriedade que não existe", async () => {
    const error = await captureError(
      listPropertyLinkedUsers("property-inexistente"),
    );

    expect(error.status).toBe(404);
  });
});

describe("inactivateProperty", () => {
  it.each([
    ["o administrador", ADMIN],
    ["o RH", HR],
  ])("deixa %s inativar uma propriedade sem usuários", async (_label, context) => {
    const property = await givenAPropertyWithoutUsers();

    const inactivated = await inactivateProperty(property.id, context);

    expect(inactivated.status).toBe(PROPERTY_STATUS.INACTIVE);
    expect(inactivated.history[0].description).toMatch(/inativada/i);
    await expect(getPropertyById(property.id)).resolves.toEqual(
      expect.objectContaining({ status: PROPERTY_STATUS.INACTIVE }),
    );
  });

  it("inativa também uma propriedade em implantação", async () => {
    const property = await givenAPropertyWithoutUsers({
      status: PROPERTY_STATUS.IMPLEMENTATION,
    });

    const inactivated = await inactivateProperty(property.id, ADMIN);

    expect(inactivated.status).toBe(PROPERTY_STATUS.INACTIVE);
  });

  it("recusa enquanto houver usuários vinculados, informando quantos", async () => {
    const property = takeFixtureProperty(withUsers);

    const error = await captureError(inactivateProperty(property.id, ADMIN));

    expect(error.status).toBe(409);
    expect(error.code).toBe("PROPERTY_HAS_LINKED_USERS");
    expect(error.details.linkedUsersCount).toBe(property.collaboratorsCount);
  });

  it("recusa uma propriedade que já está inativa", async () => {
    const property = await givenAPropertyWithoutUsers({
      status: PROPERTY_STATUS.INACTIVE,
    });

    const error = await captureError(inactivateProperty(property.id, ADMIN));

    expect(error.status).toBe(409);
    expect(error.code).toBe("PROPERTY_ALREADY_INACTIVE");
  });

  it.each([
    ["gerente", MANAGER],
    ["sem contexto", undefined],
    ["sem papéis", {}],
  ])("recusa a inativação vinda de %s", async (_label, context) => {
    const property = await givenAPropertyWithoutUsers();

    const error = await captureError(inactivateProperty(property.id, context));

    expect(error.status).toBe(403);
    expect(error.code).toBe("PROPERTY_INACTIVATE_FORBIDDEN");
  });

  it("responde 404 para uma propriedade que não existe", async () => {
    const error = await captureError(
      inactivateProperty("property-inexistente", ADMIN),
    );

    expect(error.status).toBe(404);
    expect(error.code).toBe("PROPERTY_NOT_FOUND");
  });

  // Depois de inativada pela ação própria, a edição continua aceitando salvar
  // a propriedade como está.
  it("continua editável depois de inativada", async () => {
    const property = await givenAPropertyWithoutUsers();
    const inactivated = await inactivateProperty(property.id, HR);

    const updated = await updateProperty(
      property.id,
      { ...toPropertyFormValues(inactivated), phone: "(41) 3333-0190" },
      HR,
    );

    expect(updated.status).toBe(PROPERTY_STATUS.INACTIVE);
  });
});

describe("inactivateLinkedUsers", () => {
  it("tira os usuários selecionados e atualiza a contagem", async () => {
    const property = takeFixtureProperty(withUsers);
    const users = await listPropertyLinkedUsers(property.id);
    const selected = users.slice(0, 2).map((user) => user.id);

    const updated = await inactivateLinkedUsers(property.id, selected, ADMIN);

    expect(updated.collaboratorsCount).toBe(users.length - 2);
    expect(updated.history[0].description).toMatch(/2 colaboradores inativados/);

    const remaining = await listPropertyLinkedUsers(property.id);
    expect(remaining.map((user) => user.id)).not.toEqual(
      expect.arrayContaining(selected),
    );
  });

  it("libera a inativação quando o último usuário sai", async () => {
    const property = takeFixtureProperty(withUsers);
    const users = await listPropertyLinkedUsers(property.id);

    await inactivateLinkedUsers(
      property.id,
      users.map((user) => user.id),
      HR,
    );

    const inactivated = await inactivateProperty(property.id, HR);

    expect(inactivated.status).toBe(PROPERTY_STATUS.INACTIVE);
    expect(inactivated.collaboratorsCount).toBe(0);
  });

  it.each([
    ["uma seleção vazia", []],
    ["um formato inválido", "user-1"],
    ["um usuário de outra propriedade", ["property-999-user-1"]],
  ])("recusa %s", async (_label, userIds) => {
    const property = takeFixtureProperty(withUsers);

    const error = await captureError(
      inactivateLinkedUsers(property.id, userIds, ADMIN),
    );

    expect(error.status).toBe(400);
    expect(error.details.field).toBe("userIds");
  });

  it("recusa a seleção inteira quando parte dela não é da propriedade", async () => {
    const property = takeFixtureProperty(withUsers);
    const [first] = await listPropertyLinkedUsers(property.id);

    await captureError(
      inactivateLinkedUsers(property.id, [first.id, "intruso"], ADMIN),
    );

    const users = await listPropertyLinkedUsers(property.id);
    expect(users).toHaveLength(property.collaboratorsCount);
  });

  it("recusa quem não pode alterar propriedades", async () => {
    const property = takeFixtureProperty(withUsers);
    const [first] = await listPropertyLinkedUsers(property.id);

    const error = await captureError(
      inactivateLinkedUsers(property.id, [first.id], MANAGER),
    );

    expect(error.status).toBe(403);
    expect(error.code).toBe("PROPERTY_USERS_UPDATE_FORBIDDEN");
  });
});

describe("moveLinkedUsers", () => {
  it("leva os usuários para o destino e atualiza as duas contagens", async () => {
    const source = takeFixtureProperty(withUsers);
    const target = takeFixtureProperty(withUsers);
    const [first, second] = await listPropertyLinkedUsers(source.id);

    const updated = await moveLinkedUsers(
      source.id,
      [first.id, second.id],
      target.id,
      ADMIN,
    );

    expect(updated.collaboratorsCount).toBe(source.collaboratorsCount - 2);
    expect(updated.history[0].description).toContain(target.name);

    const targetUsers = await listPropertyLinkedUsers(target.id);
    expect(targetUsers).toHaveLength(target.collaboratorsCount + 2);
    expect(targetUsers.map((user) => user.id)).toEqual(
      expect.arrayContaining([first.id, second.id]),
    );

    const refreshedTarget = await getPropertyById(target.id);
    expect(refreshedTarget.collaboratorsCount).toBe(targetUsers.length);
    expect(refreshedTarget.history[0].description).toContain(source.name);
  });

  it("aceita um destino sem usuários ainda", async () => {
    const source = takeFixtureProperty(withUsers);
    const target = await givenAPropertyWithoutUsers();
    const [first] = await listPropertyLinkedUsers(source.id);

    await moveLinkedUsers(source.id, [first.id], target.id, HR);

    await expect(listPropertyLinkedUsers(target.id)).resolves.toEqual([
      expect.objectContaining({ id: first.id }),
    ]);
  });

  it.each([
    ["sem destino", () => undefined],
    ["para a própria propriedade", (source) => source.id],
    ["para um destino inexistente", () => "property-inexistente"],
  ])("recusa mover %s", async (_label, targetOf) => {
    const source = takeFixtureProperty(withUsers);
    const [first] = await listPropertyLinkedUsers(source.id);

    const error = await captureError(
      moveLinkedUsers(source.id, [first.id], targetOf(source), ADMIN),
    );

    expect(error.status).toBe(400);
    expect(error.details.field).toBe("targetPropertyId");
  });

  it("recusa mover para uma propriedade inativa", async () => {
    const source = takeFixtureProperty(withUsers);
    const target = await givenAPropertyWithoutUsers({
      status: PROPERTY_STATUS.INACTIVE,
    });
    const [first] = await listPropertyLinkedUsers(source.id);

    const error = await captureError(
      moveLinkedUsers(source.id, [first.id], target.id, ADMIN),
    );

    expect(error.status).toBe(409);
    expect(error.code).toBe("TARGET_PROPERTY_INACTIVE");
    await expect(listPropertyLinkedUsers(source.id)).resolves.toHaveLength(
      source.collaboratorsCount,
    );
  });
});
