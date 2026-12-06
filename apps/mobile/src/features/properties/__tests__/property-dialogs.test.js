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

  it("lista os campos alterados", () => {
    expect(changesDialog(["Nome", "Telefone"]).description).toBe(
      "Campos alterados pela outra pessoa: Nome, Telefone. A tela já mostra a versão atual.",
    );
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
