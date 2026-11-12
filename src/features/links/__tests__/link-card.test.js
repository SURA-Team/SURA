// Cartão do tipo de vínculo revisado (TASK-ORG-045; VINC 02 da página REVIEW
// TELAS) e o cartão das listas, que não muda.
const React = require("react");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;
const LinkCard = require("@/features/links/components/LinkCard").default;

function render(props) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(LinkCard, { title: "Setores", onPress: () => {}, ...props }));
  });
  return renderer;
}

function texts(renderer) {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("LinkCard", () => {
  it("com ícone, mostra o ícone do tipo, o selo com ícone e a contagem", () => {
    const renderer = render({
      icon: "grid",
      lines: ["Cargos de cada setor"],
      badges: [{ label: "Pode editar", icon: "edit" }],
      meta: "24 setores",
    });
    const iconNames = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(iconNames).toEqual(expect.arrayContaining(["grid", "edit", "chevron-right"]));
    expect(renderer.root.findByType(StatusBadge).props.icon).toBe("edit");
    expect(texts(renderer)).toEqual(["Setores", "Cargos de cada setor", "Pode editar", "24 setores"]);
    expect(renderer.root.findByProps({ accessibilityRole: "button" }).props.accessibilityLabel).toBe(
      "Setores, Cargos de cada setor, Pode editar, 24 setores",
    );
  });

  it("sem ícone, mantém o cartão das listas, sem quadrado de ícone", () => {
    const renderer = render({ lines: ["Cargos de cada setor"], badges: [{ label: "Ativo" }] });
    const iconNames = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(iconNames).toEqual(["chevron-right"]);
    expect(texts(renderer)).toEqual(["Setores", "Cargos de cada setor", "Ativo"]);
  });
});
