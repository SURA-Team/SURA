// Letra, títulos e medidas da entrada e do primeiro acesso (AJUSTE-011; frames
// AUTH 01 a 04.2 e USR 17.01 a 17.20).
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
jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("@/components/ui/OptionSheet", () => "OptionSheet");
jest.mock("@/components/ui/LoadingOverlay", () => "LoadingOverlay");
jest.mock("@/services/auth/auth-service", () => ({
  forgotPassword: jest.fn(),
  resetPassword: jest.fn(),
  verifyPasswordCode: jest.fn(),
}));

const React = require("react");
const { StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const LoginPanel = require("@/features/auth/components/LoginPanel").default;
const LoginScreen = require("@/features/auth/components/LoginScreen").default;
const ForgotPasswordScreen = require("@/features/auth/components/ForgotPasswordScreen").default;
const VerifyResetCodeScreen = require("@/features/auth/components/VerifyResetCodeScreen").default;
const ResetNewPasswordScreen = require("@/features/auth/components/ResetNewPasswordScreen").default;
const ResetCodeInput = require("@/features/auth/components/ResetCodeInput").default;
const HelpScreen = require("@/features/auth/components/HelpScreen").default;
const ContactSupportScreen = require("@/features/auth/components/ContactSupportScreen").default;
const FirstAccessLayout = require("@/features/first-access/components/FirstAccessLayout").default;
const RegistrationAddressStep = require("@/features/first-access/components/RegistrationAddressStep").default;
const RegistrationDataStep = require("@/features/first-access/components/RegistrationDataStep").default;
const RegistrationDone = require("@/features/first-access/components/RegistrationDone").default;
const RegistrationPhotoStep = require("@/features/first-access/components/RegistrationPhotoStep").default;
const RegistrationProgress = require("@/features/first-access/components/RegistrationProgress").default;
const RegistrationReview = require("@/features/first-access/components/RegistrationReview").default;
const BrandHeader = require("@/features/landing/components/BrandHeader").default;
const HeroContent = require("@/features/landing/components/HeroContent").default;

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

async function render(Component, props = {}, ...children) {
  await act(async () => {
    renderer = create(React.createElement(Component, props, ...children));
  });
}

const flat = (node) => StyleSheet.flatten(node.props.style) ?? {};
const contentOf = (node) => [].concat(node.props.children).join("");
const allTexts = () => renderer.root.findAllByType(Text);
const styleOf = (text) => flat(allTexts().find((node) => contentOf(node) === text));
const input = (placeholder) =>
  renderer.root.findAllByType(TextInput).find((node) => node.props.placeholder === placeholder);

// O campo do código fica invisível por cima dos quadros: não tem letra.
const written = () => [
  ...allTexts(),
  ...renderer.root.findAllByType(TextInput).filter((node) => flat(node).opacity !== 0),
];

/** Textos e campos que usam a família; sem família, cairiam na letra do sistema. */
function lettersIn(family) {
  return written()
    .filter((node) => String(flat(node).fontFamily).startsWith(family))
    .map((node) => node.props.placeholder ?? contentOf(node));
}

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("Montserrat só nos títulos, na linha acima deles e na marca", () => {
  const SCREENS = [
    ["login", LoginScreen, { notice: "Entre de novo." }, ["Seu espaço na Rede Andrade", "Que bom ter você aqui"]],
    ["esqueci minha senha", ForgotPasswordScreen, {}, ["Recuperar acesso", "Redefinir sua senha"]],
    ["código de verificação", VerifyResetCodeScreen, { email: "a@exemplo.com" }, ["Recuperar acesso", "Verifique seu e-mail"]],
    ["nova senha", ResetNewPasswordScreen, {}, ["Proteja sua conta", "Crie uma nova senha"]],
    ["ajuda", HelpScreen, {}, ["Central de ajuda", "Como podemos ajudar?"]],
    ["suporte", ContactSupportScreen, {}, ["Fale com o suporte", "Conte como podemos ajudar"]],
    ["conta criada", RegistrationDone, {}, ["Tudo pronto", "Conta criada!"]],
    ["etapas", RegistrationProgress, { currentStep: 1, furthestStep: 1, onStepPress: noop }, []],
    ["dados", RegistrationDataStep, { values: VALUES, errors: { cpf: "CPF inválido." }, onChange: noop }, []],
    [
      "endereço",
      RegistrationAddressStep,
      { values: VALUES, errors: {}, lookupState: "found", lockedFields: ["city"], onChange: noop },
      [],
    ],
    ["foto", RegistrationPhotoStep, { photoState: "empty" }, []],
    ["revisão", RegistrationReview, { values: VALUES, email: "a@exemplo.com", initials: "MS", onEdit: noop }, []],
  ];

  it.each(SCREENS)("%s", async (_name, Component, props, titles) => {
    await render(Component, props);

    expect(lettersIn("Montserrat")).toEqual(titles);
    expect(lettersIn("Inter")).toHaveLength(written().length - titles.length);
  });

  it("o nome da etapa encolhe, em vez de cortar, com a letra grande do sistema", async () => {
    await render(RegistrationProgress, { currentStep: 1, furthestStep: 1, onStepPress: noop });

    const name = renderer.root.findAllByType(Text).find((node) => node.props.children === "Endereço");
    expect(name.props).toMatchObject({ adjustsFontSizeToFit: true, minimumFontScale: 0.6 });
  });

  it("o título é mais leve, com 28 no login e 26 nas outras telas", async () => {
    await render(LoginScreen);
    expect(styleOf("Que bom ter você aqui")).toMatchObject({ fontFamily: "Montserrat_600SemiBold", fontSize: 28 });

    act(() => renderer.unmount());
    await render(ForgotPasswordScreen);
    expect(styleOf("Redefinir sua senha")).toMatchObject({ fontFamily: "Montserrat_600SemiBold", fontSize: 26 });
  });

  it.each([
    ["ajuda", HelpScreen, "Central de ajuda", "Como podemos ajudar?"],
    ["suporte", ContactSupportScreen, "Fale com o suporte", "Conte como podemos ajudar"],
  ])("%s: 8 acima e abaixo do título (AUTH 04.1 e 04.2)", async (_name, Component, eyebrow, title) => {
    await render(Component);

    expect(styleOf(eyebrow).marginBottom).toBe(8);
    expect(styleOf(title)).toMatchObject({ lineHeight: 34, marginBottom: 8 });
  });
});

describe("marca, selo e \"Voltar\"", () => {
  it("o nome é mais leve e menor, e o selo usa Inter", async () => {
    await render(BrandHeader, { showSecureAccess: true });

    expect(styleOf("S.U.R.A.")).toMatchObject({ fontFamily: "Montserrat_600SemiBold", fontSize: 25 });
    expect(styleOf("Acesso seguro")).toMatchObject({ fontFamily: "Inter_500Medium", fontSize: 11 });
  });

  it.each([
    ["login", LoginPanel, { visible: true, onBack: noop }, 24],
    ["primeiro acesso", FirstAccessLayout, { onBack: noop }, 20],
  ])("\"Voltar\" em Inter no %s, com 44 ou mais de toque", async (_name, Component, props, arrow) => {
    await render(Component, props);
    const [back] = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Voltar" && node.props.onPress && node.props.style,
    );

    expect(styleOf("Voltar")).toMatchObject({ fontFamily: "Inter_600SemiBold", fontSize: 14 });
    expect(renderer.root.findAll((node) => node.props.name === "arrow-left")[0].props.size).toBe(arrow);
    expect(flat(back).minHeight).toBeGreaterThanOrEqual(44);
  });
});

