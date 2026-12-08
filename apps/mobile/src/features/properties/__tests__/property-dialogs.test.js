// Pop-up de conflito de edição (PROP 04.6; seção 4.3 da especificação de UX/UI).
const {
  changesDialog,
  conflictDialog,
  discardChangesDialog,
  inactivationBlockedDialog,
  inactivationConfirmDialog,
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

// SPEC-005, história 3; seção 4.4 das Mensagens de Estrutura Organizacional.
describe("inativação", () => {
  it("pede a confirmação do PROP 03.1 com o texto do frame (cenário 4; DEC-049, q1)", () => {
    const onConfirm = jest.fn();
    const dialog = inactivationConfirmDialog("Hotel Praia Grande", onConfirm, {
      collaboratorsCount: 0,
    });

    expect(dialog.title).toBe("Inativar Hotel Praia Grande?");
    expect(dialog.description).toBe("Ela deixa de aparecer nas listas e não recebe novos vínculos.");
    expect(dialog.impacts).toEqual([
      "Nenhum colaborador ativo vinculado",
      "Histórico mantido · dá para reativar depois",
    ]);
    expect(dialog.primaryAction).toMatchObject({
      label: "Sim, inativar",
      onPress: onConfirm,
      closeOnPress: false,
    });
    expect(dialog.secondaryAction.label).toBe("Manter ativa");
  });

  it.each([[3], [undefined]])(
    "sem contagem zero (%s), não afirma que não há colaboradores ativos",
    (collaboratorsCount) => {
      const dialog = inactivationConfirmDialog("Hotel", jest.fn(), { collaboratorsCount });

      expect(dialog.impacts).toEqual(["Histórico mantido · dá para reativar depois"]);
    },
  );

  it("o bloqueio oferece \"Ver colaboradores\" e \"Entendi\" (cenário 5; DOC-066, a13)", () => {
    const onShowCollaborators = jest.fn();
    const dialog = inactivationBlockedDialog("Descrição", { onShowCollaborators });

    expect(dialog.title).toBe("Não é possível inativar");
    expect(dialog.description).toBe("Descrição");
    expect(dialog.primaryAction).toMatchObject({
      label: "Ver colaboradores",
      onPress: onShowCollaborators,
    });
    expect(dialog.secondaryAction.label).toBe("Entendi");
  });
});

// SPEC-005, história 4, cenário 9; seção 2 das regras do aplicativo (D10).
describe("\"Ver alterações\" com as duas escolhas", () => {
  it("lista o valor anterior e o novo e oferece revisar e descartar", () => {
    const onReview = jest.fn();
    const onDiscard = jest.fn();
    const dialog = changesDialog(
      [
        { field: "phone", label: "Telefone", before: "(41) 99999-0001", after: "(41) 98888-0002" },
        { field: "photoFileId", label: "Foto", summary: "Foto alterada" },
      ],
      { onReview, onDiscard },
    );

    expect(dialog.title).toBe("Ver alterações");
    expect(dialog.description).toBe(
      "Campos alterados pela outra pessoa:\n" +
        "Telefone: (41) 99999-0001 → (41) 98888-0002\n" +
        "Foto alterada",
    );
    expect(dialog.primaryAction).toMatchObject({
      label: "Revisar sobre a versão atual",
      onPress: onReview,
    });
    expect(dialog.secondaryAction).toMatchObject({
      label: "Descartar minhas alterações",
      onPress: onDiscard,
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
