// Folha "Dar acesso" com o teclado aberto (AJUSTE-042): onde cada parte dela fica na tela.
const mockInsets = { top: 24, right: 0, bottom: 48, left: 0 };
jest.mock("react-native-safe-area-context", () => ({ useSafeAreaInsets: () => mockInsets }));

const React = require("react");
const {
  DeviceEventEmitter,
  Modal,
  Platform,
  ScrollView,
  StyleSheet,
  TextInput,
} = require("react-native");
const { act, create } = require("react-test-renderer");
const GrantForm = require("@/features/files/components/GrantForm").default;

// `window` é a altura da janela com o teclado aberto: em parte dos Androids, ela encolhe. `hidden`
// é o que fica atrás do teclado.
const DEVICES = [
  { name: "Android baixo que não encolhe", os: "android", statusBar: 24, window: 640, keyboardTop: 332, hidden: ["confirm", "cancel"] },
  { name: "Android baixo que encolhe", os: "android", statusBar: 24, window: 332, keyboardTop: 332, hidden: ["confirm", "cancel"] },
  { name: "Android comum que não encolhe", os: "android", statusBar: 24, window: 800, keyboardTop: 500, hidden: [] },
  { name: "Android comum que encolhe", os: "android", statusBar: 24, window: 500, keyboardTop: 500, hidden: [] },
  { name: "iPhone com botão", os: "ios", statusBar: 20, window: 667, keyboardTop: 407, hidden: ["cancel"] },
  { name: "iPhone sem botão", os: "ios", statusBar: 59, window: 852, keyboardTop: 516, hidden: [] },
];

const ROLES = ["Administrador", "Colaborador", "Gestor", "Recursos Humanos", "Supervisor"];
const OPTION_HEIGHT = 70;
// A borda e o respiro do cartão, acima da primeira opção e abaixo da última.
const CARD_EDGE = 5;
// As partes da folha, de cima para baixo. A lista tem as cinco opções e as quatro linhas entre
// elas; só ela encolhe quando falta espaço.
const HEIGHTS = {
  handle: 4,
  title: 26,
  tabs: 52,
  hint: 38,
  search: 48,
  list: ROLES.length * OPTION_HEIGHT + 4 + 2 * CARD_EDGE,
  confirm: 48,
  cancel: 48,
};

let renderer;

afterEach(() => {
  act(() => renderer.unmount());
  jest.restoreAllMocks();
});

const styleOf = (node) => StyleSheet.flatten(node.props.style);
const list = () => renderer.root.findByType(ScrollView);
/** A folha branca. Quem a contém é a camada que ocupa a janela inteira. */
const sheet = () =>
  renderer.root.findByType(Modal).findAll((node) => styleOf(node)?.maxHeight)[0];

function render({ os, statusBar }) {
  jest.replaceProperty(Platform, "OS", os);
  mockInsets.top = statusBar;
  act(() => {
    renderer = create(
      <GrantForm
        onClose={() => {}}
        onConfirm={() => {}}
        options={{ roles: ROLES.map((name) => ({ roleCode: name, roleName: name })) }}
        targetName="Contratos"
        visible
      />,
    );
  });
}

/** O aviso de cada sistema: no iPhone, antes de o teclado se mover; no Android, só depois. */
function emitKeyboard({ os, keyboardTop }, action) {
  const name = `keyboard${os === "ios" ? "Will" : "Did"}${action}`;
  act(() => DeviceEventEmitter.emit(name, { endCoordinates: { screenY: keyboardTop, height: 260 } }));
}

function openKeyboard(device) {
  const layout = { x: 0, y: 0, width: 360, height: device.window };
  act(() => sheet().parent.props.onLayout?.({ nativeEvent: { layout } }));
  emitKeyboard(device, "Show");
}

/** Onde cada parte começa e termina na tela, pela conta que o celular faz com a coluna. */
function placeParts(windowHeight) {
  const { gap, maxHeight, paddingBottom, paddingTop } = styleOf(sheet());
  const limit = typeof maxHeight === "number" ? maxHeight : windowHeight * 0.88;
  const names = Object.keys(HEIGHTS);
  const fixed = names.reduce((sum, name) => sum + HEIGHTS[name], 0) - HEIGHTS.list;
  const others = fixed + gap * (names.length - 1) + paddingTop + paddingBottom;
  const listHeight = Math.max(
    styleOf(list()).minHeight ?? 0,
    Math.min(HEIGHTS.list, limit - others),
  );

  let top = windowHeight - Math.min(limit, others + listHeight) + paddingTop;
  return Object.fromEntries(
    names.map((name) => {
      const place = { top, bottom: top + (name === "list" ? listHeight : HEIGHTS[name]) };
      top = place.bottom + gap;
      return [name, place];
    }),
  );
}

it.each(DEVICES)("$name: a busca e uma opção inteira ficam acima do teclado", (device) => {
  render(device);
  openKeyboard(device);

  const parts = placeParts(device.window);
  const hidden = Object.keys(parts).filter((name) => parts[name].bottom > device.keyboardTop);
  expect(hidden).toEqual(device.hidden);
  expect(parts.handle.top).toBeGreaterThanOrEqual(device.statusBar);
  expect(parts.list.bottom - parts.list.top).toBeGreaterThanOrEqual(CARD_EDGE + OPTION_HEIGHT);
});

it("com o teclado aberto, o primeiro toque marca a opção, e o campo não perde o foco", () => {
  const [device] = DEVICES;
  render(device);
  const field = renderer.root.findByType(TextInput).instance;
  openKeyboard(device);

  expect(list().props.keyboardShouldPersistTaps).toBe("handled");
  const option = () =>
    list().findAll((node) => node.props.accessibilityLabel === "Gestor, Perfil")[0];
  act(() => option().props.onPress());

  expect(option().props.accessibilityState.checked).toBe(true);
  // O mesmo campo de antes: se a folha o montasse de novo, o teclado fecharia.
  expect(renderer.root.findByType(TextInput).instance === field).toBe(true);
});

it.each([DEVICES[0], DEVICES[4]])("$name: com o teclado fechado, a folha é a de sempre", (device) => {
  render(device);
  const closed = { gap: 12, maxHeight: "88%", paddingBottom: 48 };
  expect(styleOf(sheet())).toMatchObject(closed);
  expect(styleOf(list())).toEqual({ flexGrow: 0, flexShrink: 1 });

  openKeyboard(device);
  expect(styleOf(sheet())).not.toMatchObject(closed);

  emitKeyboard(device, "Hide");
  expect(styleOf(sheet())).toMatchObject(closed);
  expect(styleOf(list())).toEqual({ flexGrow: 0, flexShrink: 1 });
});
