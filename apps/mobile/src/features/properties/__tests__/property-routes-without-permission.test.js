// "Sem permissão para esta ação" nas rotas de cadastro e edição (seção 4.2 da
// especificação de UX/UI; PROP 05.42; TASK-ORG-012). Na web, abrir a URL
// direto reinicia o app e pede login, então o perfil sem a permissão não chega
// a essas rotas pela interface; o teste as abre com o mock de permissões.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

// A primeira renderização carrega o formulário inteiro e passa dos 5 s padrão
// em máquina lenta.
jest.setTimeout(20000);

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useLocalSearchParams: () => ({ id: "property-1" }),
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useAuth", () => {
  const user = { roles: ["manager"] };
  return () => ({ user });
});

const React = require("react");
const { act, create } = require("react-test-renderer");
// Carregadas aqui, fora do prazo de cada teste: compilar o formulário a frio é
// lento.
const NewPropertyScreen = require("../../../app/properties/new").default;
const EditPropertyScreen = require("../../../app/properties/[id]/edit").default;

async function renderScreen(Screen) {
  let renderer;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  return renderer;
}

function textsOf(renderer) {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

describe("rotas de propriedade para o perfil manager", () => {
  it("o cadastro mostra \"Sem permissão para esta ação\" (PROP 05.42)", async () => {
    const renderer = await renderScreen(NewPropertyScreen);
    const texts = textsOf(renderer);

    expect(texts).toContain("Sem permissão para esta ação");
    expect(texts).toContain(
      "Você não tem permissão para cadastrar propriedades. Fale com o administrador do SURA.",
    );
    act(() => renderer.unmount());
  });

  it("a edição mostra \"Sem permissão para esta ação\" (PROP 05.42)", async () => {
    const renderer = await renderScreen(EditPropertyScreen);
    const texts = textsOf(renderer);

    expect(texts).toContain("Sem permissão para esta ação");
    expect(texts).toContain(
      "Você não tem permissão para editar propriedades. Fale com o administrador do SURA.",
    );
    act(() => renderer.unmount());
  });
});
