const {
  buildMoveTargetOptions,
  canInactivateProperty,
  countLinkedUsers,
  describeLinkedUsers,
  filterLinkedUsers,
  getInactivationErrorMessage,
  getUnlinkUsersErrorMessage,
  matchesConfirmationName,
} = require("../property-inactivation");
const {
  PROPERTY_STATUS,
} = require("@/services/properties/properties-service");

describe("matchesConfirmationName", () => {
  it("confirma com o nome exato", () => {
    expect(matchesConfirmationName("Sede Curitiba", "Sede Curitiba")).toBe(true);
  });

  it("ignora espaços nas pontas", () => {
    expect(matchesConfirmationName("  Sede Curitiba ", "Sede Curitiba")).toBe(
      true,
    );
  });

  it.each([
    ["caixa diferente", "sede curitiba", "Sede Curitiba"],
    ["sem acento", "Rede Andrade Belem", "Rede Andrade Belém"],
    ["só o começo", "Sede", "Sede Curitiba"],
    ["vazio", "", "Sede Curitiba"],
  ])("não confirma com %s", (_label, typed, name) => {
    expect(matchesConfirmationName(typed, name)).toBe(false);
  });

  it("não confirma quando a propriedade não tem nome", () => {
    expect(matchesConfirmationName("", "")).toBe(false);
    expect(matchesConfirmationName("", undefined)).toBe(false);
  });
});

describe("canInactivateProperty", () => {
  it.each([PROPERTY_STATUS.ACTIVE, PROPERTY_STATUS.IMPLEMENTATION])(
    "oferece para uma propriedade %s",
    (status) => {
      expect(canInactivateProperty({ status })).toBe(true);
    },
  );

  it("não oferece para quem já está inativa", () => {
    expect(canInactivateProperty({ status: PROPERTY_STATUS.INACTIVE })).toBe(
      false,
    );
  });

  it("não oferece sem propriedade", () => {
    expect(canInactivateProperty(null)).toBe(false);
  });
});

describe("countLinkedUsers", () => {
  it.each([
    [{ collaboratorsCount: 12 }, 12],
    [{ collaboratorsCount: 0 }, 0],
    [{}, 0],
    [null, 0],
    [{ collaboratorsCount: -3 }, 0],
  ])("conta %j como %i", (property, expected) => {
    expect(countLinkedUsers(property)).toBe(expected);
  });
});

describe("describeLinkedUsers", () => {
  it("usa o singular para um", () => {
    expect(describeLinkedUsers(1)).toBe("1 usuário vinculado");
  });

  it("usa o plural para os demais", () => {
    expect(describeLinkedUsers(12)).toBe("12 usuários vinculados");
  });
});

describe("filterLinkedUsers", () => {
  const USERS = [
    { id: "1", name: "João Pereira", email: "joao.pereira@x.com", sector: "Recepção" },
    { id: "2", name: "Ana Lacerda", email: "ana.lacerda@x.com", sector: "Governança" },
  ];

  it("devolve todos sem busca", () => {
    expect(filterLinkedUsers(USERS, "  ")).toBe(USERS);
  });

  it.each([
    ["nome sem acento", "joao", "1"],
    ["e-mail", "lacerda@", "2"],
    ["setor", "recepcao", "1"],
  ])("encontra pelo %s", (_label, query, expectedId) => {
    expect(filterLinkedUsers(USERS, query).map((user) => user.id)).toEqual([
      expectedId,
    ]);
  });
});

describe("buildMoveTargetOptions", () => {
  it("tira a própria propriedade e as inativas, em ordem alfabética", () => {
    const options = buildMoveTargetOptions(
      [
        { id: "a", name: "Sede Recife", status: PROPERTY_STATUS.ACTIVE },
        { id: "b", name: "Rede Andrade Belém", status: PROPERTY_STATUS.IMPLEMENTATION },
        { id: "c", name: "Rede Andrade Araras", status: PROPERTY_STATUS.INACTIVE },
        { id: "d", name: "Sede Curitiba", status: PROPERTY_STATUS.ACTIVE },
      ],
      "d",
    );

    expect(options).toEqual([
      { label: "Rede Andrade Belém", value: "b" },
      { label: "Sede Recife", value: "a" },
    ]);
  });
});

describe("getUnlinkUsersErrorMessage", () => {
  it("repassa a mensagem de validação do serviço", () => {
    expect(
      getUnlinkUsersErrorMessage({
        code: "VALIDATION_ERROR",
        message: "Selecione ao menos um usuário.",
      }),
    ).toBe("Selecione ao menos um usuário.");
  });

  it("explica o destino inativo", () => {
    expect(
      getUnlinkUsersErrorMessage({ code: "TARGET_PROPERTY_INACTIVE" }),
    ).toMatch(/inativa/);
  });
});

describe("getInactivationErrorMessage", () => {
  it("explica a falta de permissão", () => {
    expect(
      getInactivationErrorMessage({ code: "PROPERTY_INACTIVATE_FORBIDDEN" }),
    ).toMatch(/permissão/);
  });

  it("cai numa mensagem genérica para o que não conhece", () => {
    expect(getInactivationErrorMessage(new Error("boom"))).toMatch(
      /Tente novamente/,
    );
  });
});
