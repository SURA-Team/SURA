// As margens da área segura, sem o teclado (AJUSTE-039). Os números são de um Samsung com Android
// 17 no Expo Go: a margem de baixo passa de 48 para 342 pontos quando o teclado, de 294, abre.
const React = require("react");
const { act, create } = require("react-test-renderer");
const { SafeAreaInsetsContext, useSafeAreaInsets } = require("react-native-safe-area-context");
const SystemInsetsProvider = require("../SystemInsetsProvider").default;

const CLOSED = { top: 34, right: 0, bottom: 48, left: 0 };
const WITH_KEYBOARD = { ...CLOSED, bottom: 342 };
let renderer;

function Screen() {
  return React.createElement("insets", useSafeAreaInsets());
}
const screen = React.createElement(Screen);

function show(insets) {
  const element = React.createElement(
    SafeAreaInsetsContext.Provider,
    { value: insets },
    React.createElement(SystemInsetsProvider, null, screen),
  );
  act(() => {
    if (renderer) renderer.update(element);
    else renderer = create(element);
  });

  return renderer.root.findByType("insets").props;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("com o teclado aberto, a margem de baixo continua a da barra de navegação", () => {
  expect(show(CLOSED)).toEqual(CLOSED);
  expect(show(WITH_KEYBOARD)).toEqual(CLOSED);
  expect(show(CLOSED)).toEqual(CLOSED);
});

it("também com um teclado baixo, de 120 pontos", () => {
  show(CLOSED);

  expect(show({ ...CLOSED, bottom: 168 })).toEqual(CLOSED);
});

it("o resto das margens segue o sistema, também com o teclado aberto", () => {
  show(CLOSED);

  expect(show({ ...WITH_KEYBOARD, top: 0, left: 40 })).toEqual({ ...CLOSED, top: 0, left: 40 });
});

it.each([
  ["a barra de botões do Android", 48],
  ["a navegação por gestos", 24],
  ["o iPhone sem botão", 34],
  ["o app que encolhe com o teclado", 0],
])("não mexe na margem de %s", (_name, bottom) => {
  show(CLOSED);

  expect(show({ ...CLOSED, bottom })).toEqual({ ...CLOSED, bottom });
});

it("a tela que abre com o teclado já aberto não reserva o espaço dele", () => {
  expect(show(WITH_KEYBOARD).bottom).toBe(0);
  expect(show(CLOSED).bottom).toBe(48);
});
