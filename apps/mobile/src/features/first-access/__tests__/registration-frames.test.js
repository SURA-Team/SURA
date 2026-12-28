// Aparência das telas do primeiro acesso (AJUSTE-014; frames USR 17.01, 17.08,
// 17.12, 17.17 e 17.20).
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("expo-linear-gradient", () => ({ LinearGradient: "LinearGradient" }));
jest.mock("react-native-safe-area-context", () => ({
  SafeAreaView: ({ children }) => children,
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return React.forwardRef(function MockScrollView({ children }, ref) {
    React.useImperativeHandle(ref, () => ({ scrollTo: jest.fn() }));
    return React.createElement(View, null, children);
  });
});
jest.mock("@/hooks/useKeyboardAwareInput", () => (_ref, onFocus) => onFocus);
jest.mock("@/components/ui/OptionSheet", () => "OptionSheet");

const React = require("react");
const { StyleSheet, Text, TextInput, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const FirstAccessLayout = require("../components/FirstAccessLayout").default;
const RegistrationAddressStep = require("../components/RegistrationAddressStep").default;
const RegistrationDone = require("../components/RegistrationDone").default;
const RegistrationPhotoStep = require("../components/RegistrationPhotoStep").default;
const RegistrationProgress = require("../components/RegistrationProgress").default;
const RegistrationReview = require("../components/RegistrationReview").default;

const VALUES = {
  firstName: "Marina",
  lastName: "Souza",
  cpf: "529.982.247-25",
  phone: "(41) 98765-4321",
  postalCode: "80010-000",
  state: "PR",
  city: "Curitiba",
  street: "Rua XV de Novembro",
  number: "1200",
  complement: "",
  district: "Centro",
};
const noop = () => {};

let renderer;

async function render(Component, props = {}) {
  await act(async () => {
    renderer = create(React.createElement(Component, props));
  });
}

const flat = (node) => StyleSheet.flatten(node.props.style) ?? {};
const views = () => renderer.root.findAll((node) => node.type === "View");
const icons = (name) => renderer.root.findAll((node) => node.props.name === name && node.props.size);
const text = (content) =>
  renderer.root.findAllByType(Text).find((node) => [].concat(node.props.children).join("") === content);
const byTestId = (testID) =>
  renderer.root.find((node) => node.props.testID === testID && typeof node.type === "string");
const button = (label) =>
  renderer.root.find(
    (node) => node.props.accessibilityLabel === label && typeof node.type === "string",
  );

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("Endereço (USR 17.08)", () => {
  const renderFound = () =>
    render(RegistrationAddressStep, {
      values: VALUES,
      errors: {},
      lookupState: "found",
      lockedFields: ["state", "city", "street", "district"],
      onChange: noop,
    });

  it("os quatro campos travados têm cadeado, fundo claro e texto cinza", async () => {
    await renderFound();

    for (const value of ["Paraná", "Curitiba", "Rua XV de Novembro", "Centro"]) {
      const input = renderer.root
        .findAllByType(TextInput)
        .find((node) => node.props.value === value);
      const box = input.parent;

      // Com `minWidth: 0`, o campo estreito não empurra o cadeado para fora.
      expect(flat(input)).toMatchObject({ color: "#4D5461", minWidth: 0 });
      expect(flat(box)).toMatchObject({
        backgroundColor: "#F9FAFB",
        borderColor: "#E5E7EA",
        borderWidth: 1.5,
      });
      const [lock] = box.findAll((node) => node.props.name === "lock");
      expect(lock.props).toMatchObject({ size: 24, color: "#000000" });
    }
  });

  it("\"Endereço encontrado.\" aparece em verde e sem ícone", async () => {
    await renderFound();

    expect(flat(text("Endereço encontrado.")).color).toBe("#2E7D4F");
    expect(icons("check")).toHaveLength(0);
  });
});

describe("Foto de perfil (USR 17.12)", () => {
  it("o círculo tem 120, com a câmera de 32", async () => {
    await render(RegistrationPhotoStep, { photoState: "empty", onPick: noop, onSkip: noop });

    const circle = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Sem foto de perfil" && typeof node.type === "string",
    );
    expect(flat(circle)).toMatchObject({ width: 120, height: 120, borderRadius: 60, borderWidth: 1 });
    expect(icons("camera")[0].props.size).toBe(32);
  });

  it("\"Pular por agora\" tem 48 de altura e letra 16", async () => {
    await render(RegistrationPhotoStep, { photoState: "empty", onPick: noop, onSkip: noop });

    expect(flat(button("Pular por agora")).height).toBe(48);
    expect(flat(text("Pular por agora")).fontSize).toBe(16);
  });
});

describe("Revisão (USR 17.17)", () => {
  const renderReview = () =>
    render(RegistrationReview, { values: VALUES, email: "marina.souza@exemplo.com", onEdit: noop });

  it("são três cartões separados por 20, com 12 entre as linhas e sem sombra", async () => {
    await renderReview();

    const cards = views().filter((node) => flat(node).borderRadius === 16);
    expect(cards).toHaveLength(3);
    for (const card of cards) {
      expect(flat(card)).toMatchObject({ gap: 12, padding: 16, borderWidth: 1, borderColor: "#E3E5EB" });
      expect(flat(card).shadowColor).toBeUndefined();
    }
    expect(flat(views()[0]).gap).toBe(20);
  });

  it("o valor que não cabe ao lado desce, sem partir \"E-mail de acesso\"", async () => {
    await renderReview();

    const rows = views().filter((node) => flat(node).flexWrap === "wrap");
    expect(rows).toHaveLength(8);
    expect(flat(text("E-mail de acesso")).flexShrink).toBeUndefined();
  });

  it("\"Editar\" tem 44 de toque e, sem foto, as iniciais são brancas de 18", async () => {
    await renderReview();

    const edits = renderer.root.findAll(
      (node) => /^Editar /.test(node.props.accessibilityLabel ?? "") && node.props.hitSlop,
    );
    expect(edits.length).toBeGreaterThanOrEqual(3);
    for (const edit of edits) expect(edit.props.hitSlop).toBe(12);
    expect(flat(text("MS"))).toMatchObject({ fontSize: 18, color: "#FFFFFF" });
  });
});

describe("Conta criada (USR 17.20)", () => {
  it("o aviso tem cantos de 16, borda lilás e letra média de 13", async () => {
    await render(RegistrationDone);

    const note = byTestId("registration-done-note");
    expect(flat(note)).toMatchObject({
      borderRadius: 16,
      borderColor: "#C7BFFF",
      backgroundColor: "#F0EDFF",
    });
    expect(
      flat(text("Se você enviou uma foto de perfil, ela passa por uma verificação rápida.")),
    ).toMatchObject({ fontFamily: "Inter_500Medium", fontSize: 13, color: "#291C7A" });
    expect(icons("info")[0].props.color).toBe("#291C7A");
  });
});

describe("etapas e rodapé (USR 17.01)", () => {
  it("as barras têm 5 de altura e 8 entre elas", async () => {
    await render(RegistrationProgress, { currentStep: 1, furthestStep: 1, onStepPress: noop });

    const bars = views().filter((node) => flat(node).height === 5);
    expect(bars.map((bar) => flat(bar).backgroundColor)).toEqual([
      "#4A45C0",
      "#4A45C0",
      "#E3E5EB",
      "#E3E5EB",
    ]);
    expect(views().some((node) => node.props.accessibilityRole === "tablist" && flat(node).gap === 8)).toBe(true);
  });

  it("a barra do rodapé tem 16 dos lados e 12 entre os botões, para o principal ficar mais largo", async () => {
    await render(FirstAccessLayout, { footer: React.createElement(View) });

    const footer = byTestId("first-access-footer");
    expect(flat(footer)).toMatchObject({ paddingHorizontal: 16, paddingVertical: 12 });
    expect(flat(footer.findAll((node) => node.type === "View")[1]).gap).toBe(12);
  });
});
