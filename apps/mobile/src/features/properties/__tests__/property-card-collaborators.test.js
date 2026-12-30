// SPEC-011, história 5 (PROP 11.01 a 11.03): os colaboradores no card da
// propriedade, com os avatares só para quem recebe as prévias (FR-016 e FR-017).
const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const PropertyCard = require("../components/PropertyCard").default;
const Avatar = require("@/components/ui/Avatar").default;
const Icon = require("@/components/ui/Icon").default;

const PROPERTY = {
  id: "property-1",
  name: "Sede Curitiba",
  status: "active",
  document: "46905193000120",
};
const PREVIEWS = [
  { id: "user-1", name: "Ana Souza" },
  { id: "user-2", name: "Bruno Lima" },
  { id: "user-3", name: "Carla Dias" },
];

function render(property) {
  let renderer;
  act(() => {
    renderer = create(
      React.createElement(PropertyCard, {
        onPress: jest.fn(),
        property: { ...PROPERTY, ...property },
      }),
    );
  });
  return renderer.root;
}

function texts(root) {
  return root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("colaboradores no card da propriedade", () => {
  it("mostra até três avatares com as iniciais e \"N colaboradores\" (cenário 5.1)", () => {
    const root = render({
      collaboratorsCount: 120,
      collaboratorPreviews: [...PREVIEWS, { id: "user-4", name: "Davi Rocha" }],
    });
    const avatars = root.findAllByType(Avatar);

    expect(avatars.map((avatar) => avatar.props.name)).toEqual([
      "Ana Souza",
      "Bruno Lima",
      "Carla Dias",
    ]);
    expect(avatars.every((avatar) => avatar.props.colored)).toBe(true);
    expect(texts(root)).toEqual(expect.arrayContaining(["AS", "BL", "CD", "120 colaboradores"]));
  });

  it("os círculos se sobrepõem em 8, sem contorno (PROP 11.01; AJUSTE-034)", () => {
    const circles = render({ collaboratorsCount: 120, collaboratorPreviews: PREVIEWS })
      .findAllByType(Avatar)
      .map((avatar) => StyleSheet.flatten(avatar.findByType("View").props.style));

    expect(circles.map((circle) => circle.borderWidth ?? 0)).toEqual([0, 0, 0]);
    expect(circles.map((circle) => circle.marginLeft ?? 0)).toEqual([0, -8, -8]);
  });

  it("sem colaboradores, mostra \"Nenhum colaborador\" sem avatar (cenário 5.2)", () => {
    const root = render({ collaboratorsCount: 0 });

    expect(texts(root)).toContain("Nenhum colaborador");
    expect(root.findAllByType(Avatar)).toHaveLength(0);
  });

  it("sem a permissão de ver pessoas, mostra só a quantidade (cenário 5.3)", () => {
    const root = render({ collaboratorsCount: 12 });

    expect(texts(root)).toContain("12 colaboradores");
    expect(root.findAllByType(Avatar)).toHaveLength(0);
  });

  it("com o Serviço de Usuários fora, \"Colaboradores indisponíveis\", sem avatar nem zero", () => {
    const root = render({ collaboratorsCount: null });

    expect(texts(root)).toContain("Colaboradores indisponíveis");
    expect(texts(root)).not.toContain("Nenhum colaborador");
    expect(root.findAllByType(Avatar)).toHaveLength(0);
    expect(root.findAll((node) => node.type === Icon && node.props.name === "alert-circle")).toHaveLength(1);
  });
});
