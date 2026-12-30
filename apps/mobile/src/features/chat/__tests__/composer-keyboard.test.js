// O campo de escrever logo acima do teclado (AJUSTE-039). Aqui, o lugar do espaço do teclado; a
// conta de cada tipo de aparelho está em `components/layout/__tests__/keyboard-spacer.test.js`.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { DeviceEventEmitter, Platform, StyleSheet, Text, TextInput, View } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;

const KEYBOARD = { screenX: 0, screenY: 438, width: 360, height: 294 };
const recording = { attachments: { recorder: React.createElement(Text, null, "Gravando") } };
let renderer;

beforeEach(() => {
  jest.replaceProperty(Platform, "OS", "android");
  // Um app de 780 pontos, com a área segura de baixo (48) reservada por fora do campo.
  Object.defineProperty(View.prototype, "ownerDocument", {
    configurable: true,
    get: () => ({ documentElement: { getBoundingClientRect: () => ({ top: 0, bottom: 780, height: 780 }) } }),
  });
  Object.defineProperty(View.prototype, "getBoundingClientRect", {
    configurable: true,
    value: () => ({ bottom: 732 }),
  });
});

afterEach(() => {
  act(() => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));
  act(() => renderer?.unmount());
  renderer = null;
  delete View.prototype.ownerDocument;
  delete View.prototype.getBoundingClientRect;
  jest.restoreAllMocks();
});

function render(props) {
  act(() => {
    renderer = create(React.createElement(Composer, props));
  });
}

const styleOf = (element) => StyleSheet.flatten(element.props.style);

/** A caixa branca e, logo abaixo dela, o espaço do teclado: nada mais na base da tela. */
function parts() {
  const [box, space, ...others] = renderer.toJSON();
  expect(others).toEqual([]);

  return { box: styleOf(box), space: styleOf(space).height };
}

it.each([
  ["o campo", undefined],
  ["a barra da gravação", recording],
])("%s sobe inteiro com o teclado, com o mesmo espaço de 8 pontos embaixo", (_name, props) => {
  render(props);
  const { box, space } = parts();
  expect(space).toBe(0);
  expect(box.paddingBottom ?? box.paddingVertical).toBe(8);

  act(() => DeviceEventEmitter.emit("keyboardDidShow", { endCoordinates: KEYBOARD }));
  expect(parts()).toEqual({ box, space: 294 });

  act(() => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));
  expect(parts()).toEqual({ box, space: 0 });
});

it("quando a gravação toma o lugar do campo, a barra continua acima do teclado até ele fechar", () => {
  render();
  act(() => DeviceEventEmitter.emit("keyboardDidShow", { endCoordinates: KEYBOARD }));
  act(() => renderer.update(React.createElement(Composer, recording)));

  expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);
  expect(parts().space).toBe(294);
});
