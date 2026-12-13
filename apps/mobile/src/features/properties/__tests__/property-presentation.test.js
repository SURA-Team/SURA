const {
  describeInactivationBlock,
  describePropertyChanges,
  formatCollaboratorsCount,
  formatPropertyMeta,
  formatRelativeDateTime,
  getPropertyStatusPresentation,
  getPropertyTypeLabel,
} = require("../property-presentation");

describe("apresentacao da propriedade", () => {
  it.each([
    ["headquarters", "Sede"],
    ["hotel", "Hotel"],
  ])("traduz o tipo %s como no Figma", (type, label) => {
    expect(getPropertyTypeLabel(type)).toBe(label);
  });

  it("usa um rotulo seguro para tipo desconhecido", () => {
    expect(getPropertyTypeLabel("unknown")).toBe("Tipo não informado");
  });

  it("combina rotulo e cores do status", () => {
    expect(getPropertyStatusPresentation("active")).toEqual({
      label: "Ativa",
      background: expect.any(String),
      color: expect.any(String),
    });
  });

  it("cai no estado inativo quando o status e desconhecido", () => {
    expect(getPropertyStatusPresentation("unknown").label).toBe("Inativa");
  });

  it("omite a quantidade de colaboradores que nao veio (Servico de Usuarios fora)", () => {
    expect(formatCollaboratorsCount(undefined)).toBeNull();
    expect(formatCollaboratorsCount(0)).toBe("Nenhum colaborador");
    expect(formatCollaboratorsCount(1)).toBe("1 colaborador");
    expect(formatCollaboratorsCount(120)).toBe("120 colaboradores");
  });

  it("monta a linha de tipo, local e situacao", () => {
    const property = { type: "headquarters", city: "Curitiba", state: "Paraná", status: "active" };

    expect(formatPropertyMeta(property)).toBe("Sede • Curitiba, Paraná");
    expect(formatPropertyMeta(property, { withStatus: true })).toBe(
      "Sede • Curitiba, Paraná • Ativa",
    );
  });

  it("trata campo ausente e vazio como iguais e aceita a releitura que falhou", () => {
    expect(describePropertyChanges({ notes: "" }, { notes: undefined })).toEqual([]);
    expect(describePropertyChanges({ name: "A" }, null)).toEqual([]);
  });

  it("formata a data do historico de forma relativa", () => {
    const now = new Date(2026, 9, 14, 18, 0);

    expect(formatRelativeDateTime(new Date(2026, 9, 14, 14, 32).toISOString(), now)).toBe(
      "Hoje, 14:32",
    );
    expect(formatRelativeDateTime(new Date(2026, 9, 13, 16, 45).toISOString(), now)).toBe(
      "Ontem, 16:45",
    );
    expect(formatRelativeDateTime(new Date(2026, 7, 8, 9, 21).toISOString(), now)).toBe(
      "08 ago, 09:21",
    );
  });
});

// SPEC-005, história 3, cenário 5; seção 3 de
// specs/005-propriedades/contracts/regras-do-aplicativo.md e seção 4.4 das
// Mensagens de Estrutura Organizacional (D9).
// PROP 05.23; SPEC-005, D9.
describe("bloqueio da inativação", () => {
  it("separa os colaboradores e os convites, lidos de `details.effects`", () => {
    expect(
      describeInactivationBlock("Hotel Praia Grande", {
        linkedUsersCount: 12,
        effects: { pendingInvitationsCount: 3 },
      }),
    ).toEqual({
      description:
        "Hotel Praia Grande ainda tem 12 colaboradores ativos. Transfira ou inative essas pessoas antes.",
      impacts: [
        "12 colaboradores para transferir ou inativar",
        "Além disso, 3 convites pendentes serão cancelados na inativação",
      ],
    });
  });

  it("com um colaborador e um convite, usa o singular", () => {
    expect(
      describeInactivationBlock("Sede", {
        linkedUsersCount: 1,
        effects: { pendingInvitationsCount: 1 },
      }),
    ).toEqual({
      description: "Sede ainda tem 1 colaborador ativo. Transfira ou inative essa pessoa antes.",
      impacts: [
        "1 colaborador para transferir ou inativar",
        "Além disso, 1 convite pendente será cancelado na inativação",
      ],
    });
  });

  it("sem convites, não mostra o item dos convites", () => {
    expect(
      describeInactivationBlock("Sede", {
        linkedUsersCount: 2,
        effects: { pendingInvitationsCount: 0 },
      }).impacts,
    ).toEqual(["2 colaboradores para transferir ou inativar"]);
  });

  it("sem `details.effects`, mostra só os colaboradores (antes da SPEC-010)", () => {
    expect(describeInactivationBlock("Sede", { linkedUsersCount: 5 }).impacts).toEqual([
      "5 colaboradores para transferir ou inativar",
    ]);
  });

  it("não soma os convites aos colaboradores nem lê `details.pendingInvitationsCount`", () => {
    expect(
      describeInactivationBlock("Sede", { linkedUsersCount: 2, pendingInvitationsCount: 4 }),
    ).toEqual({
      description: "Sede ainda tem 2 colaboradores ativos. Transfira ou inative essas pessoas antes.",
      impacts: ["2 colaboradores para transferir ou inativar"],
    });
  });
});

