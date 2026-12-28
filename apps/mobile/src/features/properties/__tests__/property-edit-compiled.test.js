/* global __dirname */
// A edição da propriedade com o React Compiler, como no aplicativo
// (`experiments.reactCompiler` no `app.json`). O Jest não o aplica: sem compilar
// aqui, um `?.` que o compilador troca por `.` só quebra no aparelho.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => ({
  router: {
    push: jest.fn(),
    replace: jest.fn(),
    back: jest.fn(),
    dismissTo: jest.fn(),
    canGoBack: () => true,
  },
  useFocusEffect: () => {},
  useLocalSearchParams: () => mockSession.params,
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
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
const SelectField = require("@/components/ui/SelectField").default;
const { MOCK_PROPERTIES } = require("@/services/mocks/fixtures/properties-fixtures");

const APP_ROOT = path.resolve(__dirname, "../../../..");
const SCREEN = path.join(APP_ROOT, "src/app/properties/[id]/edit.jsx");

/** Código da tela com o preset do aplicativo e o React Compiler ligado. */
function compileScreen() {
  return transformFileSync(SCREEN, {
    cwd: APP_ROOT,
    caller: { name: "metro", platform: "android", supportsReactCompiler: true },
  }).code;
}

function loadScreen(code) {
  const module = { exports: {} };
  new Function("require", "module", "exports", code)(require, module, module.exports);
  return module.exports.default;
}

let renderer;
let compiledCode;
let EditPropertyScreen;

// Fora do teste: a frio, compilar e carregar a tela passa do limite dele.
beforeAll(() => {
  compiledCode = compileScreen();
  EditPropertyScreen = loadScreen(compiledCode);
}, 120000);

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("edição de propriedade com o React Compiler", () => {
  // Sem isto, o teste da tela passaria mesmo com o compilador desligado.
  it("compila a tela com o React Compiler", () => {
    expect(compiledCode).toContain("react/compiler-runtime");
  });

  it("abre o formulário sem conflito de edição", async () => {
    mockSession.params = { id: MOCK_PROPERTIES.find((item) => item.status === "active").id };

    await act(async () => {
      renderer = create(React.createElement(EditPropertyScreen));
    });

    expect(
      renderer.root.findAllByType(SelectField).map((select) => select.props.label),
    ).toEqual(["O que editar"]);
  });
});
