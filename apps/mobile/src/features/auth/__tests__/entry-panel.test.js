// Topo azul e painel claro das telas de entrada (AJUSTE-032; frames AUTH 01, 02 e
// 04.1 e USR 17.08).
let mockInsets = { top: 0, right: 0, bottom: 0, left: 0 };

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("expo-linear-gradient", () => ({ LinearGradient: "LinearGradient" }));
jest.mock("react-native-safe-area-context", () => ({
  SafeAreaView: ({ children }) => children,
  useSafeAreaInsets: () => mockInsets,
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return React.forwardRef(function MockScrollView({ children }, ref) {
    React.useImperativeHandle(ref, () => ({ scrollTo: jest.fn() }));
    return React.createElement(View, null, children);
  });
});
jest.mock("@/hooks/useHardwareBack", () => jest.fn());
jest.mock("@/features/auth/components/LoginScreen", () => "LoginScreen");
jest.mock("@/features/auth/components/ForgotPasswordScreen", () => "ForgotPasswordScreen");
jest.mock("@/features/auth/components/VerifyResetCodeScreen", () => "VerifyResetCodeScreen");
jest.mock("@/features/auth/components/ResetNewPasswordScreen", () => "ResetNewPasswordScreen");
jest.mock("@/features/auth/components/ContactSupportScreen", () => "ContactSupportScreen");

const React = require("react");
const { AccessibilityInfo, Animated, StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const ScreenBackground = require("@/components/layout/ScreenBackground").default;
const AuthFlow = require("@/features/auth/components/AuthFlow").default;
const HelpScreen = require("@/features/auth/components/HelpScreen").default;
const LoginPanel = require("@/features/auth/components/LoginPanel").default;
const FirstAccessLayout = require("@/features/first-access/components/FirstAccessLayout").default;
const BrandHeader = require("@/features/landing/components/BrandHeader").default;
const { colors } = require("@/theme");

const noop = () => {};

let renderer;

async function render(Component, props = {}) {
  await act(async () => {
    renderer = create(React.createElement(Component, props));
  });
}

async function update(Component, props) {
  await act(async () => renderer.update(React.createElement(Component, props)));
}

const flat = (node) => StyleSheet.flatten(node.props.style) ?? {};
const byTestId = (testID) =>
  renderer.root.find((node) => node.props.testID === testID && typeof node.type === "string");

beforeEach(() => {
  mockInsets = { top: 0, right: 0, bottom: 0, left: 0 };
});

afterEach(() => {
  act(() => renderer?.unmount());
  jest.restoreAllMocks();
});

describe("degradê do fundo", () => {
  const SCREEN = { width: 390, height: 870 };

  /** Onde o ponto cai no degradê: o celular usa `start` e `end`; o navegador, só o ângulo. */
  function positionOnPhone({ start, end }, x, y) {
    const [dx, dy] = [(end.x - start.x) * SCREEN.width, (end.y - start.y) * SCREEN.height];
    const [px, py] = [x - start.x * SCREEN.width, y - start.y * SCREEN.height];
    return (px * dx + py * dy) / (dx * dx + dy * dy);
  }

  function positionOnWeb({ start, end }, x, y) {
    const angle = Math.atan2((end.y - start.y) * SCREEN.height, (end.x - start.x) * SCREEN.width);
    const [ux, uy] = [Math.cos(angle), Math.sin(angle)];
    const length = Math.abs(SCREEN.width * ux) + Math.abs(SCREEN.height * uy);
    return 0.5 + ((x - SCREEN.width / 2) * ux + (y - SCREEN.height / 2) * uy) / length;
  }

  function colorAt({ colors: stops, locations }, position) {
    const rgb = stops.map((hex) => [1, 3, 5].map((index) => parseInt(hex.slice(index, index + 2), 16)));
    if (position <= locations[0]) return rgb[0];
    const next = locations.findIndex((location) => position <= location);
    if (next === -1) return rgb.at(-1);
    const share = (position - locations[next - 1]) / (locations[next] - locations[next - 1]);
    return rgb[next].map((channel, index) => rgb[next - 1][index] + (channel - rgb[next - 1][index]) * share);
  }

  // Cores lidas na imagem dos frames, em x e y.
  const FRAMES = [
    ["Entrada (AUTH 01)", "screen", [
      [2, 2, [23, 12, 99]],
      [387, 2, [30, 16, 121]],
      [130, 300, [35, 18, 136]],
      [2, 867, [29, 15, 117]],
      [387, 867, [18, 8, 79]],
    ]],
    ["topo das telas com painel (AUTH 02)", "screenWithPanel", [
      [2, 2, [23, 12, 99]],
      [387, 2, [30, 15, 120]],
      [200, 40, [35, 18, 137]],
      [2, 110, [34, 18, 132]],
      [387, 110, [18, 8, 79]],
    ]],
  ];

  it.each(FRAMES)("%s: mesmas cores do frame, no celular e no navegador", (_name, gradient, points) => {
    for (const positionOf of [positionOnPhone, positionOnWeb]) {
      for (const [x, y, expected] of points) {
        const color = colorAt(colors.gradients[gradient], positionOf(colors.gradients[gradient], x, y));
        color.forEach((channel, index) => expect(Math.abs(channel - expected[index])).toBeLessThan(4));
      }
    }
  });

  it("o topo das telas com painel é igual em qualquer altura de tela, sem emenda embaixo", async () => {
    await render(ScreenBackground, { hasPanel: true });
    const layer = byTestId("panel-background");
    const gradient = layer.findByType("LinearGradient");

    expect(flat(gradient)).toMatchObject({ top: 0, height: 870 });
    expect(flat(layer)).toMatchObject({ top: 0, bottom: 0, backgroundColor: gradient.props.colors.at(-1) });
    for (const x of [0, SCREEN.width]) {
      expect(positionOnPhone(gradient.props, x, 870)).toBeGreaterThan(gradient.props.locations.at(-1));
    }
  });
});

describe("troca do fundo quando a Entrada vira login", () => {
  // O valor animado está na peça `Animated.View`, e não na `View` que ela desenha.
  const opacity = () => {
    const [layer] = renderer.root.findAll((node) => node.props.testID === "panel-background");
    return flat(layer).opacity.__getValue();
  };

  it("a Entrada começa com o desenho dela, e o cadastro, já com o do painel", async () => {
    await render(ScreenBackground);
    expect(opacity()).toBe(0);

    act(() => renderer.unmount());
    await render(FirstAccessLayout);
    expect(opacity()).toBe(1);
  });

  it("acompanha o painel, no mesmo tempo e no mesmo ritmo, ao subir e ao descer", async () => {
    const timing = jest.spyOn(Animated, "timing");
    const motions = async (Component, propsFor) => {
      await render(Component, propsFor(false));
      const calls = [];
      for (const isOpen of [true, false]) {
        timing.mockClear();
        await update(Component, propsFor(isOpen));
        const [, { duration, easing }] = timing.mock.calls.at(-1);
        calls.push({ duration, middle: easing(0.5) });
      }
      act(() => renderer.unmount());
      return calls;
    };

    const panel = await motions(LoginPanel, (visible) => ({ visible, onBack: noop }));
    const background = await motions(ScreenBackground, (hasPanel) => ({ hasPanel }));

    expect(panel.map(({ duration }) => duration)).toEqual([420, 300]);
    expect(background).toEqual(panel);
  });

  it("com \"reduzir movimento\" ligado, troca direto", async () => {
    jest.spyOn(AccessibilityInfo, "isReduceMotionEnabled").mockResolvedValue(true);
    await render(ScreenBackground, { hasPanel: false });
    const timing = jest.spyOn(Animated, "timing");

    await update(ScreenBackground, { hasPanel: true });
    expect(opacity()).toBe(1);

    await update(ScreenBackground, { hasPanel: false });
    expect(opacity()).toBe(0);
    expect(timing).not.toHaveBeenCalled();
  });
});

describe("posição do painel do login", () => {
  // 20 acima da marca e 36 abaixo; a marca tem 49 com a letra no tamanho normal.
  it.each([
    ["sem área segura", 0, undefined, 105],
    ["com a barra do celular", 47, undefined, 152],
    ["com a letra grande do sistema", 47, 98, 201],
  ])("começa logo abaixo da marca, %s", async (_name, top, brandHeight, expected) => {
    mockInsets = { ...mockInsets, top };
    await render(AuthFlow, { visible: true, brandHeight, onClose: noop });

    expect(flat(byTestId("login-panel"))).toMatchObject({ position: "absolute", top: expected, bottom: 0 });
  });

  it("no cadastro, a marca tem o mesmo espaço em volta", async () => {
    await render(FirstAccessLayout);

    const header = renderer.root.findByType(BrandHeader).parent;
    expect(flat(header)).toMatchObject({ paddingTop: 20, paddingBottom: 36 });
  });
});

describe("borda de cima do painel", () => {
  it.each([
    ["login", LoginPanel, { visible: true, onBack: noop }],
    ["cadastro", FirstAccessLayout, { onBack: noop }],
  ])("%s: linha em degradê e sombra, fora do toque e da leitura de tela", async (_name, Component, props) => {
    await render(Component, props);
    const line = byTestId("panel-edge");

    expect(flat(line)).toMatchObject({ position: "absolute", top: 0, left: 0, right: 0, height: 3 });
    expect(line.props).toMatchObject({
      colors: [
        "rgba(79, 74, 214, 0)",
        "rgba(79, 74, 214, 0.65)",
        "rgba(74, 129, 235, 0.325)",
        "rgba(69, 184, 255, 0)",
      ],
      locations: [0, 0.5, 0.75, 1],
      pointerEvents: "none",
      accessibilityElementsHidden: true,
      importantForAccessibility: "no-hide-descendants",
    });
    const panel = renderer.root.find(
      (node) => typeof node.type === "string" && flat(node).borderTopLeftRadius === 28,
    );
    expect(panel.findAll((node) => node === line)).toHaveLength(1);
    expect(flat(panel)).toMatchObject({
      borderTopRightRadius: 28,
      overflow: "hidden",
      boxShadow: "0px -8px 28px rgba(10, 5, 56, 0.16)",
    });
  });
});

it("\"Rede Andrade\" fica mais apagado só nas telas com painel", async () => {
  const name = () =>
    flat(renderer.root.findAllByType(Text).find((node) => node.props.children === "Rede Andrade"));

  await render(BrandHeader);
  expect(name().color).toBe("#DEDDFE");
  expect(name().opacity ?? 1).toBe(1);

  await update(BrandHeader, { showSecureAccess: true });
  expect(name()).toMatchObject({ color: "#DEDDFE", opacity: 0.78 });
});

it("na ajuda, o cartão do suporte tem borda lilás e fica a 24 da lista (AUTH 04.1)", async () => {
  await render(HelpScreen);
  const card = renderer.root.find(
    (node) => typeof node.type === "string" && flat(node).borderRadius === 20 && flat(node).padding === 20,
  );
  const screen = renderer.root.findAll((node) => typeof node.type === "string")[0];

  expect(flat(card)).toMatchObject({ borderWidth: 1, borderColor: "#DEDDFE", backgroundColor: "#F1F0FF" });
  expect(flat(screen).gap + flat(card).marginTop).toBe(24);
});
