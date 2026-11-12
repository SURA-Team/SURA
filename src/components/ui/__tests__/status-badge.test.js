// Selo com ícone opcional (TASK-ORG-045; VINC 02).
const React = require("react");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(StatusBadge, props));
  });
  return renderer;
}

describe("StatusBadge", () => {
  it("sem ícone, mostra só o rótulo", () => {
    const renderer = render({ label: "Ativo" });

    expect(renderer.root.findAllByType(Icon)).toHaveLength(0);
    expect(renderer.root.findByProps({ children: "Ativo" })).toBeTruthy();
  });

  it("com ícone, mostra o ícone na cor do rótulo, antes dele", () => {
    const renderer = render({ label: "Só consulta", icon: "lock", color: "#6D717F" });
    const icon = renderer.root.findByType(Icon);

    expect(icon.props.name).toBe("lock");
    expect(icon.props.color).toBe("#6D717F");
    expect(icon.props.size).toBe(12);
  });
});
