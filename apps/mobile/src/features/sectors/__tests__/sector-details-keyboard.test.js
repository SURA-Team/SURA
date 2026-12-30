// "Buscar propriedade", nos Detalhes do setor, com o teclado aberto (AJUSTE-042): onde o campo e
// o começo do resultado ficam na tela. O caminho é o mesmo no Android e no iPhone.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockUser = { roles: ["admin"] };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {},
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => ({ id: "sector-recepcao" }),
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockUser }));

const React = require("react");
const { DeviceEventEmitter, ScrollView, StyleSheet, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const SectorDetailsScreen = require("../../../app/sectors/[id]/index").default;

// A rolagem vai do cabeçalho do app até a barra fixa "Editar setor".
const HEADER_HEIGHT = 100;
const EDIT_BAR_HEIGHT = 73;
const FIELD_HEIGHT = 48;
// Do campo ao fim do nome da primeira propriedade: 12 de vão, 12 de respiro e 20 do nome.
const RESULT_START = 44;
// O que sempre há abaixo do campo: a lista ou o aviso dela, os cargos e "Presente em".
const CONTENT_BELOW = 400;

let renderer;

beforeEach(async () => {
  await act(async () => {
    renderer = create(React.createElement(SectorDetailsScreen));
  });
});

afterEach(() => {
  act(() => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));
  act(() => renderer.unmount());
});

const scroll = () => renderer.root.findByType(ScrollView);
const bottomSpace = () => StyleSheet.flatten(scroll().props.contentContainerStyle).paddingBottom;

it.each([
  ["celular baixo em que a tela não encolhe", { screen: 640, keyboard: 260, shrinks: false }],
  ["celular baixo em que a tela encolhe", { screen: 640, keyboard: 260, shrinks: true }],
  ["celular comum em que a tela não encolhe", { screen: 800, keyboard: 300, shrinks: false }],
  ["celular comum em que a tela encolhe", { screen: 800, keyboard: 300, shrinks: true }],
])("%s: o campo e o começo do resultado ficam acima do teclado", (_name, device) => {
  const field = renderer.root.findByType(TextInput);
  expect(field.props.placeholder).toBe("Buscar propriedade");

  const keyboardTop = device.screen - device.keyboard;
  const scrollBottom = (device.shrinks ? keyboardTop : device.screen) - EDIT_BAR_HEIGHT;
  // Antes do toque, o campo está logo acima da barra fixa, onde o teclado abre.
  let fieldTop = device.screen - EDIT_BAR_HEIGHT - FIELD_HEIGHT;
  const contentHeight = fieldTop - HEADER_HEIGHT + FIELD_HEIGHT + CONTENT_BELOW;
  field.instance.measureInWindow = (callback) => callback(0, fieldTop, 200, FIELD_HEIGHT);
  scroll().instance.measureInWindow = (callback) =>
    callback(0, HEADER_HEIGHT, 360, scrollBottom - HEADER_HEIGHT);
  scroll().instance.scrollTo = ({ y }) => {
    fieldTop -= y;
  };

  act(() => {
    field.props.onFocus({});
    DeviceEventEmitter.emit("keyboardDidShow", {
      endCoordinates: { screenY: keyboardTop, height: device.keyboard },
    });
  });
  act(() => scroll().props.onContentSizeChange?.(360, contentHeight + bottomSpace()));

  const visibleBottom = Math.min(keyboardTop, scrollBottom);
  expect(fieldTop).toBeGreaterThanOrEqual(HEADER_HEIGHT);
  expect(visibleBottom - (fieldTop + FIELD_HEIGHT)).toBeGreaterThanOrEqual(RESULT_START);
});

it("com o teclado aberto, o filtro responde ao primeiro toque", () => {
  const filters = scroll().findAll((node) => node.props.accessibilityLabel === "Exibir filtros");

  expect(filters.length).toBeGreaterThan(0);
  expect(scroll().props.keyboardShouldPersistTaps).toBe("handled");
});

it("com o teclado fechado, o respiro no fim da tela continua o de antes", () => {
  expect(bottomSpace()).toBe(24);
});
