/* global __dirname */
// O espaço do teclado em cada tipo de aparelho (AJUSTE-039). Parte dos Androids encolhe o app
// quando o teclado abre, e parte não, e o que o sistema informa também muda: a conta que serve
// para um deixa o campo atrás do teclado, ou no alto da tela, em outro. Roda também com o React
// Compiler, que o aplicativo usa e o Jest não aplica.
const path = require("path");
const { transformFileSync } = require("@babel/core");
const React = require("react");
const { act, create } = require("react-test-renderer");
const { DeviceEventEmitter, Dimensions, Platform, StyleSheet, View } = require("react-native");
const KeyboardSpacer = require("../KeyboardSpacer").default;

const APP_ROOT = path.resolve(__dirname, "../../../..");

// Posições na tela do aparelho. `root` é o app inteiro, e `column`, onde termina a tela que tem o
// espaço, já sem a área segura de baixo. `origin` é o ponto da tela de onde o sistema conta as
// posições do app. `keyboard` é o que o sistema informa. As duas primeiras foram lidas em celulares.
const DEVICES = [
  {
    name: "Expo Go no Android 12: encolhe o app inteiro e conta as posições a partir da barra de status",
    os: "android",
    screen: 813.7,
    window: 774.3,
    origin: 39.4,
    rest: { root: [0, 813.7], column: 813.7 },
    open: { root: [0, 474.3], column: 474.3 },
    keyboard: { screenY: 474.3, height: 339.4 },
  },
  {
    name: "Expo Go no Android 17: não encolhe o app, mas a área segura de baixo inclui o teclado",
    os: "android",
    screen: 780,
    window: 697.7,
    origin: 34.3,
    rest: { root: [0, 780], column: 732 },
    open: { root: [0, 780], column: 438 },
    keyboard: { screenY: 438, height: 294 },
  },
  {
    name: "Android que encolhe o app, desenhado abaixo da barra de status",
    os: "android",
    screen: 804,
    window: 716,
    origin: 40,
    rest: { root: [40, 756], column: 756 },
    open: { root: [40, 468], column: 468 },
    keyboard: { screenY: 468, height: 288 },
  },
  {
    name: "Expo Go no Android 17, com a área segura de baixo sem o teclado",
    os: "android",
    screen: 780,
    window: 697.7,
    origin: 34.3,
    rest: { root: [0, 780], column: 732 },
    open: { root: [0, 780], column: 732 },
    keyboard: { screenY: 438, height: 294 },
  },
  {
    name: "Android que não encolhe, com a barra de botões",
    os: "android",
    screen: 780,
    window: 780,
    origin: 0,
    rest: { root: [0, 780], column: 732 },
    open: { root: [0, 780], column: 732 },
    keyboard: { screenY: 438, height: 294 },
  },
  {
    name: "Android que não encolhe, com a navegação por gestos",
    os: "android",
    screen: 800,
    window: 800,
    origin: 0,
    rest: { root: [0, 800], column: 776 },
    open: { root: [0, 800], column: 776 },
    keyboard: { screenY: 500, height: 276 },
  },
  {
    name: "Android em tela dividida, com o app embaixo",
    os: "android",
    screen: 800,
    window: 400,
    origin: 400,
    rest: { root: [400, 800], column: 752 },
    open: { root: [400, 800], column: 752 },
    keyboard: { screenY: 500, height: 252 },
  },
  {
    name: "Android em tela dividida, com o app em cima e um pedaço atrás do teclado",
    os: "android",
    screen: 800,
    window: 560,
    origin: 0,
    rest: { root: [0, 560], column: 560 },
    open: { root: [0, 560], column: 560 },
    keyboard: { screenY: 500, height: 60 },
  },
  {
    name: "iPhone sem botão",
    os: "ios",
    screen: 844,
    window: 844,
    origin: 0,
    rest: { root: [0, 844], column: 810 },
    open: { root: [0, 844], column: 810 },
    keyboard: { screenY: 508, height: 336 },
  },
  {
    name: "iPhone com botão",
    os: "ios",
    screen: 667,
    window: 667,
    origin: 0,
    rest: { root: [0, 667], column: 667 },
    open: { root: [0, 667], column: 667 },
    keyboard: { screenY: 407, height: 260 },
  },
];
const [shrinks] = DEVICES;
const keepsSize = DEVICES.find(({ name }) => name === "Android que não encolhe, com a barra de botões");
const iphone = DEVICES.find(({ os }) => os === "ios");

/** Compila o arquivo como o aplicativo: com o preset do Expo e o React Compiler. */
function compile(file) {
  const { code } = transformFileSync(path.join(APP_ROOT, file), {
    cwd: APP_ROOT,
    caller: { name: "metro", platform: "android", supportsReactCompiler: true },
  });
  const module = { exports: {} };
  new Function("require", "module", "exports", code)(require, module, module.exports);

  return { code, exports: module.exports };
}

const builds = { "sem o compilador": KeyboardSpacer };
let compiledCode;

// Fora do teste: a frio, compilar passa do limite de tempo dele.
beforeAll(() => {
  const compiled = compile("src/components/layout/KeyboardSpacer/index.jsx");
  compiledCode = compiled.code;
  builds["com o React Compiler"] = compiled.exports.default;
}, 120000);

const initialDimensions = { window: Dimensions.get("window"), screen: Dimensions.get("screen") };
let renderer;
let origin;
let place;

const spaceHeight = () => StyleSheet.flatten(renderer.toJSON().props.style).height;
/** Onde termina o que vem logo acima do espaço, como o campo de escrever do Chat. */
const fieldBottom = () => place.column - spaceHeight();
const rectOf = (top, bottom) => ({ top: top - origin, bottom: bottom - origin, height: bottom - top });

