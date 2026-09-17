const {
  buildMoveTargetOptions,
  canInactivateProperty,
  countLinkedUsers,
  describeLinkedUsers,
  filterLinkedUsers,
  getInactivationErrorMessage,
  getUnlinkUsersErrorMessage,
  LINKED_USERS_ORIGIN,
  linkedUsersHref,
  matchesConfirmationName,
} = require("../property-inactivation");

describe("linkedUsersHref", () => {
  it("abre sem origem pelo botão de colaboradores vinculados", () => {
    expect(linkedUsersHref("property-1")).toBe(
      "/properties/property-1/linked-users",
    );
  });

  it("marca a origem quando vem da inativação", () => {
    expect(
      linkedUsersHref("property-1", LINKED_USERS_ORIGIN.INACTIVATION),
    ).toBe("/properties/property-1/linked-users?origin=inactivation");
  });
});
const {
  PROPERTY_STATUS,
} = require("@/services/properties/properties-service");

describe("matchesConfirmationName", () => {
  it.each([
    ["igual ao cadastrado", "Sede Curitiba", "Sede Curitiba"],
    ["todo em minúsculas", "sede curitiba", "Sede Curitiba"],
    ["todo em maiúsculas", "SEDE CURITIBA", "Sede Curitiba"],
    ["com a caixa misturada", "sEdE cUrItIbA", "Sede Curitiba"],
    ["com acento em maiúscula", "REDE ANDRADE BELÉM", "Rede Andrade Belém"],
    // "é" como letra única e como "e" + acento combinante: o teclado decide.
    ["com o acento montado de outro jeito", "Rede Andrade Belém", "Rede Andrade Belém"],
    ["com espaço no fim", "sede curitiba ", "Sede Curitiba"],
    ["com espaço no início", " Sede Curitiba", "Sede Curitiba"],
    ["com espaço dobrado entre as palavras", "Sede  Curitiba", "Sede Curitiba"],
    ["com espaço sobrando no nome cadastrado", "Sede Curitiba", " Sede  Curitiba "],
  ])("confirma %s", (_label, typed, name) => {
    expect(matchesConfirmationName(typed, name)).toBe(true);
  });

  it.each([
    ["sem acento", "Rede Andrade Belem", "Rede Andrade Belém"],
    ["com letra trocada", "Sede Curitina", "Sede Curitiba"],
    ["só o começo", "Sede", "Sede Curitiba"],
    ["sem o espaço entre as palavras", "SedeCuritiba", "Sede Curitiba"],
    ["só com espaços", "   ", "Sede Curitiba"],
    ["vazio", "", "Sede Curitiba"],
  ])("não confirma %s", (_label, typed, name) => {
    expect(matchesConfirmationName(typed, name)).toBe(false);
  });

  it("não confirma quando a propriedade não tem nome", () => {
    expect(matchesConfirmationName("", "")).toBe(false);
    expect(matchesConfirmationName("", undefined)).toBe(false);
    expect(matchesConfirmationName("  ", "  ")).toBe(false);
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
    expect(describeLinkedUsers(1)).toBe("1 colaborador vinculado");
  });

  it("usa o plural para os demais", () => {
    expect(describeLinkedUsers(12)).toBe("12 colaboradores vinculados");
  });
});

describe("filterLinkedUsers", () => {
  const USERS = [
    {
      id: "1",
      name: "João Pereira",
      cpf: "123.456.789-09",
      email: "joao.pereira.12@x.com",
      sector: "Recepção",
    },
    {
      id: "2",
      name: "Ana Lacerda",
      cpf: "987.654.321-00",
      email: "ana.lacerda.45@x.com",
      sector: "Governança",
    },
  ];

  it.each([
    ["inteiro e formatado", "123.456.789-09", "1"],
    ["inteiro só com dígitos", "12345678909", "1"],
    ["pela metade, com pontuação", "987.654", "2"],
    ["pela metade, sem pontuação", "987654", "2"],
    ["com espaços em volta", "  456789 ", "1"],
  ])("encontra pelo CPF %s", (_label, query, expectedId) => {
    expect(filterLinkedUsers(USERS, query).map((user) => user.id)).toEqual([
      expectedId,
    ]);
  });

  // "45" está no e-mail da Ana e no CPF do João: sendo só dígitos, a busca é
  // de CPF, e o número do e-mail não entra.
  it("trata busca só de dígitos como CPF, e não como texto do e-mail", () => {
    expect(filterLinkedUsers(USERS, "45").map((user) => user.id)).toEqual(["1"]);
  });

  it("não encontra ninguém com um CPF que não existe", () => {
    expect(filterLinkedUsers(USERS, "000.000")).toEqual([]);
  });

  it("devolve todos sem busca", () => {
    expect(filterLinkedUsers(USERS, "  ")).toBe(USERS);
  });

  it.each([
    ["nome sem acento", "joao", "1"],
    ["e-mail", "lacerda.45@", "2"],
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
        message: "Selecione ao menos um colaborador.",
      }),
    ).toBe("Selecione ao menos um colaborador.");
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
