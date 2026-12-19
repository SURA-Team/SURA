// Pop-up de conflito de edição (PROP 04.6; seção 4.3 da especificação de UX/UI).
const {
  changesDialog,
  conflictDialog,
  discardChangesDialog,
  forbiddenDialog,
  INACTIVATION_CONFLICT_DIALOG,
  inactivationBlockedDialog,
  inactivationConfirmDialog,
  inactivationUnavailableDialog,
  inactivatedDialog,
  propertyEditConflictDialog,
  propertyEditDiscardChangesDialog,
  removePhotoDialog,
} = require("../property-dialogs");

describe("conflito de edição", () => {
  it("\"Ver alterações\" troca o pop-up em vez de fechá-lo", () => {
    const onShowChanges = jest.fn();
    const dialog = conflictDialog({ onShowChanges });

    expect(dialog.primaryAction).toMatchObject({
      label: "Ver alterações",
      onPress: onShowChanges,
      closeOnPress: false,
    });
    expect(dialog.secondaryAction.label).toBe("Recarregar versão atual");
  });

  it("sem escolhas, como na inativação, só informa e fecha com \"Entendi\"", () => {
    const dialog = changesDialog([
      { field: "name", label: "Nome", before: "Sede", after: "Sede Curitiba" },
    ]);

    expect(dialog.description).toBe(
      "Campos alterados pela outra pessoa:\nNome: Sede → Sede Curitiba",
    );
    expect(dialog.primaryAction.label).toBe("Entendi");
    expect(dialog.secondaryAction).toBeUndefined();
  });

  it("sem campo editável alterado, só avisa que a tela está atualizada", () => {
    expect(changesDialog([]).description).toBe(
      "A tela já mostra a versão atual da propriedade.",
    );
  });
});

// SPEC-005, história 3; frames PROP 05.20 a 05.28.
describe("inativação", () => {
  it("com convites, a confirmação do PROP 10.01 diz quantos serão cancelados, sem avisar quem convidou (cenário 4.1)", () => {
    const onConfirm = jest.fn();
    const dialog = inactivationConfirmDialog("Sede Curitiba", onConfirm, {
      pendingInvitationsCount: 3,
    });

    expect(dialog.title).toBe("Inativar Sede Curitiba?");
    expect(dialog.description).toBe(
      "A propriedade sai das listas e não recebe novas pessoas nem setores.",
    );
    expect(dialog.sections).toEqual([
      {
        rows: [
          { icon: "user-plus-phosphor", iconColor: "#7A4A00", text: "3 convites pendentes serão cancelados." },
          { icon: "clock-outline", text: "Histórico mantido · dá para reativar depois." },
        ],
      },
    ]);
    expect(JSON.stringify(dialog)).not.toMatch(/avisad/i);
    expect(dialog.primaryAction).toMatchObject({
      label: "Sim, inativar propriedade",
      loadingLabel: "Inativando…",
      onPress: onConfirm,
      closeOnPress: false,
    });
    expect(dialog.secondaryAction.label).toBe("Manter ativa");
  });

  it("com um convite, usa o singular", () => {
    const dialog = inactivationConfirmDialog("Sede", jest.fn(), { pendingInvitationsCount: 1 });

    expect(dialog.sections[0].rows[0].text).toBe("1 convite pendente será cancelado.");
  });

  it.each([[0], [undefined], [null]])(
    "sem convites (%s), a linha dos convites não aparece (PROP 10.02)",
    (pendingInvitationsCount) => {
      const dialog = inactivationConfirmDialog("Sede", jest.fn(), { pendingInvitationsCount });

      expect(dialog.sections[0].rows).toEqual([
        { icon: "clock-outline", text: "Histórico mantido · dá para reativar depois." },
      ]);
    },
  );

  it("o bloqueio do PROP 10.03 separa o que impede do que seria cancelado (cenário 4.2)", () => {
    const onShowCollaborators = jest.fn();
    const dialog = inactivationBlockedDialog(
      "Sede Curitiba",
      { linkedUsersCount: 120, effects: { pendingInvitationsCount: 3 } },
      { onShowCollaborators },
    );

    expect(dialog.title).toBe("Não é possível inativar");
    expect(dialog.description).toBe(
      "A Sede Curitiba ainda tem pessoas ativas. Transfira ou inative essas pessoas antes.",
    );
    expect(dialog.sections).toMatchObject([
      { title: "O que impede", rows: [{ icon: "users-phosphor", text: "120 pessoas ativas" }] },
      {
        title: "Ao inativar, também",
        rows: [{ icon: "user-plus-phosphor", text: "3 convites pendentes seriam cancelados. Eles não impedem." }],
      },
    ]);
    expect(dialog.primaryAction).toMatchObject({
      label: "Ver colaboradores",
      onPress: onShowCollaborators,
    });
    expect(dialog.secondaryAction.label).toBe("Entendi");
  });

  it("o bloqueio, com uma pessoa e um convite, usa o singular; sem convites, não mostra a segunda caixa", () => {
    const withOne = inactivationBlockedDialog("Sede", {
      linkedUsersCount: 1,
      effects: { pendingInvitationsCount: 1 },
    });
    const withoutInvitations = inactivationBlockedDialog("Sede", {
      linkedUsersCount: 2,
      effects: { pendingInvitationsCount: 0 },
    });

    expect(withOne.sections[0].rows[0].text).toBe("1 pessoa ativa");
    expect(withOne.sections[1].rows[0].text).toBe("1 convite pendente seria cancelado. Ele não impede.");
    expect(withoutInvitations.sections[1].rows).toEqual([]);
  });

  it("o bloqueio não cita convites como impedimento nem promete aviso a quem convidou (cenário 4.5; DEC-060)", () => {
    const dialog = inactivationBlockedDialog("Sede", {
      linkedUsersCount: 2,
      effects: { pendingInvitationsCount: 4 },
    });
    const impedes = JSON.stringify(dialog.sections[0]);

    expect(impedes).not.toMatch(/convite/i);
    expect(JSON.stringify(dialog)).not.toMatch(/avisad/i);
  });

  it("a conclusão do PROP 05.24 não traz o número de convites (cenário 6; DEC-061 q1)", () => {
    expect(inactivatedDialog("Hotel Praia Grande").description).toBe(
      "Hotel Praia Grande foi inativada e não aparece mais nas listas de propriedades ativas.",
    );
  });

  it("o conflito da inativação é o PROP 05.26 (cenário 8)", () => {
    expect(INACTIVATION_CONFLICT_DIALOG).toMatchObject({
      title: "A propriedade mudou",
      description:
        "Outra pessoa alterou esta propriedade depois que você abriu a tela. Nada foi inativado.",
      primaryAction: { label: "Carregar a versão mais nova" },
      secondaryAction: { label: "Cancelar" },
    });
  });

  it("sem resposta do serviço, o PROP 10.05 diz que nada mudou e oferece tentar de novo (cenário 4.8)", () => {
    const onRetry = jest.fn();
    expect(inactivationUnavailableDialog(onRetry)).toMatchObject({
      title: "Não foi possível inativar agora",
      description: "O sistema não respondeu. Nada foi alterado e nenhum convite foi cancelado.",
      primaryAction: { label: "Tentar novamente", onPress: onRetry, closeOnPress: false },
      secondaryAction: { label: "Fechar" },
    });
  });

  it("sem permissão, o PROP 05.27 (cenário 7)", () => {
    expect(forbiddenDialog("inativar")).toMatchObject({
      title: "Sem permissão para esta ação",
      description:
        "Você não tem permissão para inativar propriedades. Fale com o administrador do SURA.",
      primaryAction: { label: "Entendi" },
    });
  });
});

