// Pop-up de conflito de edição (PROP 04.6; seção 4.3 da especificação de UX/UI).
const {
  changesDialog,
  conflictDialog,
  inactivationBlockedDialog,
  inactivationConfirmDialog,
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
  it("pede a confirmação do PROP 03.1 (cenário 4)", () => {
    const onConfirm = jest.fn();
    const dialog = inactivationConfirmDialog(onConfirm);

    expect(dialog.title).toBe("Inativar propriedade?");
    expect(dialog.description).toBe(
      "Esta propriedade deixa de aparecer nas listas e não recebe novos vínculos. O histórico é mantido.",
    );
    expect(dialog.primaryAction).toMatchObject({ label: "Inativar", onPress: onConfirm });
    expect(dialog.secondaryAction.label).toBe("Cancelar");
  });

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
