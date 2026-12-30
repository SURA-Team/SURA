/* global __dirname */
// O cadastro de setor com o React Compiler, como no aplicativo
// (`experiments.reactCompiler` no `app.json`). O Jest não o aplica: sem compilar
// aqui, ler o setor recém-cadastrado antes de ele existir só quebra no aparelho.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] } };

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => true },
  useFocusEffect: () => {},
  useLocalSearchParams: () => ({}),
}));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const path = require("path");
const { transformFileSync } = require("@babel/core");
const React = require("react");
const { act, create } = require("react-test-renderer");
const SectorCreatedCard = require("@/features/sectors/components/SectorCreatedCard").default;
const SectorDataFields = require("@/features/sectors/components/SectorDataFields").default;
const { resetSectors } = require("@/services/mocks/sectors-store");

const APP_ROOT = path.resolve(__dirname, "../../../..");
const SCREEN = path.join(APP_ROOT, "src/app/sectors/new.jsx");

let renderer;
let compiledCode;
let NewSectorScreen;

// Fora do teste: a frio, compilar e carregar a tela passa do limite dele.
beforeAll(() => {
  compiledCode = transformFileSync(SCREEN, {
    cwd: APP_ROOT,
    caller: { name: "metro", platform: "android", supportsReactCompiler: true },
  }).code;
  const module = { exports: {} };
  new Function("require", "module", "exports", compiledCode)(require, module, module.exports);
  NewSectorScreen = module.exports.default;
}, 120000);

afterEach(() => {
  act(() => renderer?.unmount());
  resetSectors();
});

async function press(label) {
  const button = renderer.root.find(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  );
  await act(async () => {
    await button.props.onPress();
  });
}

describe("cadastro de setor com o React Compiler (AJUSTE-023)", () => {
  // Sem isto, o teste da tela passaria mesmo com o compilador desligado.
  it("compila a tela com o React Compiler", () => {
    expect(compiledCode).toContain("react/compiler-runtime");
  });

  it("abre o formulário, conclui na página e volta ao formulário vazio", async () => {
    await act(async () => {
      renderer = create(React.createElement(NewSectorScreen));
    });
    await act(async () => {
      const { onChange } = renderer.root.findByType(SectorDataFields).props;
      onChange("name", "Spa");
      onChange("type", "operational");
    });
    await press("Continuar: Revisão");
    await press("Cadastrar setor");
    expect(renderer.root.findByType(SectorCreatedCard).props.sector.name).toBe("Spa");

    await press("Cadastrar outro setor");
    expect(renderer.root.findByType(SectorDataFields).props.values).toEqual({ name: "", type: "" });
  });
});
