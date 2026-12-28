// Textos e botão opcionais do pop-up de descarte (SPEC-015, research D9;
// USR 15.21 e 15.53). Sem eles, a transferência fica igual.
const React = require("react");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const { default: Button, BUTTON_STYLES } = require("@/components/ui/Button");
const DiscardChangesModal = require("@/components/ui/DiscardChangesModal").default;

function render(props) {
  const handlers = { onDiscard: jest.fn(), onClose: jest.fn() };
  let renderer;
  act(() => {
    renderer = create(
      React.createElement(DiscardChangesModal, { visible: true, ...handlers, ...props }),
    );
  });
  return { ...handlers, renderer, buttons: renderer.root.findAllByType(Button) };
}

describe("DiscardChangesModal", () => {
  it("sem as propriedades novas, mantém o texto, \"Descartar\" e o visual de antes", () => {
    const { renderer, buttons } = render();
    const modal = renderer.root.findByType(AppModal);

    expect(modal.props.title).toBe("Descartar alterações?");
    expect(modal.props.description).toBe(
      "Você fez alterações que ainda não foram salvas. Se sair agora, elas serão perdidas.",
    );
    expect(modal.props.variant).toBeUndefined();
    expect(buttons.map((button) => [button.props.label, button.props.buttonStyle])).toEqual([
      ["Descartar", BUTTON_STYLES.PRIMARY],
      ["Continuar editando", BUTTON_STYLES.OUTLINE],
    ]);
  });

  it("com as propriedades, segue os USR 15.21 e 15.53", () => {
    const { renderer, buttons } = render({
      description: "O motivo que você escreveu será perdido.",
      discardLabel: "Sim, descartar",
      destructive: true,
    });
    const modal = renderer.root.findByType(AppModal);

    expect(modal.props.description).toBe("O motivo que você escreveu será perdido.");
    expect(modal.props.variant).toBe("frame");
    expect(buttons.map((button) => [button.props.label, button.props.buttonStyle])).toEqual([
      ["Sim, descartar", BUTTON_STYLES.DANGER],
      ["Continuar editando", BUTTON_STYLES.OUTLINE],
    ]);
  });

  it("só o botão de descartar descarta; \"Continuar editando\" apenas fecha", async () => {
    const { buttons, onDiscard, onClose } = render({ destructive: true });

    await act(async () => buttons[1].props.onPress());
    expect(onDiscard).not.toHaveBeenCalled();
    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("descartar chama onDiscard uma vez", async () => {
    const { buttons, onDiscard } = render({ destructive: true });

    await act(async () => buttons[0].props.onPress());
    expect(onDiscard).toHaveBeenCalledTimes(1);
  });
});
