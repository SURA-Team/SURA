/* global __dirname */
// O campo de escrever logo acima do teclado, em cada tipo de aparelho (AJUSTE-039). Parte
// dos Androids encolhe o app quando o teclado abre, e parte não: a conta que serve para um
// esconde o campo ou o joga para o alto da tela no outro. Roda também com o React Compiler,
// que o aplicativo usa e o Jest não aplica.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const path = require("path");
const { transformFileSync } = require("@babel/core");
const React = require("react");
const { act, create } = require("react-test-renderer");
const { DeviceEventEmitter, Dimensions, Platform, StyleSheet, TextInput, View } = require("react-native");
const { SafeAreaFrameContext, SafeAreaInsetsContext } = require("react-native-safe-area-context");
const Composer = require("@/features/chat/components/Composer").default;

const APP_ROOT = path.resolve(__dirname, "../../../..");
const HOOK_ID = "@/hooks/useKeyboardLift";

/** Espaço entre o campo e o teclado (ou a borda de baixo, com ele fechado). */
const GAP = 8;

// `rest` e `open` são o topo e a base do app na tela, com o teclado fechado e aberto.
// `inset` é a área segura de baixo, que o layout do Chat reserva por fora do campo.
// `height` é a altura do teclado como o sistema informa, e `top`, onde ele começa.
const DEVICES = [
  {
    name: "Android que não encolhe o app, com a barra de botões",
    os: "android",
    window: 800,
    rest: [0, 800],
    open: [0, 800],
    inset: 48,
    keyboard: { top: 500, height: 252 },
  },
  {
    name: "Android que não encolhe o app, com a navegação por gestos",
    os: "android",
    window: 800,
    rest: [0, 800],
    open: [0, 800],
    inset: 24,
    keyboard: { top: 500, height: 276 },
  },
  {
    name: "Android que não encolhe o app e informa a janela sem as barras",
    os: "android",
    window: 728,
    rest: [0, 800],
    open: [0, 800],
    inset: 48,
    keyboard: { top: 500, height: 252 },
  },
  {
    name: "Android que encolhe o app",
    os: "android",
    window: 728,
    rest: [24, 752],
    open: [24, 500],
    inset: 0,
    keyboard: { top: 500, height: 252 },
  },
  {
    name: "Android em tela dividida, com o app na metade de baixo",
    os: "android",
    window: 400,
    rest: [400, 800],
    open: [400, 800],
    inset: 48,
    keyboard: { top: 500, height: 252 },
  },
  {
    name: "iPhone sem botão",
    os: "ios",
    window: 844,
    rest: [0, 844],
    open: [0, 844],
    inset: 34,
    keyboard: { top: 508, height: 336 },
  },
  {
    name: "iPhone com botão",
    os: "ios",
    window: 667,
    rest: [0, 667],
    open: [0, 667],
    inset: 0,
    keyboard: { top: 407, height: 260 },
  },
];

/** Compila o arquivo como o aplicativo: com o preset do Expo e o React Compiler. */
function compile(file, replacements = {}) {
  const filename = path.join(APP_ROOT, file);
  const { code } = transformFileSync(filename, {
    cwd: APP_ROOT,
    caller: { name: "metro", platform: "android", supportsReactCompiler: true },
  });
  const module = { exports: {} };
  const requireFromFile = (id) =>
    replacements[id] ?? require(id.startsWith(".") ? path.resolve(path.dirname(filename), id) : id);
  new Function("require", "module", "exports", code)(requireFromFile, module, module.exports);

  return { code, exports: module.exports };
}

const builds = { "sem o compilador": { Composer } };
let compiledCodes;

// Fora do teste: a frio, compilar e carregar passa do limite dele.
beforeAll(() => {
  const hook = compile("src/hooks/useKeyboardLift.js");
  const composer = compile("src/features/chat/components/Composer/index.jsx", { [HOOK_ID]: hook.exports });
  compiledCodes = [hook.code, composer.code];
  builds["com o React Compiler"] = { Composer: composer.exports.default };
}, 120000);

const initialDimensions = { window: Dimensions.get("window"), screen: Dimensions.get("screen") };
let renderer;
let rootHeight;

beforeEach(() => {
  // A raiz do app, que o campo mede no aviso do teclado.
  Object.defineProperty(View.prototype, "ownerDocument", {
    configurable: true,
    get: () => ({ documentElement: { getBoundingClientRect: () => ({ height: rootHeight }) } }),
  });
});

afterEach(() => {
  act(() => DeviceEventEmitter.emit("keyboardDidHide", { endCoordinates: { height: 0 } }));
  act(() => renderer?.unmount());
  act(() => Dimensions.set(initialDimensions));
  renderer = null;
  delete View.prototype.ownerDocument;
  jest.restoreAllMocks();
});

