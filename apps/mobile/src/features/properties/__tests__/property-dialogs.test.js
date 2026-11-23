// Pop-up de conflito de edição (PROP 04.6; seção 4.3 da especificação de UX/UI).
const { changesDialog, conflictDialog } = require("../property-dialogs");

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
