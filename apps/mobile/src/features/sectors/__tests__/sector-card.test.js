// Cartão de setor (SET 06.01), com a presença em lista (ADR-017, TASK-ORG-006):
// um setor sem vínculo aparece com lista vazia, sem erro.
const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const Icon = require("@/components/ui/Icon").default;
const StatTile = require("@/components/ui/StatTile").default;
const StatusBadge = require("@/components/ui/StatusBadge").default;
const { colors } = require("@/theme");
const SectorCard = require("@/features/sectors/components/SectorCard").default;

function textsOf(renderer) {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function renderCard(presence, props) {
  let renderer;
  act(() => {
    renderer = create(
      React.createElement(SectorCard, {
        sector: {
          id: "sector-x",
          code: "SET-0001",
          name: "Manutenção",
          type: "support",
          presence,
          propertiesCount: 30,
          collaboratorsCount: 18,
          status: "active",
        },
        ...props,
      }),
    );
  });
  return renderer;
}

describe("SectorCard", () => {
  it.each([
    [["hotels", "headquarters"], "Hotéis e sedes"],
    [["headquarters"], "Sedes"],
    [[], "Não vinculado a hotéis nem a sedes"],
  ])("mostra a presença %j como %s", (presence, label) => {
    const texts = textsOf(renderCard(presence));

    expect(texts).toContain(label);
    // O código interno não vai para a tela (RN-ORG-66).
    expect(texts).not.toContain("SET-0001");
  });

  it("abre ao toque, com ícone e seta, sem \"Ver detalhes\"", () => {
    const onPress = jest.fn();
    const { root } = renderCard(["hotels"], { onPress });
    const buttons = root.findAll(
      (node) => node.props.accessibilityRole === "button" && node.props.onPress,
    );

    expect(root.findAllByType(Icon).map((icon) => icon.props.name)).toEqual(["list", "chevron-right"]);
    expect(textsOf({ root })).not.toContain("Ver detalhes");
    act(() => buttons[0].props.onPress());
    expect(onPress).toHaveBeenCalledWith(expect.objectContaining({ id: "sector-x" }));
  });

  it("o leitor de tela ouve o nome, a situação e os números", () => {
    const { root } = renderCard(["hotels"]);
    const card = root.findAll(
      (node) => node.props.accessibilityRole === "button" && node.props.onPress,
    )[0];

    expect(card.props.accessibilityLabel).toBe(
      "Manutenção, Ativo, Presente em: Hotéis, Hotéis/sedes: 30, Colaboradores: 18",
    );
  });

  it("a caixa de \"Colaboradores\" tem largura para o rótulo inteiro, também com a letra maior", () => {
    const ReactNative = require("react-native");
    const spy = jest.spyOn(ReactNative, "useWindowDimensions");
    const minWidthWith = (fontScale) => {
      spy.mockReturnValue({ width: 360, height: 800, scale: 2, fontScale });
      const tiles = renderCard(["hotels"]).root.findAllByType(StatTile);
      const tile = tiles.find((node) => node.props.label === "Colaboradores");
      return StyleSheet.flatten(tile.props.style).minWidth;
    };

    // "Colaboradores" mede 78 em Inter Medium 11; a caixa tem 10 de cada lado.
    expect(minWidthWith(1)).toBeGreaterThanOrEqual(98);
    expect(minWidthWith(1.5)).toBeGreaterThanOrEqual(78 * 1.5 + 20);
    spy.mockRestore();
  });

  it("o selo \"Ativo\" e os números têm as cores do frame", () => {
    const { root } = renderCard(["hotels"]);
    const value = root.find((node) => node.type === "Text" && node.props.children === 30);

    expect(root.findByType(StatusBadge).props).toMatchObject({
      background: "#E7F5EC",
      color: "#1F6B3D",
    });
    expect(StyleSheet.flatten(value.props.style).color).toBe(colors.brand.deep);
  });
});

// SPEC-006, D8: com o Serviço de Usuários fora do ar, o card esconde o indicador.
describe("cartão sem a contagem de colaboradores", () => {
  it("`collaboratorsCount` nulo esconde o indicador, sem texto \"null\"", () => {
    let renderer;
    act(() => {
      renderer = create(
        React.createElement(SectorCard, {
          sector: {
            id: "sector-x",
            name: "Manutenção",
            type: "support",
            presence: ["hotels"],
            propertiesCount: 30,
            collaboratorsCount: null,
            status: "active",
          },
        }),
      );
    });
    const texts = textsOf(renderer);

    expect(texts).not.toContain("Colaboradores");
    expect(texts.some((text) => text.includes("null"))).toBe(false);
    act(() => renderer.unmount());
  });
});