describe("Entrada (AUTH 01)", () => {
  it("\"Continuar\" tem 48 de altura, cantos de 12 e sombra, mais longe do fim da tela", async () => {
    await render(HeroContent, { onContinue: noop });
    const [button] = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Continuar" && typeof node.type === "string",
    );

    expect(flat(button)).toMatchObject({
      height: 48,
      borderRadius: 12,
      shadowOpacity: 0.28,
      shadowOffset: { width: 0, height: 12 },
      marginBottom: 138,
    });
    expect(lettersIn("Inter")).toEqual(["Continuar"]);
  });
});

describe("cor do exemplo dentro do campo", () => {
  it.each([
    ["login", LoginScreen, {}, "Digite seu e-mail", "#4D5461"],
    ["login, senha", LoginScreen, {}, "Digite sua senha", "#4D5461"],
    ["esqueci minha senha", ForgotPasswordScreen, {}, "E-mail", "#131927"],
    ["suporte", ContactSupportScreen, {}, "seuemail@exemplo.com", "#131927"],
    [
      "mensagem ao suporte",
      ContactSupportScreen,
      {},
      "Descreva o que você tentou fazer e o que apareceu na tela.",
      "#4D5461",
    ],
    ["dados", RegistrationDataStep, { values: VALUES, errors: {}, onChange: noop }, "Ex.: Marina", "#6D717F"],
  ])("%s", async (_name, Component, props, placeholder, color) => {
    await render(Component, props);
    expect(input(placeholder).props.placeholderTextColor).toBe(color);
  });
});

describe("código de verificação (AUTH 03.2)", () => {
  const boxes = () =>
    renderer.root.findAll((node) => node.props.testID === "reset-code-box" && typeof node.type === "string");
  const cursors = () =>
    renderer.root.findAll((node) => node.props.testID === "reset-code-cursor" && typeof node.type === "string");

  it("os seis quadros têm 56 de altura e nenhum fundo", async () => {
    await render(ResetCodeInput, { label: "Código de verificação", value: "", onChangeText: noop });

    expect(boxes()).toHaveLength(6);
    for (const box of boxes()) {
      expect(flat(box)).toMatchObject({ height: 56, borderRadius: 12 });
      expect(flat(box).backgroundColor).toBeUndefined();
    }
  });

  it("o cursor aparece só no quadro da vez, com a borda mais grossa", async () => {
    await render(ResetCodeInput, { label: "Código de verificação", value: "12", onChangeText: noop });
    expect(cursors()).toHaveLength(0);

    await act(async () => renderer.root.findByType(TextInput).props.onFocus({}));

    expect(cursors()).toHaveLength(1);
    expect(boxes().map((box) => flat(box).borderWidth)).toEqual([1.5, 1.5, 2, 1, 1, 1]);
    expect(allTexts().map(contentOf)).toEqual(expect.arrayContaining(["1", "2"]));
  });
});
