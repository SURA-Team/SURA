// Cartão da lista de propriedades (PROP 01, TASK-ORG-029): seta para o
// detalhe, sem o lápis, e a propriedade inativa esmaecida.
const React = require("react");
const { act, create } = require("react-test-renderer");
const PropertyCard = require("../components/PropertyCard").default;
const Icon = require("@/components/ui/Icon").default;
const { colors } = require("@/theme");

const PROPERTY = {
  id: "property-1",
  name: "Sede Curitiba",
  status: "active",
  document: "46905193000120",
  collaboratorsCount: 120,
};

function render(property, onPress = jest.fn()) {
  let renderer;
  act(() => {
    renderer = create(React.createElement(PropertyCard, { onPress, property }));
  });
  return renderer;
}

function flatStyle(node) {
  const style = typeof node.props.style === "function"
    ? node.props.style({ pressed: false })
    : node.props.style;
  return Object.assign({}, ...[style].flat(Infinity).filter(Boolean));
}

describe("cartão de propriedade", () => {
  it("mostra nome, CNPJ com máscara, colaboradores e situação", () => {
    const texts = render(PROPERTY)
      .root.findAll((node) => typeof node.props.children === "string")
      .map((node) => node.props.children);

    expect(texts).toEqual(
      expect.arrayContaining(["Sede Curitiba", "120 colaboradores", "Ativa"]),
    );
    const document = render(PROPERTY).root.findAll(
      (node) => Array.isArray(node.props.children) && node.props.children[0] === "CNPJ: ",
    )[0];
    expect(document.props.children.join("")).toBe("CNPJ: 46.905.193/0001-20");
  });

  it("mostra a seta e não oferece o lápis de edição", () => {
    const icons = render(PROPERTY).root.findAllByType(Icon).map((icon) => icon.props.name);

    expect(icons).toContain("chevron-right");
    expect(icons).not.toContain("pencil");
  });

  it("tocar no cartão abre o detalhe", () => {
    const onPress = jest.fn();
    const card = render(PROPERTY, onPress).root.find(
      (node) => node.props.accessibilityRole === "button" && node.props.onPress,
    );
    card.props.onPress();

    expect(onPress).toHaveBeenCalledWith(PROPERTY);
  });

  it("\"Nenhum colaborador\" quando a contagem é zero", () => {
    const texts = render({ ...PROPERTY, collaboratorsCount: 0 })
      .root.findAll((node) => typeof node.props.children === "string")
      .map((node) => node.props.children);

    expect(texts).toContain("Nenhum colaborador");
  });

  it("a propriedade inativa aparece esmaecida", () => {
    const root = render({ ...PROPERTY, status: "inactive" }).root;
    const card = root.find((node) => node.props.accessibilityRole === "button" && node.props.onPress);
    const faded = root.findAll((node) => node.type === "View" && flatStyle(node).opacity === 0.6);

    expect(flatStyle(card).backgroundColor).toBe(colors.surface.inactive);
    // Identificação e colaboradores; o selo "Inativa" fica sem esmaecer.
    expect(faded).toHaveLength(2);
  });

  it("a propriedade ativa não é esmaecida", () => {
    const root = render(PROPERTY).root;
    const card = root.find((node) => node.props.accessibilityRole === "button" && node.props.onPress);

    expect(flatStyle(card).backgroundColor).toBe(colors.surface.default);
    expect(root.findAll((node) => node.type === "View" && flatStyle(node).opacity === 0.6)).toHaveLength(0);
  });
});
