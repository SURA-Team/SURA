// Revisão e envio do autocadastro (SPEC-017, US5; USR 17.17 a 17.20). O Serviço
// de Usuários é simulado em cada teste.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
  useFocusEffect: () => {},
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("expo-image-picker", () => ({
  requestMediaLibraryPermissionsAsync: jest.fn(async () => ({ granted: true })),
  launchImageLibraryAsync: jest.fn(async () => ({ canceled: true })),
}));
jest.mock("react-native-safe-area-context", () => ({
  SafeAreaView: ({ children }) => children,
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const React = require("react");
  const { View } = require("react-native");
  return React.forwardRef(function MockScrollView({ children }, ref) {
    React.useImperativeHandle(ref, () => ({ scrollTo: jest.fn() }));
    return React.createElement(View, { testID: "scroll-content" }, children);
  });
});
jest.mock("@/services/users/users-service", () => ({
  completeMyRegistration: jest.fn(),
  lookupAddressByPostalCode: jest.fn(),
  uploadProfilePhoto: jest.fn(),
}));
const mockAuth = {
  accessStage: "registration",
  finishRegistration: jest.fn(),
  signOut: jest.fn(async () => {}),
  user: { id: "user-9", email: "marina.souza@gmail.com" },
};
jest.mock("@/hooks/useAuth", () => () => mockAuth);

const React = require("react");
const { act, create } = require("react-test-renderer");
const { TextInput } = require("react-native");
const usersService = require("@/services/users/users-service");
const RegistrationScreen = require("../../../app/first-access/registration").default;

let renderer;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(RegistrationScreen));
  });
}

function texts(root = renderer.root) {
  return root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function button(label) {
  const [found] = renderer.root.findAll(
    (node) =>
      node.props.accessibilityRole === "button" &&
      node.props.accessibilityLabel === label &&
      typeof node.props.onPress !== "undefined",
  );
  if (!found) throw new Error(`Botão "${label}" não encontrado`);
  return found;
}

function hasButton(label) {
  return renderer.root.findAll(
    (node) => node.props.accessibilityRole === "button" && node.props.accessibilityLabel === label,
  ).length > 0;
}

async function press(label) {
  await act(async () => {
    await button(label).props.onPress?.();
  });
}

function input(placeholder) {
  return renderer.root.find(
    (node) => node.type === TextInput && node.props.placeholder === placeholder,
  );
}

async function type(placeholder, text) {
  await act(async () => {
    input(placeholder).props.onChangeText(text);
  });
}

async function fillData() {
  await type("Ex.: Marina", "Marina");
  await type("Ex.: Souza", "Souza");
  await type("000.000.000-00", "52998224725");
  await type("(00) 00000-0000", "41987654321");
}

async function fillAddressAndContinue() {
  usersService.lookupAddressByPostalCode.mockResolvedValueOnce({
    postalCode: "80010000",
    street: "Rua XV de Novembro",
    district: "Centro",
    city: "Curitiba",
    state: "PR",
  });
  await type("00000-000", "80010000");
  await type("Ex.: 1200", "1200");
  await press("Continuar: Perfil");
}

async function goToReview() {
  await render();
  await fillData();
  await press("Continuar: Endereço");
  await fillAddressAndContinue();
  await press("Pular por agora");
}

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});

function isDimmedOrDisabled(label) {
  return renderer.root
    .findAll((node) => node.props.accessibilityLabel === label && node.props.accessibilityState)
    .some((node) => node.props.accessibilityState.disabled || node.props.disabled);
}

describe("US5 — revisar e enviar", () => {
  it("cenário 1: os três blocos com \"Editar\" e o e-mail do convite (T044)", async () => {
    await goToReview();

    expect(texts()).toEqual(expect.arrayContaining([
      "Confira seus dados",
      "Confira tudo antes de criar a conta.",
      "Etapa 4 de 4",
      "cerca de 3 min",
      "Dados pessoais",
      "Endereço",
      "Foto de perfil",
      "marina.souza@gmail.com",
      "Marina Souza",
      "Rua XV de Novembro, 1200",
      "Centro • Curitiba / PR",
      "Sem foto",
    ]));
    for (const label of ["Editar dados pessoais", "Editar endereço", "Editar foto de perfil"]) {
      expect(hasButton(label)).toBe(true);
    }
  });

  it.each([
    ["Editar dados pessoais", "Seus dados pessoais"],
    ["Editar endereço", "Seu endereço"],
    ["Editar foto de perfil", "Sua foto de perfil"],
  ])("\"%s\" abre a etapa \"%s\" (AJUSTE-014)", async (label, title) => {
    await goToReview();
    await press(label);

    expect(texts()).toContain(title);
    expect(texts()).not.toContain("Confira seus dados");
  });

  it("cenário 2: durante o envio, \"Criando conta…\" bloqueado, \"Voltar\" e \"Editar\" esmaecidos e sem segundo envio (T045)", async () => {
    usersService.completeMyRegistration.mockReturnValueOnce(new Promise(() => {}));
    await goToReview();

    await act(async () => {
      button("Criar conta").props.onPress();
    });

    expect(hasButton("Criando conta…")).toBe(true);
    expect(isDimmedOrDisabled("Criando conta…")).toBe(true);
    expect(isDimmedOrDisabled("Voltar")).toBe(true);
    expect(isDimmedOrDisabled("Editar dados pessoais")).toBe(true);

    await act(async () => {
      button("Criando conta…").props.onPress?.();
    });
    expect(usersService.completeMyRegistration).toHaveBeenCalledTimes(1);
  });

  it.each([
    ["503", { status: 503, code: "SERVICE_UNAVAILABLE" }],
    ["falha de rede", { status: 0 }],
    ["429 sem o código do limite", { status: 429, code: "RATE_LIMITED" }],
  ])("cenário 3: %s mostra o alerta do USR 17.19 e mantém os dados (T046)", async (_case, failure) => {
    usersService.completeMyRegistration.mockRejectedValueOnce(failure);
    await goToReview();
    await press("Criar conta");

    expect(texts()).toEqual(expect.arrayContaining([
      "Não foi possível criar sua conta",
      "Confira sua internet e tente novamente. O que você preencheu continua aqui.",
      "Marina Souza",
    ]));
    expect(hasButton("Tentar novamente")).toBe(true);
    expect(texts()).not.toContain("Conta criada!");
  });

  it("caso de borda: a nova tentativa depois de um sucesso perdido não duplica e segue para o início (T046)", async () => {
    usersService.completeMyRegistration
      .mockRejectedValueOnce({ status: 0 })
      .mockRejectedValueOnce({ status: 409, code: "USER_INVALID_STATE" });
    await goToReview();
    await press("Criar conta");
    await press("Tentar novamente");

    expect(usersService.completeMyRegistration).toHaveBeenCalledTimes(2);
    expect(mockAuth.finishRegistration).toHaveBeenCalled();
  });

  it("cenário 4: a conclusão só aparece com a resposta de sucesso (T047)", async () => {
    usersService.completeMyRegistration.mockRejectedValueOnce({ status: 503 });
    await goToReview();
    await press("Criar conta");
    expect(texts()).not.toContain("Conta criada!");

    usersService.completeMyRegistration.mockResolvedValueOnce({ id: "user-9", status: "active" });
    await press("Tentar novamente");
    expect(texts()).toContain("Conta criada!");
  });
});
