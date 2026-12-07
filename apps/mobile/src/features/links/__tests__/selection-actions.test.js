// Barra de ação das seleções de Vínculos (SPEC-008, D2 e D3; seção 1 de
// contracts/regras-do-aplicativo.md).
const React = require("react");
const { act, create } = require("react-test-renderer");
const Button = require("@/components/ui/Button").default;
const { BUTTON_STYLES } = require("@/components/ui/Button");
const SelectionActions = require("../components/SelectionActions").default;
const { saveChangesLabel } = require("../components/SelectionActions");

let renderer;

function render(props) {
  act(() => {
    renderer = create(React.createElement(SelectionActions, { onCancel: jest.fn(), onSave: jest.fn(), ...props }));
  });
}

function button(label) {
  return renderer.root.findAllByType(Button).find((node) => node.props.label === label);
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("SelectionActions", () => {
  it("forma \"Salvar alterações (N)\" e \"Salvar alterações\" sem mudanças", () => {
    expect(saveChangesLabel(2)).toBe("Salvar alterações (2)");
    expect(saveChangesLabel(1)).toBe("Salvar alterações (1)");
    expect(saveChangesLabel(0)).toBe("Salvar alterações");
  });

  it("na barra fixa, desabilita o salvar com 0 mudanças e mostra \"Cancelar\" como texto", () => {
    render({ fixed: true, changesCount: 0 });

    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar").length).toBeGreaterThan(0);
    expect(button("Salvar alterações").props.disabled).toBe(true);
    expect(button("Cancelar").props.buttonStyle).toBe(BUTTON_STYLES.CLEAR);
  });

  it("habilita \"Salvar alterações (N)\" com mudanças", () => {
    const onSave = jest.fn();
    render({ fixed: true, changesCount: 2, onSave });

    expect(button("Salvar alterações (2)").props.disabled).toBe(false);
    act(() => button("Salvar alterações (2)").props.onPress());
    expect(onSave).toHaveBeenCalledTimes(1);
  });

  it("na barra fixa da lista completa, usa o rótulo próprio e desabilita com 0 itens (DEC-045, D15)", () => {
    render({ fixed: true, changesCount: 0, saveLabel: "Adicionar" });
    expect(button("Adicionar").props.disabled).toBe(true);
    act(() => renderer.unmount());

    render({ fixed: true, changesCount: 2, saveLabel: "Adicionar 2 setores" });
    expect(button("Adicionar 2 setores").props.disabled).toBe(false);
  });

  it("durante a gravação, mostra \"Enviando…\" e bloqueia o segundo envio", () => {
    render({ fixed: true, changesCount: 2, isSaving: true });

    expect(button("Salvar alterações (2)").props).toMatchObject({
      disabled: true,
      loading: true,
      loadingLabel: "Enviando…",
    });
    expect(button("Cancelar").props.disabled).toBe(true);
  });

  it("no conflito, troca o salvar por \"Recarregar e revisar\"", () => {
    const onReload = jest.fn();
    render({ fixed: true, changesCount: 1, isConflict: true, onReload });

    expect(button("Salvar alterações (1)")).toBeUndefined();
    act(() => button("Recarregar e revisar").props.onPress());
    expect(onReload).toHaveBeenCalledTimes(1);
  });

  it("dentro de um bloco, mantém o rótulo próprio e o \"Cancelar\" de contorno", () => {
    render({ saveLabel: "Salvar perfil", saveDisabled: true });

    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
    expect(button("Salvar perfil").props.disabled).toBe(true);
    expect(button("Cancelar").props.buttonStyle).toBe(BUTTON_STYLES.OUTLINE);
  });
});
