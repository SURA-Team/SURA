// Etapa Endereço do autocadastro (SPEC-017, US3; USR 17.07 a 17.11). O Serviço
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

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});

async function openAddress() {
  await render();
  await fillData();
  await press("Continuar: Endereço");
}

function addressFieldsDimmed() {
  const fields = renderer.root.find(
    (node) => node.props.testID === "address-fields" && typeof node.type === "string",
  );
  return fields.props.pointerEvents === "none";
}

function isDisabled(label) {
  return Boolean(button(label).props.disabled);
}

const FOUND = Object.freeze({
  postalCode: "80010000",
  street: "Rua XV de Novembro",
  district: "Centro",
  city: "Curitiba",
  state: "PR",
});

describe("US3 — endereço pelo CEP", () => {
  it("cenário 1: consulta em andamento esmaece os campos e desabilita \"Continuar\" (T037)", async () => {
    usersService.lookupAddressByPostalCode.mockReturnValueOnce(new Promise(() => {}));
    await openAddress();
    await type("00000-000", "80010000");

    expect(texts()).toContain("Buscando o endereço…");
    expect(addressFieldsDimmed()).toBe(true);
    expect(isDisabled("Continuar: Perfil")).toBe(true);
  });

  it("cenário 2: CEP encontrado preenche e bloqueia Estado, Cidade, Logradouro e Bairro, separados (T038)", async () => {
    usersService.lookupAddressByPostalCode.mockResolvedValueOnce(FOUND);
    await openAddress();
    await type("00000-000", "80010000");

    expect(texts()).toContain("Endereço encontrado.");
    expect(input("Ex.: Curitiba").props.value).toBe("Curitiba");
    expect(input("Ex.: Rua XV de Novembro").props.value).toBe("Rua XV de Novembro");
    expect(input("Ex.: Centro").props.value).toBe("Centro");
    const state = renderer.root.find(
      (node) => node.type === TextInput && node.props.value === "Paraná",
    );
    for (const locked of [state, input("Ex.: Curitiba"), input("Ex.: Rua XV de Novembro"), input("Ex.: Centro")]) {
      expect(locked.props.editable).toBe(false);
    }
    expect(input("Ex.: 1200").props.editable).not.toBe(false);
    expect(input("Ex.: Bloco B, sala 2").props.editable).not.toBe(false);
    expect(isDisabled("Continuar: Perfil")).toBe(false);
  });

  it("caso de borda: CEP alterado refaz a consulta e substitui o preenchido (T038)", async () => {
    usersService.lookupAddressByPostalCode
      .mockResolvedValueOnce(FOUND)
      .mockResolvedValueOnce({
        postalCode: "01310100",
        street: "Avenida Paulista",
        district: "Bela Vista",
        city: "São Paulo",
        state: "SP",
      });
    await openAddress();
    await type("00000-000", "80010000");
    await type("00000-000", "01310100");

    expect(usersService.lookupAddressByPostalCode).toHaveBeenCalledTimes(2);
    expect(input("Ex.: Curitiba").props.value).toBe("São Paulo");
    expect(input("Ex.: Rua XV de Novembro").props.value).toBe("Avenida Paulista");
  });

  it("cenário 3: `ADDRESS_NOT_FOUND` mostra o texto do USR 17.09 e libera o preenchimento (T039)", async () => {
    usersService.lookupAddressByPostalCode.mockRejectedValueOnce({ status: 404, code: "ADDRESS_NOT_FOUND" });
    await openAddress();
    await type("00000-000", "80010000");

    expect(texts()).toContain("CEP não encontrado. Preencha o endereço abaixo.");
    expect(input("Ex.: Curitiba").props.editable).not.toBe(false);
    expect(addressFieldsDimmed()).toBe(false);
    expect(isDisabled("Continuar: Perfil")).toBe(false);
  });

  it("conferência com o Figma: campos travados com cadeado, Estado escolhido na lista e \"Opcional\" no complemento (T043)", async () => {
    usersService.lookupAddressByPostalCode.mockResolvedValueOnce(FOUND);
    await openAddress();
    await type("00000-000", "80010000");

    const fields = renderer.root.find(
      (node) => node.props.testID === "address-fields" && typeof node.type === "string",
    );
    expect(fields.findAll((node) => node.props.name === "lock")).toHaveLength(4);
    expect(texts()).toEqual(expect.arrayContaining(["Complemento", "Opcional"]));
    expect(texts()).not.toContain("Complemento (opcional)");
  });

  it("conferência com o Figma: Estado livre mostra \"Selecione\" e grava a UF escolhida na lista (T043)", async () => {
    usersService.lookupAddressByPostalCode.mockRejectedValueOnce({ status: 404, code: "ADDRESS_NOT_FOUND" });
    await openAddress();
    await type("00000-000", "80010000");

    expect(input("Selecione").props.value).toBe("");
    await press("Estado");
    const [option] = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "menuitem" && node.findAll((child) => child.props.children === "PR — Paraná").length > 0,
    );
    await act(async () => {
      option.props.onPress();
    });

    expect(input("Selecione").props.value).toBe("Paraná");
  });

  it.each([
    ["falha de rede", { status: 0 }],
    ["5xx", { status: 503, code: "SERVICE_UNAVAILABLE" }],
    ["tempo esgotado", new Error("tempo esgotado")],
  ])("cenário 3: %s do Serviço de Usuários mostra o texto do USR 17.10 (T039)", async (_case, failure) => {
    usersService.lookupAddressByPostalCode.mockRejectedValueOnce(failure);
    await openAddress();
    await type("00000-000", "80010000");

    expect(texts()).toContain("Não foi possível buscar o endereço agora. Preencha abaixo.");
    expect(texts()).not.toContain("CEP não encontrado. Preencha o endereço abaixo.");
    expect(input("Ex.: Curitiba").props.editable).not.toBe(false);
    expect(isDisabled("Continuar: Perfil")).toBe(false);
  });

  it("cenário 4: CEP incompleto mostra \"Confira o CEP: são 8 números.\", sem consulta, e desabilita \"Continuar\" (T040)", async () => {
    await openAddress();
    await type("00000-000", "8001");
    await act(async () => {
      input("00000-000").props.onBlur();
    });

    expect(texts()).toContain("Confira o CEP: são 8 números.");
    expect(usersService.lookupAddressByPostalCode).not.toHaveBeenCalled();
    expect(isDisabled("Continuar: Perfil")).toBe(true);
    expect(addressFieldsDimmed()).toBe(true);
  });
});