beforeEach(() => {
  // As duas medidas que o componente pede ao sistema: o app inteiro e ele mesmo.
  Object.defineProperty(View.prototype, "ownerDocument", {
    configurable: true,
    get: () => ({ documentElement: { getBoundingClientRect: () => rectOf(...place.root) } }),
  });
  Object.defineProperty(View.prototype, "getBoundingClientRect", {
    configurable: true,
    value: () => rectOf(fieldBottom(), place.column),
  });
});

afterEach(() => {
  act(() => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));
  act(() => renderer?.unmount());
  act(() => Dimensions.set(initialDimensions));
  renderer = null;
  delete View.prototype.ownerDocument;
  delete View.prototype.getBoundingClientRect;
  jest.restoreAllMocks();
});

function use(device) {
  jest.replaceProperty(Platform, "OS", device.os);
  const size = { width: 390, scale: 3, fontScale: 1 };
  act(() =>
    Dimensions.set({ window: { ...size, height: device.window }, screen: { ...size, height: device.screen } }),
  );
  origin = device.origin;
  place = device.rest;
}

/** O sistema avisa a cada mudança de lugar, e a altura nova do espaço também é uma. */
function move(next = place) {
  place = next;
  for (let turn = 0; turn < 3; turn += 1) {
    act(() => renderer.root.findByType(View).props.onLayout({ nativeEvent: { layout: {} } }));
  }
}

function render(build) {
  act(() => {
    renderer = create(React.createElement(builds[build]));
  });
  move();
}

function openKeyboard(keyboard) {
  const event = { endCoordinates: { screenX: 0, width: 390, ...keyboard } };
  act(() => {
    if (Platform.OS === "ios") DeviceEventEmitter.emit("keyboardWillShow", event);
    DeviceEventEmitter.emit("keyboardDidShow", event);
  });
}

function closeKeyboard() {
  act(() => {
    if (Platform.OS === "ios") DeviceEventEmitter.emit("keyboardWillHide", { endCoordinates: { height: 0 } });
    DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } });
  });
}

describe.each(["sem o compilador", "com o React Compiler"])("KeyboardSpacer, %s", (build) => {
  describe.each(DEVICES)("$name", (device) => {
    it("o que está acima termina onde o teclado começa, e volta à base ao fechar", () => {
      use(device);
      render(build);
      expect(fieldBottom()).toBe(device.rest.column);

      // O teclado avisa com o app já encolhido, mas antes das telas.
      place = { ...device.rest, root: device.open.root };
      openKeyboard(device.keyboard);
      move(device.open);
      expect(fieldBottom()).toBeCloseTo(device.keyboard.screenY);

      place = device.rest;
      closeKeyboard();
      move();
      expect(fieldBottom()).toBe(device.rest.column);
    });

    it("também quando a tela muda de lugar antes do aviso do teclado", () => {
      use(device);
      render(build);
      move(device.open);
      openKeyboard(device.keyboard);
      move();

      expect(fieldBottom()).toBeCloseTo(device.keyboard.screenY);
    });

    it("também na tela que abre com o teclado já aberto", () => {
      use(device);
      place = device.open;
      openKeyboard(device.keyboard);
      render(build);

      expect(fieldBottom()).toBeCloseTo(device.keyboard.screenY);
    });

    it("acompanha o teclado que muda de altura aberto, como ao trocar para os emojis", () => {
      use(device);
      render(build);
      for (const taller of [0, 40, -30]) {
        const screenY = device.keyboard.screenY - taller;
        const follow = (bottom) => (bottom === device.keyboard.screenY ? screenY : bottom);
        place = { root: device.open.root.map(follow), column: follow(device.open.column) };
        openKeyboard({ screenY, height: device.keyboard.height + taller });
        move();

        expect(fieldBottom()).toBeCloseTo(screenY);
      }
    });
  });

  it("no aparelho que encolhe o app, não pisca no alto da tela enquanto a tela não encolhe", () => {
    use(shrinks);
    render(build);
    place = { ...shrinks.rest, root: shrinks.open.root };
    openKeyboard(shrinks.keyboard);

    expect(spaceHeight()).toBe(0);
  });

  it("no iPhone, sobe e desce junto com o teclado, sem esperar o fim da animação", () => {
    use(iphone);
    render(build);
    act(() => DeviceEventEmitter.emit("keyboardWillShow", { endCoordinates: iphone.keyboard }));
    expect(fieldBottom()).toBe(iphone.keyboard.screenY);

    act(() => DeviceEventEmitter.emit("keyboardWillHide", { endCoordinates: { height: 0 } }));
    expect(spaceHeight()).toBe(0);
  });

  it("no iPhone, a tela que abre enquanto o teclado fecha não guarda o espaço dele", () => {
    use(iphone);
    openKeyboard(iphone.keyboard);
    act(() => DeviceEventEmitter.emit("keyboardWillHide", { endCoordinates: { height: 0 } }));
    render(build);
    act(() => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));

    expect(spaceHeight()).toBe(0);
  });

  it("com o teclado flutuante, que não cobre a base, não ocupa nada", () => {
    use(keepsSize);
    render(build);
    openKeyboard({ screenY: 732, height: -48 });

    expect(spaceHeight()).toBe(0);
  });

  it("uma diferença de menos de um ponto entre duas medidas não muda a altura", () => {
    use(keepsSize);
    render(build);
    openKeyboard(keepsSize.keyboard);
    move({ ...keepsSize.open, column: keepsSize.open.column - 0.4 });

    expect(spaceHeight()).toBe(keepsSize.keyboard.height);
  });
});

// Sem isto, a metade compilada passaria mesmo com o compilador desligado.
it("compila o componente com o React Compiler", () => {
  expect(compiledCode).toContain("react/compiler-runtime");
});
