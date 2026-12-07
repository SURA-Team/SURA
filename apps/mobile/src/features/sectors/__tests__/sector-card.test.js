// Cartão de setor com a presença em lista (ADR-017, TASK-ORG-006): um setor sem
// vínculo aparece com lista vazia, sem erro.
const React = require("react");
const { act, create } = require("react-test-renderer");
const SectorCard = require("@/features/sectors/components/SectorCard").default;

function textsOf(renderer) {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function renderCard(presence) {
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
