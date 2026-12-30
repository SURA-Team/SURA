// Lista de propriedades (PROP 11.01, TASK-ORG-029): um cartão só, com uma linha
// por propriedade, seta para o detalhe, sem o lápis, e o nome da inativa em cinza.
const React = require("react");
const { act, create } = require("react-test-renderer");
const PropertyCard = require("../components/PropertyCard").default;
const PropertyList = require("../components/PropertyList").default;
const Icon = require("@/components/ui/Icon").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;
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

describe("linha de propriedade", () => {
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

  it("mostra o ícone, a seta cinza e não oferece o lápis de edição", () => {
    const icons = render(PROPERTY).root.findAllByType(Icon);

    expect(icons.map((icon) => icon.props.name)).toEqual(["building", "chevron-right"]);
    expect(icons[1].props.color).toBe(colors.palette.grey[400]);
  });

  it("o selo fica na mesma linha do nome, nas cores do frame", () => {
    const badge = render(PROPERTY).root.findByType(StatusBadge);
    const heading = badge.parent;

    expect(flatStyle(heading).flexDirection).toBe("row");
    expect(heading.findAll((node) => node.props.children === "Sede Curitiba").length).toBeGreaterThan(0);
    expect(badge.props).toMatchObject({ background: "#E7F5EC", color: "#1F6B3D" });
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

  it("só a propriedade inativa tem o nome em cinza (PROP 19.01)", () => {
    const nameColor = (property) =>
      flatStyle(render(property).root.find((node) => node.type === "Text" && node.props.children === property.name))
        .color;

    expect(nameColor({ ...PROPERTY, status: "inactive" })).toBe(colors.palette.grey[500]);
    expect(nameColor(PROPERTY)).toBe(colors.palette.grey[900]);
  });
});

describe("lista de propriedades", () => {
  it("é um cartão só, com divisor entre as linhas", () => {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(PropertyList, {
          onPress: jest.fn(),
          properties: [PROPERTY, { ...PROPERTY, id: "property-2" }, { ...PROPERTY, id: "property-3" }],
        }),
      );
    });
    const views = renderer.root.findAll((node) => node.type === "View").map(flatStyle);

    expect(renderer.root.findAllByType(PropertyCard)).toHaveLength(3);
    expect(views.filter((style) => style.borderWidth === 1 && style.borderRadius === 16)).toHaveLength(1);
    expect(views.filter((style) => style.borderTopWidth === 1)).toHaveLength(2);
  });
});
