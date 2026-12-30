// Barra de ação das seleções de Vínculos (SPEC-008, D2 e D3; seção 1 de
// contracts/regras-do-aplicativo.md).
const React = require("react");
const { act, create } = require("react-test-renderer");
const Button = require("@/components/ui/Button").default;
const { BUTTON_DISABLED_APPEARANCES, BUTTON_STYLES } = require("@/components/ui/Button");
const { colors } = require("@/theme");
const SelectionActions = require("../components/SelectionActions").default;
const { saveChangesLabel } = require("../components/SelectionActions");

let renderer;

function render(props) {
  act(() => {
    renderer = create(React.createElement(SelectionActions, { onCancel: jest.fn(), onSave: jest.fn(), ...props }));
  });
}

function flatStyle(node) {
  const style =
    typeof node.props.style === "function" ? node.props.style({ pressed: false }) : node.props.style;
  return Object.assign({}, ...[style].flat(Infinity).filter(Boolean));
}

/** Fundo e cor do texto do botão, como aparecem na tela. */
function look(label) {
  const target = button(label);
  const box = target.findAll(
    (node) => node.props.accessibilityRole === "button" && node.props.accessibilityState,
  )[0];
  const [text] = target.findAll((node) => node.type === "Text");
  return { background: flatStyle(box).backgroundColor, color: flatStyle(text).color };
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

  it("na barra fixa, `saveDisabled` desabilita o salvar mesmo com mudanças", () => {
    render({ fixed: true, changesCount: 2, saveDisabled: true });

    expect(button("Salvar alterações (2)").props.disabled).toBe(true);
  });

  it("na barra fixa, o salvar desligado é cinza, e ligado, roxo (VINC 08.06 e 08.07)", () => {
    render({ fixed: true, changesCount: 0 });
    expect(look("Salvar alterações")).toEqual({
      background: colors.palette.grey[200],
      color: colors.palette.grey[400],
    });

    act(() => renderer.unmount());
    render({ fixed: true, changesCount: 2 });
    expect(look("Salvar alterações (2)")).toEqual({
      background: colors.brand.primary,
      color: colors.text.onBrand,
    });
  });

  it("durante a gravação, o botão da barra fixa continua roxo", () => {
    render({ fixed: true, changesCount: 2, isSaving: true });

    expect(look("Salvar alterações (2)").background).toBe(colors.brand.primary);
  });

  it("durante a gravação, mostra \"Salvando…\" e bloqueia o segundo envio", () => {
    render({ fixed: true, changesCount: 2, isSaving: true });

    expect(button("Salvar alterações (2)").props).toMatchObject({
      disabled: true,
      loading: true,
      loadingLabel: "Salvando…",
    });
    expect(button("Cancelar").props.disabled).toBe(true);
  });

  it("no conflito, troca o salvar por \"Atualizar e revisar\" (VINC 08.19)", () => {
    const onReload = jest.fn();
    render({ fixed: true, changesCount: 1, isConflict: true, onReload });

    expect(button("Salvar alterações (1)")).toBeUndefined();
    act(() => button("Atualizar e revisar").props.onPress());
    expect(onReload).toHaveBeenCalledTimes(1);
  });

  it("dentro de um bloco, mantém o rótulo próprio e o \"Cancelar\" de contorno", () => {
    render({ saveLabel: "Salvar perfil", saveDisabled: true });

    expect(renderer.root.findAll((node) => node.props.testID === "selection-action-bar")).toHaveLength(0);
    expect(button("Salvar perfil").props.disabled).toBe(true);
    expect(button("Cancelar").props.buttonStyle).toBe(BUTTON_STYLES.OUTLINE);
    // A tela de permissões do perfil continua com o desligado esmaecido.
    expect(button("Salvar perfil").props.disabledAppearance).toBe(BUTTON_DISABLED_APPEARANCES.FADED);
  });
});
