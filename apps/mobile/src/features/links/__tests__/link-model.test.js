// Regras puras do menu Vínculos (TASK-ORG-018): permissões por tipo, textos do
// Conteúdo e Mensagens — Vínculos e montagem das permissões do perfil.
import {
  blockedRemovalWithCollaboratorsDialog,
  discardChangesDialog,
  typeSectorsReachDialog,
} from "../link-dialogs";
import {
  buildChoices,
  countSelectionChanges,
  describeListChanges,
  describeParent,
  describeRolePermissions,
  describeSectorTypes,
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
  canCreateJobTitle,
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

describe("lista de setores (VINC 04.1)", () => {
  it("nomeia os tipos como em Vínculos: Hotéis e Sede, no singular", () => {
    expect(describeSectorTypes(["hotel"], "Sem tipo")).toBe("Setor do tipo Hotéis");
    expect(describeSectorTypes(["headquarters"], "Sem tipo")).toBe("Setor do tipo Sede");
    expect(describeSectorTypes(["hotel", "headquarters"], "Sem tipo")).toBe(
      "Setor do tipo Hotéis e Sede",
    );
    expect(describeSectorTypes([], "Sem tipo")).toBe("Sem tipo");
  });
});

describe("cargos do setor (seção 5.1 das Mensagens)", () => {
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

// SPEC-008, D2: "Salvar alterações (N)" da barra fixa (seção 1 de
// contracts/regras-do-aplicativo.md).
describe("countSelectionChanges", () => {
  it("conta a diferença simétrica entre a lista carregada e a seleção", () => {
    expect(countSelectionChanges(["a", "b"], ["a", "c"])).toBe(2);
    expect(countSelectionChanges(["a"], ["a"])).toBe(0);
    expect(countSelectionChanges([], ["a", "b", "c"])).toBe(3);
    expect(countSelectionChanges(["a", "b", "c", "d"], [])).toBe(4);
  });

  it("volta a 0 ao marcar e desmarcar o mesmo item e ignora a ordem", () => {
    const saved = ["a", "b"];
    const marked = [...saved, "c"];
    const unmarked = marked.filter((id) => id !== "c");

    expect(countSelectionChanges(saved, marked)).toBe(1);
    expect(countSelectionChanges(saved, unmarked)).toBe(0);
    expect(countSelectionChanges(["a", "b", "c"], ["c", "a", "b"])).toBe(0);
  });
});

// SPEC-008: rótulos dos frames revisados (DEC-033 q1) e "Ver colaboradores"
// (DOC-066 b8).
describe("pop-ups das seleções", () => {
  it("pede o descarte com \"Sim, descartar\" e \"Continuar editando\" (VINC 10.1)", () => {
    const onDiscard = jest.fn();
    const dialog = discardChangesDialog(onDiscard);

    expect(dialog.title).toBe("Descartar alterações?");
    expect(dialog.primaryAction).toMatchObject({ label: "Sim, descartar", onPress: onDiscard });
    expect(dialog.secondaryAction.label).toBe("Continuar editando");
  });

  it("avisa o alcance com \"Salvar troca\" e \"Voltar\", sem a quantidade de propriedades (VINC 14)", () => {
    const onSave = jest.fn();
    const dialog = typeSectorsReachDialog("Hotéis", onSave);

    expect(dialog.title).toBe("Esta troca vale para todo o tipo");
    expect(dialog.description).toBe(
      "Os setores marcados passam a valer em todas as propriedades do tipo Hotéis. Setores desmarcados deixam de ser oferecidos nelas.",
    );
    expect(dialog.description).not.toMatch(/\d/);
    expect(dialog.primaryAction).toMatchObject({ label: "Salvar troca", onPress: onSave, closeOnPress: false });
    expect(dialog.secondaryAction.label).toBe("Voltar");
  });

  it("bloqueia a retirada com \"Ver colaboradores\" e \"Entendi\" (VINC 12.1 e 12.2)", () => {
    const onShowCollaborators = jest.fn();
    const dialog = blockedRemovalWithCollaboratorsDialog({
      title: "Não é possível remover",
      description: "x",
      onShowCollaborators,
    });

    expect(dialog).toMatchObject({
      title: "Não é possível remover",
      description: "x",
      primaryAction: { label: "Ver colaboradores", onPress: onShowCollaborators },
      secondaryAction: { label: "Entendi" },
    });
    expect(
      blockedRemovalWithCollaboratorsDialog({ title: "t", description: "d" }),
    ).toMatchObject({ primaryAction: { label: "Entendi" } });
  });
});

// SPEC-008, D13: botões de Vínculos que abrem o cadastro de cargo.
describe("canCreateJobTitle", () => {
  const FORM = ["structures.jobTitles.create", "users.roles.read", "users.jobTitleRoles.update"];

  it("exige as três permissões do cadastro de cargo", () => {
    expect(canCreateJobTitle(FORM)).toBe(true);
    expect(canCreateJobTitle(["structures.jobTitles.create"])).toBe(false);
    expect(canCreateJobTitle(["structures.jobTitles.create", "users.roles.read"])).toBe(false);
    expect(canCreateJobTitle([])).toBe(false);
  });

  it("vale para quem não é admin, com as permissões da sessão", () => {
    // `linkPermissionsOf` tira as de perfis de quem não é admin; o botão usa as
    // da sessão e aparece para o RH, que consegue concluir o cadastro.
    const session = [...FORM, "structures.jobTitles.read"];

    expect(canCreateJobTitle(linkPermissionsOf(session, ["hr"]))).toBe(false);
    expect(canCreateJobTitle(session)).toBe(true);
  });
});
