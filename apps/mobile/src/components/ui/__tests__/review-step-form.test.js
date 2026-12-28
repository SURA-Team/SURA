// Cadastro em duas etapas (ReviewStepForm), com as propriedades opcionais da
// SPEC-006 (D12): texto de progresso e barra de ação fixa. Sem elas, o
// componente se comporta como antes, como no cadastro de cargo.
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, { testID: "rolagem" }, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const ReviewStepForm = require("@/components/ui/ReviewStepForm").default;

let renderer;

function render(extraProps = {}) {
  act(() => {
    renderer = create(
      React.createElement(ReviewStepForm, {
        title: "Cadastrar",
        initialValues: { name: "Spa" },
        renderDataStep: () => React.createElement(Text, null, "Campos"),
        validate: () => ({}),
        describeReview: (values) => [["Nome", values.name]],
        readSubmitError: () => ({}),
        submitLabel: "Concluir",
        onSubmit: jest.fn(),
        onCancel: jest.fn(),
        ...extraProps,
      }),
    );
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  return renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
}

afterEach(() => act(() => renderer?.unmount()));

describe("ReviewStepForm", () => {
  it("com o texto de progresso, ele aparece nas duas etapas", () => {
    render({ formatProgress: (step, total) => `Etapa ${step + 1} de ${total} · cerca de 2 min` });

    expect(texts()).toContain("Etapa 1 de 2 · cerca de 2 min");
    act(() => button("Próximo").props.onPress());
    expect(texts()).toContain("Etapa 2 de 2 · cerca de 2 min");
  });

  it("com a barra fixa, os botões ficam fora da rolagem", () => {
    render({ fixedActionBar: true });
    const scroll = renderer.root.find((node) => node.props.testID === "rolagem");

    expect(button("Próximo")).toBeDefined();
    expect(scroll.findAll((node) => node.props.label === "Próximo")).toHaveLength(0);
  });

  it("sem as duas propriedades, não mostra progresso nem rolagem própria", () => {
    render();

    expect(texts().some((text) => text.startsWith("Etapa"))).toBe(false);
    expect(renderer.root.findAll((node) => node.props.testID === "rolagem")).toHaveLength(0);
    expect(button("Próximo")).toBeDefined();
  });
});