const heightOf = ([top, bottom]) => bottom - top;

/** O campo dentro das áreas seguras do aparelho, com a moldura do app em `frameHeight`. */
function elementOf(build, device, frameHeight, props = {}) {
  return React.createElement(
    SafeAreaFrameContext.Provider,
    { value: { x: 0, y: 0, width: 390, height: frameHeight } },
    React.createElement(
      SafeAreaInsetsContext.Provider,
      { value: { top: 0, right: 0, bottom: device.inset, left: 0 } },
      React.createElement(builds[build].Composer, props),
    ),
  );
}

function use(device) {
  jest.replaceProperty(Platform, "OS", device.os);
  const size = { width: 390, height: device.window, scale: 3, fontScale: 1 };
  act(() => Dimensions.set({ window: size, screen: size }));
  rootHeight = heightOf(device.rest);
}

function render(build, device, frameHeight = heightOf(device.rest), props) {
  act(() => {
    renderer = create(elementOf(build, device, frameHeight, props));
  });
}

/** A moldura da área segura chega depois do aviso do teclado. */
function updateFrame(build, device, frameHeight) {
  act(() => renderer.update(elementOf(build, device, frameHeight)));
}

function openKeyboard({ top, height }) {
  const event = { endCoordinates: { screenX: 0, screenY: top, width: 390, height } };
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

const paddingBottom = () => StyleSheet.flatten(renderer.toJSON().props.style).paddingBottom;
/** Onde o campo termina na tela: a base do app, sem a área segura nem o espaço de baixo. */
const fieldBottom = (device, [, bottom]) => bottom - device.inset - paddingBottom();

describe.each(["sem o compilador", "com o React Compiler"])("campo de escrever e teclado, %s", (build) => {
  describe.each(DEVICES)("$name", (device) => {
    it("fica logo acima do teclado, sem passar por outro lugar, e volta ao fechar", () => {
      use(device);
      render(build, device);
      expect(fieldBottom(device, device.rest)).toBe(device.rest[1] - device.inset - GAP);

      rootHeight = heightOf(device.open);
      openKeyboard(device.keyboard);
      expect(fieldBottom(device, device.open)).toBe(device.keyboard.top - GAP);

      updateFrame(build, device, heightOf(device.open));
      expect(fieldBottom(device, device.open)).toBe(device.keyboard.top - GAP);

      rootHeight = heightOf(device.rest);
      closeKeyboard();
      updateFrame(build, device, heightOf(device.rest));
      expect(fieldBottom(device, device.rest)).toBe(device.rest[1] - device.inset - GAP);
    });

    it("abre no lugar certo com o teclado já aberto", () => {
      use(device);
      rootHeight = heightOf(device.open);
      openKeyboard(device.keyboard);
      render(build, device, heightOf(device.open));

      expect(fieldBottom(device, device.open)).toBe(device.keyboard.top - GAP);
    });

    it("acompanha o teclado que muda de altura aberto, como ao trocar para os emojis", () => {
      use(device);
      render(build, device);
      const shrinks = heightOf(device.open) !== heightOf(device.rest);
      for (const taller of [0, 40, -30]) {
        const top = device.keyboard.top - taller;
        const open = shrinks ? [device.open[0], top] : device.open;
        rootHeight = heightOf(open);
        openKeyboard({ top, height: device.keyboard.height + taller });

        expect(fieldBottom(device, open)).toBe(top - GAP);
      }
    });
  });

  const [keepsSize, , , shrinks] = DEVICES;

  it("sem a medida da raiz, a área segura corrige no aparelho que encolhe o app", () => {
    delete View.prototype.ownerDocument;
    use(shrinks);
    render(build, shrinks);
    openKeyboard(shrinks.keyboard);
    updateFrame(build, shrinks, heightOf(shrinks.open));

    expect(fieldBottom(shrinks, shrinks.open)).toBe(shrinks.keyboard.top - GAP);
  });

  it("com o teclado flutuante, que não cobre a base, não sobe", () => {
    use(keepsSize);
    render(build, keepsSize);
    openKeyboard({ top: 800, height: -48 });

    expect(paddingBottom()).toBe(GAP);
  });

  it("a barra da gravação de áudio também fica logo acima do teclado", () => {
    use(keepsSize);
    render(build, keepsSize, undefined, { attachments: { recorder: React.createElement(View) } });
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);

    openKeyboard(keepsSize.keyboard);
    expect(fieldBottom(keepsSize, keepsSize.open)).toBe(keepsSize.keyboard.top - GAP);
  });
});

// Sem isto, a metade compilada passaria mesmo com o compilador desligado.
it("compila o campo e o gancho com o React Compiler", () => {
  for (const code of compiledCodes) expect(code).toContain("react/compiler-runtime");
});