// SPEC-005, história 4, cenário 9; seção 2 de
// specs/005-propriedades/contracts/regras-do-aplicativo.md (D10).
describe("\"Ver alterações\": campos com o valor anterior e o novo", () => {
  const STATES = [
    { label: "PR — Paraná", value: "PR" },
    { label: "SC — Santa Catarina", value: "SC" },
  ];

  it("telefone com a máscara da tela", () => {
    expect(
      describePropertyChanges({ phone: "41999990001" }, { phone: "41988880002" }),
    ).toEqual([
      { field: "phone", label: "Telefone de contato", before: "(41) 99999-0001", after: "(41) 98888-0002" },
    ]);
  });

  it("lista na ordem da tela, com CNPJ e CEP mascarados e o rótulo do estado", () => {
    const opened = {
      name: "Sede",
      document: "46905193000120",
      zipCode: "80420100",
      stateCode: "PR",
      city: "Curitiba",
    };
    const current = {
      name: "Sede Curitiba",
      document: "11222333000181",
      zipCode: "88010000",
      stateCode: "SC",
      city: "Florianópolis",
    };

    expect(describePropertyChanges(opened, current, { states: STATES })).toEqual([
      { field: "name", label: "Nome", before: "Sede", after: "Sede Curitiba" },
      {
        field: "document",
        label: "CNPJ",
        before: "46.905.193/0001-20",
        after: "11.222.333/0001-81",
      },
      { field: "zipCode", label: "CEP", before: "80420-100", after: "88010-000" },
      { field: "stateCode", label: "Estado", before: "PR — Paraná", after: "SC — Santa Catarina" },
      { field: "city", label: "Cidade", before: "Curitiba", after: "Florianópolis" },
    ]);
  });

  it("endereço, responsáveis e valor vazio", () => {
    const ana = { id: "m-1", name: "Ana", primary: true };
    const bruno = { id: "m-2", name: "Bruno", primary: true };

    expect(
      describePropertyChanges(
        { addressLine: "Rua A, 1", managers: [ana], email: "" },
        { addressLine: "Rua B, 2", managers: [bruno], email: "a@x.com" },
      ),
    ).toEqual([
      { field: "addressLine", label: "Endereço", before: "Rua A, 1", after: "Rua B, 2" },
      {
        field: "managers",
        label: "Responsáveis",
        before: "Ana (principal)",
        after: "Bruno (principal)",
      },
      { field: "email", label: "E-mail", before: "(vazio)", after: "a@x.com" },
    ]);
  });

  it("os responsáveis mudam pela pessoa ou pelo principal, e não pelo nome (SPEC-013)", () => {
    const managers = [
      { id: "m-1", name: "Ana", primary: true },
      { id: "m-2", name: "Bruno", primary: false },
    ];
    const swapped = [
      { id: "m-1", name: "Ana", primary: false },
      { id: "m-2", name: "Bruno", primary: true },
    ];
    const renamed = managers.map((manager) => ({ ...manager, name: `${manager.name} S.` }));

    expect(describePropertyChanges({ managers }, { managers: renamed })).toEqual([]);
    expect(describePropertyChanges({ managers }, { managers: swapped })).toEqual([
      {
        field: "managers",
        label: "Responsáveis",
        before: "Ana (principal) e Bruno",
        after: "Bruno (principal) e Ana",
      },
    ]);
  });

  it("sem o nome de um responsável, diz só que eles mudaram", () => {
    expect(
      describePropertyChanges(
        { managers: [{ id: "m-1", primary: true }] },
        { managers: [{ id: "m-2", name: "Bruno", primary: true }] },
      ),
    ).toEqual([{ field: "managers", label: "Responsáveis", summary: "Responsáveis alterados" }]);
  });

  it("foto como \"Foto alterada\", sem valores", () => {
    expect(
      describePropertyChanges({ photoFileId: "file-1" }, { photoFileId: "file-2" }),
    ).toEqual([{ field: "photoFileId", label: "Foto", summary: "Foto alterada" }]);
  });

  it("a situação fica fora da comparação, e só a versão subir não mostra campo", () => {
    expect(
      describePropertyChanges(
        { name: "Sede", status: "active" },
        { name: "Sede", status: "inactive" },
      ),
    ).toEqual([]);
  });
});

describe("linha de responsáveis (PROP 05.52; SPEC-013)", () => {
  const { describeManagersLine } = require("../property-presentation");

  it("o principal primeiro, com \"(principal)\", e \"e\" antes do último", () => {
    expect(
      describeManagersLine([
        { id: "m-2", name: "Fernanda Rocha", primary: false },
        { id: "m-1", name: "Marina Souza", primary: true },
      ]),
    ).toBe("Marina Souza (principal) e Fernanda Rocha");
    expect(
      describeManagersLine([
        { id: "m-1", name: "Ana", primary: true },
        { id: "m-2", name: "Bruno", primary: false },
        { id: "m-3", name: "Carla", primary: false },
      ]),
    ).toBe("Ana (principal), Bruno e Carla");
  });

  it("sem responsáveis, vazio", () => {
    expect(describeManagersLine([])).toBe("");
    expect(describeManagersLine(undefined)).toBe("");
  });
});
