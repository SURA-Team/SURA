// Folha de opções: escolha única, como hoje, e o modo de seleção múltipla da
// SPEC-007 (T066; D16).
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const OptionSheet = require("@/components/ui/OptionSheet").default;

const OPTIONS = [
  { label: "Recepção", value: "recepcao" },
  { label: "Governança", value: "governanca" },
  { label: "Cozinha", value: "cozinha" },
];

let renderer;

function render(props) {
  act(() => {
    renderer = create(
      React.createElement(OptionSheet, { visible: true, title: "Perfis do cargo", options: OPTIONS, ...props }),
    );
  });
}

function option(label) {
  return renderer.root.find(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.accessibilityLabel === label,
  );
}

function confirmButton() {
  return renderer.root.findAll(
    (node) => typeof node.props.onPress === "function" && /^Confirmar/.test(node.props.label ?? ""),
  )[0];
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("escolha única", () => {
  it("sem selectedValues e onConfirm, entrega a opção tocada e não mostra Confirmar", () => {
    const onSelect = jest.fn();
    render({ value: "recepcao", onSelect, onClose: jest.fn() });

    act(() => option("Governança").props.onPress());

    expect(onSelect).toHaveBeenCalledWith(OPTIONS[1]);
    expect(confirmButton()).toBeUndefined();
    expect(option("Recepção").props.accessibilityState).toEqual({ selected: true });
  });
});

describe("seleção múltipla (D16)", () => {
  it("tocar marca e desmarca, e Confirmar (N) mostra a quantidade e entrega a lista", () => {
    const onConfirm = jest.fn();
    render({ selectedValues: ["recepcao"], onConfirm, onClose: jest.fn() });

    expect(confirmButton().props.label).toBe("Confirmar (1)");
    expect(option("Recepção").props.accessibilityState).toEqual({ checked: true });

    act(() => option("Cozinha").props.onPress());
    expect(confirmButton().props.label).toBe("Confirmar (2)");
    act(() => option("Recepção").props.onPress());
    expect(confirmButton().props.label).toBe("Confirmar (1)");
    expect(option("Recepção").props.accessibilityState).toEqual({ checked: false });

    act(() => confirmButton().props.onPress());
    expect(onConfirm).toHaveBeenCalledWith(["cozinha"]);
  });

  it("entrega os escolhidos na ordem das opções", () => {
    const onConfirm = jest.fn();
    render({ selectedValues: [], onConfirm, onClose: jest.fn() });

    act(() => option("Cozinha").props.onPress());
    act(() => option("Recepção").props.onPress());
    act(() => confirmButton().props.onPress());

    expect(onConfirm).toHaveBeenCalledWith(["recepcao", "cozinha"]);
  });

  it("fechar sem confirmar não chama onConfirm, e a escolha volta à recebida ao reabrir", () => {
    const onConfirm = jest.fn();
    const onClose = jest.fn();
    render({ selectedValues: ["recepcao"], onConfirm, onClose });

    act(() => option("Cozinha").props.onPress());
    act(() =>
      renderer.root.find((node) => node.props.accessibilityLabel === "Fechar lista").props.onPress(),
    );
    expect(onClose).toHaveBeenCalled();
    expect(onConfirm).not.toHaveBeenCalled();

    act(() => renderer.update(React.createElement(OptionSheet, {
      visible: false, title: "Perfis do cargo", options: OPTIONS, selectedValues: ["recepcao"], onConfirm, onClose,
    })));
    act(() => renderer.update(React.createElement(OptionSheet, {
      visible: true, title: "Perfis do cargo", options: OPTIONS, selectedValues: ["recepcao"], onConfirm, onClose,
    })));
    expect(confirmButton().props.label).toBe("Confirmar (1)");
    expect(option("Cozinha").props.accessibilityState).toEqual({ checked: false });
  });
});
