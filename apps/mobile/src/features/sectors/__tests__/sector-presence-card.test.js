// Painel de presença com o Serviço de Usuários fora do ar (SPEC-006, história 1,
// cenário 2; D8): métrica Colaboradores com `max` e `value` nulos.
jest.mock("@/components/ui/SegmentedControl", () => ({
  __esModule: true,
  default: () => null,
  SEGMENTED_CONTROL_APPEARANCES: { SOFT: "soft" },
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const ProgressBar = require("@/components/ui/ProgressBar").default;
const SegmentedControl = require("@/components/ui/SegmentedControl").default;
const SectorPresenceCard = require("@/features/sectors/components/SectorPresenceCard").default;

const ITEMS_WITHOUT_COUNTS = [
  { id: "s-a", name: "Almoxarifado", presence: ["hotels"], value: null },
  { id: "s-r", name: "Recepção", presence: ["hotels"], value: null },
];

function render(ranking) {
  let renderer;
  act(() => {
    renderer = create(
      React.createElement(SectorPresenceCard, {
        metric: "collaborators",
        onMetricChange: jest.fn(),
        ranking,
      }),
    );
  });
  return renderer;
}

function textsOf(renderer) {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("painel de presença sem o Serviço de Usuários", () => {
  it("mostra os setores na ordem recebida, com barras vazias, sem número e sem \"Maior presença\"", () => {
    const renderer = render({ metric: "collaborators", items: ITEMS_WITHOUT_COUNTS, max: null });
    const texts = textsOf(renderer);

    expect(texts).toEqual(expect.arrayContaining(["Almoxarifado", "Recepção"]));
    expect(texts.indexOf("Almoxarifado")).toBeLessThan(texts.indexOf("Recepção"));
    expect(texts.some((text) => text.includes("Maior presença"))).toBe(false);
    expect(texts.some((text) => /null|colaborador/.test(text))).toBe(false);
    expect(renderer.root.findAllByType(ProgressBar).every((bar) => !bar.props.value)).toBe(true);
    act(() => renderer.unmount());
  });

  it("com os números, continua com o destaque e os valores", () => {
    const renderer = render({
      metric: "collaborators",
      items: [{ id: "s-r", name: "Recepção", presence: ["hotels"], value: 12 }],
      max: 12,
    });

    expect(textsOf(renderer).some((text) => text.includes("Maior presença"))).toBe(true);
    act(() => renderer.unmount());
  });
});

describe("visual do painel (SET 06.01)", () => {
  const RANKING = {
    metric: "properties",
    items: [
      { id: "s-r", name: "Recepção", presence: ["hotels"], value: 70 },
      { id: "s-c", name: "Comercial", presence: ["headquarters"], value: 2 },
    ],
    max: 70,
  };

  it("todas as barras são roxas, também a de um setor só das sedes, e não há legenda", () => {
    const renderer = render(RANKING);
    const texts = textsOf(renderer);

    expect(renderer.root.findAllByType(ProgressBar).map((bar) => bar.props.color)).toEqual([
      "#4A45C0",
      "#4A45C0",
    ]);
    expect(texts).toEqual(expect.arrayContaining(["Maior presença: 70 hotéis", "2 sedes"]));
    expect(texts).not.toContain("Hotéis");
    expect(texts).not.toContain("Sedes");
    act(() => renderer.unmount());
  });

  it("o botão de alternar usa a aparência lilás-clara", () => {
    const renderer = render(RANKING);

    expect(renderer.root.findByType(SegmentedControl).props.appearance).toBe("soft");
    act(() => renderer.unmount());
  });
});
