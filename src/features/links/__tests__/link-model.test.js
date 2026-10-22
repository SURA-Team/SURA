// Regras puras do menu Vínculos (TASK-ORG-018): permissões por tipo, textos do
// Conteúdo e Mensagens — Vínculos e montagem das permissões do perfil.
import {
  buildChoices,
  describeBlockedJobTitles,
  describeListChanges,
  describeParent,
  describeRolePermissions,
  formatSelectionCounter,
  groupPermissionsByModule,
  isSamePermissionSelection,
  isSameSelection,
  parentFieldError,
  scopeOptionsOf,
  sectorJobTitlesErrorMessage,
  toPermissionSelection,
  toRolePermissionsInput,
} from "../link-messages";
import {
  LINK_TYPES,
  canEditLinkType,
  canSeeLinkType,
  canSeeLinks,
  linkPermissionsOf,
} from "../link-permissions";

describe("permissões por tipo de vínculo (seção 6 da Matriz)", () => {
  it("mostra Vínculos com a leitura de setores ou de cargos, como o menu", () => {
    expect(canSeeLinks([])).toBe(false);
    expect(canSeeLinks(["users.users.read", "files.files.read"])).toBe(false);
    expect(canSeeLinks(["structures.sectors.read"])).toBe(true);
    expect(canSeeLinks(["structures.jobTitles.read"])).toBe(true);
    // A leitura de perfis sozinha não basta: os perfis em Vínculos são do admin.
    expect(canSeeLinks(["users.roles.read"])).toBe(false);
  });

  it("deixa as permissões de perfis só para o admin (decisão de 2026-10-22)", () => {
    const granted = [
      "structures.jobTitles.read",
      "users.roles.read",
      "users.roles.update",
      "users.jobTitleRoles.update",
    ];

    expect(linkPermissionsOf(granted, ["admin"])).toEqual(granted);
    const hr = linkPermissionsOf(granted, ["hr"]);
    expect(hr).toEqual(["structures.jobTitles.read"]);
    expect(canSeeLinkType(hr, LINK_TYPES.ROLES)).toBe(false);
    expect(canSeeLinkType(hr, LINK_TYPES.JOB_TITLES)).toBe(true);
  });

  it("separa ver de editar em cada tipo", () => {
    const readOnly = ["structures.sectors.read"];

    expect(canSeeLinkType(readOnly, LINK_TYPES.PROPERTIES)).toBe(true);
    expect(canSeeLinkType(readOnly, LINK_TYPES.SECTORS)).toBe(true);
    expect(canSeeLinkType(readOnly, LINK_TYPES.JOB_TITLES)).toBe(false);
    expect(canSeeLinkType(readOnly, LINK_TYPES.ROLES)).toBe(false);
    expect(canEditLinkType(readOnly, LINK_TYPES.PROPERTIES)).toBe(false);

    expect(
      canEditLinkType(["structures.propertyTypeSectors.update"], LINK_TYPES.PROPERTIES),
    ).toBe(true);
    expect(canEditLinkType(["structures.sectorJobTitles.update"], LINK_TYPES.SECTORS)).toBe(true);
    // Cargos: qualquer uma das duas gravações conta como "Pode editar".
    expect(canEditLinkType(["structures.jobTitles.update"], LINK_TYPES.JOB_TITLES)).toBe(true);
    expect(canEditLinkType(["users.jobTitleRoles.update"], LINK_TYPES.JOB_TITLES)).toBe(true);
    expect(canEditLinkType(["users.roles.update"], LINK_TYPES.ROLES)).toBe(true);
  });
});

describe("seleção", () => {
  it("junta os disponíveis aos já vinculados, sem repetir, por nome", () => {
    expect(
      buildChoices({
        available: [
          { id: "s-rec", name: "Recepção", status: "active" },
          { id: "s-copa", name: "Copa", status: "active" },
        ],
        current: [
          { id: "s-rec", name: "Recepção" },
          { id: "s-mkt", name: "Marketing" },
        ],
      }),
    ).toEqual([
      { id: "s-copa", name: "Copa" },
      { id: "s-mkt", name: "Marketing" },
      { id: "s-rec", name: "Recepção" },
    ]);
  });

  it("conta os selecionados e compara como conjunto", () => {
    expect(formatSelectionCounter(0, 21)).toBe("0 de 21 selecionados");
    expect(formatSelectionCounter(1, 21)).toBe("1 de 21 selecionado");
    expect(isSameSelection(["a", "b"], ["b", "a"])).toBe(true);
    expect(isSameSelection(["a"], ["a", "b"])).toBe(false);
  });

  it("diz o que a outra pessoa incluiu e retirou", () => {
    expect(
      describeListChanges(
        [{ id: "a", name: "Recepção" }, { id: "b", name: "Copa" }],
        [{ id: "a", name: "Recepção" }, { id: "c", name: "Qualidade" }],
        "Setores",
      ),
    ).toBe("Setores incluídos: Qualidade; retirados: Copa. A lista já mostra a versão mais recente.");
  });
});