// SPEC-005, história 4, cenário 5; PROP 05.39.
describe("conflito da edição da propriedade", () => {
  it("\"Ver alterações\" e \"Carregar a versão mais nova\"", () => {
    const onShowChanges = jest.fn();
    const onLoadLatest = jest.fn();
    const dialog = propertyEditConflictDialog({ onShowChanges, onLoadLatest });

    expect(dialog.title).toBe("Outra pessoa salvou antes de você");
    expect(dialog.description).toBe(
      "Outra pessoa mudou esta propriedade enquanto você editava. Suas mudanças ainda não foram salvas.",
    );
    expect(dialog.primaryAction).toMatchObject({ label: "Ver alterações", onPress: onShowChanges });
    expect(dialog.secondaryAction).toMatchObject({
      label: "Carregar a versão mais nova",
      onPress: onLoadLatest,
    });
  });
});

// PROP 04.7 e 04.8 com os botões do frame da página REVIEW TELAS (DEC-049, q1).
describe("remover foto e descartar na edição", () => {
  it("remover foto usa \"Sim, remover foto\" e \"Manter foto\"", () => {
    const onRemove = jest.fn();
    const dialog = removePhotoDialog(onRemove);

    expect(dialog.title).toBe("Remover foto?");
    expect(dialog.primaryAction).toMatchObject({ label: "Sim, remover foto", onPress: onRemove });
    expect(dialog.secondaryAction.label).toBe("Manter foto");
  });

  it("descartar na edição da propriedade usa \"Sim, descartar\" e o compartilhado não muda", () => {
    const onDiscard = jest.fn();

    expect(propertyEditDiscardChangesDialog(onDiscard)).toMatchObject({
      title: "Descartar alterações?",
      primaryAction: { label: "Sim, descartar", onPress: onDiscard },
      secondaryAction: { label: "Continuar editando" },
    });
    expect(discardChangesDialog(onDiscard).primaryAction.label).toBe("Descartar");
  });
});