describe("cargos do setor (seção 5.1 das Mensagens)", () => {
  it("nomeia o cargo bloqueado, sem a parte zerada", () => {
    expect(
      describeBlockedJobTitles({
        jobTitles: [{ id: "c", name: "Concierge", linkedUsersCount: 4, pendingInvitationsCount: 0 }],
      }),
    ).toEqual({
      title: "Não é possível retirar o cargo",
      description:
        "Concierge tem 4 ocupantes neste setor. Transfira os ocupantes e cancele os convites antes de retirar. Nenhuma alteração foi feita.",
    });
  });

  it("lista os cargos quando há vários", () => {
    const { title, description } = describeBlockedJobTitles({
      jobTitles: [
        { id: "a", name: "Recepcionista", linkedUsersCount: 1, pendingInvitationsCount: 1 },
        { id: "b", name: "Camareira", linkedUsersCount: 12, pendingInvitationsCount: 0 },
      ],
    });

    expect(title).toBe("Não é possível retirar os cargos");
    expect(description).toContain("Recepcionista: 1 ocupante e 1 convite pendente");
    expect(description).toContain("Camareira: 12 ocupantes");
  });

  it("explica o setor inativo e o cargo recusado", () => {
    expect(sectorJobTitlesErrorMessage({ code: "SECTOR_ALREADY_INACTIVE" })).toBe(
      "Este setor está inativo e não recebe cargos. Nenhuma alteração foi feita.",
    );
    expect(sectorJobTitlesErrorMessage({ status: 400, code: "VALIDATION_ERROR" })).toMatch(
      /^Um dos cargos selecionados não existe mais ou foi inativado/,
    );
    expect(sectorJobTitlesErrorMessage({ status: 503 })).toBe(
      "Não foi possível salvar os cargos do setor. Tente novamente em instantes.",
    );
  });
});

describe("cargo superior (seção 6.2 das Mensagens)", () => {
  const ids = { jobTitleId: "j1", parentJobTitleId: "j2" };

  it("dá a cada recusa a própria mensagem", () => {
    expect(parentFieldError({ code: "JOB_TITLE_HIERARCHY_CYCLE" }, ids)).toMatch(
      /^Este cargo está abaixo do cargo que você está editando/,
    );
    expect(
      parentFieldError({ code: "VALIDATION_ERROR", details: { field: "parentJobTitleId" } }, ids),
    ).toBe("Esse cargo está inativo. Escolha um cargo ativo.");
    expect(
      parentFieldError(
        { code: "VALIDATION_ERROR", details: { field: "parentJobTitleId" } },
        { jobTitleId: "j1", parentJobTitleId: "j1" },
      ),
    ).toBe("Um cargo não pode ficar acima dele mesmo. Escolha outro cargo.");
    expect(parentFieldError({ status: 503, code: "SERVICE_UNAVAILABLE" }, ids)).toBeNull();
  });

  it("descreve o cartão da lista", () => {
    expect(describeParent("Gerente Geral")).toBe("Cargo superior: Gerente Geral");
    expect(describeParent(null)).toBe("Sem cargo superior");
  });
});

describe("permissões do perfil (seção 7.1 das Mensagens)", () => {
  const catalog = [
    { code: "users.users.read", service: "users", description: "Consultar usuários.", allowedScopes: ["self", "property"] },
    { code: "auth.audit.read", service: "auth", description: "Consultar e exportar a auditoria.", allowedScopes: [] },
    { code: "structures.sectors.read", service: "structures", description: "Consultar setores.", allowedScopes: [] },
    { code: "billing.x", service: "billing", description: "Outra coisa.", allowedScopes: [] },
  ];

  it("agrupa pelo módulo, na ordem das Mensagens, sem mostrar o prefixo técnico", () => {
    expect(groupPermissionsByModule(catalog).map((group) => group.label)).toEqual([
      "Autenticação e acessos",
      "Estrutura organizacional",
      "Usuários",
      "Outros módulos",
    ]);
  });

  it("oferece só os escopos aceitos, além de \"Sem restrição\"", () => {
    expect(scopeOptionsOf(catalog[0])).toEqual([
      { label: "Sem restrição", value: "" },
      { label: "Só a própria pessoa", value: "self" },
      { label: "A propriedade da pessoa", value: "property" },
    ]);
    expect(scopeOptionsOf(catalog[1])).toEqual([{ label: "Sem restrição", value: "" }]);
  });

  it("monta a lista completa no formato do contrato, na ordem do catálogo", () => {
    const selection = toPermissionSelection([
      { code: "structures.sectors.read" },
      { code: "users.users.read", scope: "property" },
    ]);

    expect(selection).toEqual({ "structures.sectors.read": "", "users.users.read": "property" });
    expect(toRolePermissionsInput(selection, catalog)).toEqual([
      { code: "users.users.read", scope: "property" },
      { code: "structures.sectors.read" },
    ]);
    expect(isSamePermissionSelection(selection, { ...selection })).toBe(true);
    expect(isSamePermissionSelection(selection, { ...selection, "users.users.read": "" })).toBe(false);
  });

  it("descreve o cartão do perfil, com o admin à parte", () => {
    expect(describeRolePermissions({ protected: true, permissions: [] })).toBe("Todas as permissões");
    expect(describeRolePermissions({ protected: false, permissions: [{ code: "a" }] })).toBe(
      "1 permissão",
    );
  });
});
