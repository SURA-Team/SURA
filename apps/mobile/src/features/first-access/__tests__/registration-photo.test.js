// Etapa Perfil do autocadastro (SPEC-017, US4; USR 17.12 a 17.16). O Serviço
// de Usuários e o seletor de imagens são simulados em cada teste.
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

async function goToPhoto() {
  await render();
  await fillData();
  await press("Continuar: Endereço");
  await fillAddressAndContinue();
}

const ImagePicker = require("expo-image-picker");

function chooseImage(asset) {
  ImagePicker.launchImageLibraryAsync.mockResolvedValueOnce({ canceled: false, assets: [asset] });
}

const SMALL_PHOTO = {
  uri: "file:///marina.jpg",
  fileName: "marina.jpg",
  fileSize: 1.8 * 1024 * 1024,
  mimeType: "image/jpeg",
};

function isDisabled(label) {
  return button(label).props.accessibilityState?.disabled === true;
}

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});


describe("US4 — foto de perfil opcional (USR 17.12 a 17.16)", () => {
  it("cenário 1: sem foto, \"Escolher foto\", \"Continuar\", \"Pular por agora\" e a lista do FR-011 (T051)", async () => {
    await goToPhoto();

    expect(texts()).toEqual(expect.arrayContaining([
      "Sua foto de perfil",
      "JPEG, PNG, WebP ou HEIC, até 10 MB.",
    ]));
    expect(button("Escolher foto")).toBeTruthy();
    expect(button("Pular por agora")).toBeTruthy();
    expect(isDisabled("Continuar: Revisão")).toBe(false);
  });

  it("cenário 2: com a foto escolhida, \"Trocar foto\", \"Remover foto\" e \"Continuar\" (T052)", async () => {
    usersService.uploadProfilePhoto.mockResolvedValueOnce({ fileId: "file-1", verification: "pending" });
    await goToPhoto();
    chooseImage(SMALL_PHOTO);

    await press("Escolher foto");

    expect(usersService.uploadProfilePhoto).toHaveBeenCalledWith(
      expect.objectContaining({ uri: SMALL_PHOTO.uri, mimeType: "image/jpeg" }),
    );
    expect(button("Trocar foto")).toBeTruthy();
    expect(button("Remover foto")).toBeTruthy();
    expect(isDisabled("Continuar: Revisão")).toBe(false);
    // A orientação de formatos fica, sem nome nem tamanho do arquivo (USR 17.13 e 17.15).
    expect(texts()).toContain("JPEG, PNG, WebP ou HEIC, até 10 MB.");
    expect(texts().some((text) => text.includes("marina.jpg"))).toBe(false);

    await press("Remover foto");
    expect(button("Escolher foto")).toBeTruthy();
    expect(button("Pular por agora")).toBeTruthy();
  });

  it("cenário 3: acima de 10 MB, a mensagem, \"Continuar\" desabilitado e \"Pular por agora\" disponível (T053)", async () => {
    await goToPhoto();
    chooseImage({ ...SMALL_PHOTO, fileSize: 10 * 1024 * 1024 + 1 });

    await press("Escolher foto");

    expect(texts()).toContain("O arquivo tem mais de 10 MB. Escolha outra foto.");
    expect(isDisabled("Continuar: Revisão")).toBe(true);
    expect(button("Pular por agora")).toBeTruthy();
    expect(usersService.uploadProfilePhoto).not.toHaveBeenCalled();
  });

  it("permissão às fotos negada: sem texto próprio até o frame (q1) e \"Pular por agora\" disponível", async () => {
    await goToPhoto();
    const before = texts();
    ImagePicker.requestMediaLibraryPermissionsAsync.mockResolvedValueOnce({ granted: false });

    await press("Escolher foto");

    expect(ImagePicker.launchImageLibraryAsync).not.toHaveBeenCalled();
    expect(usersService.uploadProfilePhoto).not.toHaveBeenCalled();
    expect(texts()).toEqual(before);
    expect(button("Pular por agora")).toBeTruthy();
    expect(isDisabled("Continuar: Revisão")).toBe(false);
  });

  it("tipo fora do ADR-015 é recusado na escolha, no estado \"Erro no arquivo\" (T058)", async () => {
    await goToPhoto();
    chooseImage({ ...SMALL_PHOTO, fileName: "marina.gif", mimeType: "image/gif" });

    await press("Escolher foto");

    expect(usersService.uploadProfilePhoto).not.toHaveBeenCalled();
    // A orientação aparece uma vez, como erro (q3 do pedido à UX/UI): tantas
    // ocorrências quanto o título, que a tela mostra uma vez só.
    const count = (value) => texts().filter((text) => text === value).length;
    expect(count("JPEG, PNG, WebP ou HEIC, até 10 MB.")).toBe(count("Sua foto de perfil"));
    expect(button("Escolher outra foto")).toBeTruthy();
    expect(isDisabled("Continuar: Revisão")).toBe(true);
    expect(button("Pular por agora")).toBeTruthy();
    expect(texts()).not.toContain("Não foi possível enviar a foto");
  });

  it("tipo lido do conteúdo e recusado no envio não vira falha de conexão (T058)", async () => {
    usersService.uploadProfilePhoto.mockRejectedValueOnce({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "contentType" },
    });
    await goToPhoto();
    chooseImage({ ...SMALL_PHOTO, mimeType: null });

    await press("Escolher foto");

    expect(texts()).not.toContain("Não foi possível enviar a foto");
    expect(button("Escolher outra foto")).toBeTruthy();
    expect(isDisabled("Continuar: Revisão")).toBe(true);

    // Outra foto, aceita, segue normalmente.
    usersService.uploadProfilePhoto.mockResolvedValueOnce({ fileId: "file-2", verification: "pending" });
    chooseImage(SMALL_PHOTO);
    await press("Escolher outra foto");
    expect(texts()).toContain("Foto em verificação. Você já pode continuar.");
    expect(isDisabled("Continuar: Revisão")).toBe(false);
  });

  it("cenário 4: depois do envio, \"Foto em verificação. Você já pode continuar.\" e \"Continuar\" habilitado (T054)", async () => {
    usersService.uploadProfilePhoto.mockResolvedValueOnce({ fileId: "file-1", verification: "pending" });
    await goToPhoto();
    chooseImage(SMALL_PHOTO);

    await press("Escolher foto");

    expect(texts()).toContain("Foto em verificação. Você já pode continuar.");
    expect(isDisabled("Continuar: Revisão")).toBe(false);
    await press("Continuar: Revisão");
    expect(texts()).toContain("Confira seus dados");
  });

  it("cenário 5: a recusa não aparece na etapa Perfil; a foto segue em verificação (T055)", async () => {
    usersService.uploadProfilePhoto.mockResolvedValueOnce({ fileId: "file-1", verification: "rejected" });
    await goToPhoto();
    chooseImage(SMALL_PHOTO);

    await press("Escolher foto");

    expect(texts()).toContain("Foto em verificação. Você já pode continuar.");
    expect(texts()).not.toContain("Foto recusada na verificação. Envie outra foto.");
  });

  it("cenário 5: recusa de `photoFileId` no envio leva ao Perfil; \"Continuar sem foto\" conclui sem ela (T055)", async () => {
    usersService.uploadProfilePhoto.mockResolvedValueOnce({ fileId: "file-1", verification: "pending" });
    usersService.completeMyRegistration
      .mockRejectedValueOnce({ code: "VALIDATION_ERROR", details: { field: "photoFileId" } })
      .mockResolvedValueOnce({ id: "user-9", status: "active" });
    await goToPhoto();
    chooseImage(SMALL_PHOTO);
    await press("Escolher foto");
    await press("Continuar: Revisão");

    await press("Criar conta");

    expect(usersService.completeMyRegistration.mock.calls[0][0]).toEqual(
      expect.objectContaining({ photoFileId: "file-1" }),
    );
    expect(texts()).toEqual(expect.arrayContaining([
      "Sua foto de perfil",
      "Foto recusada na verificação. Envie outra foto.",
    ]));
    expect(button("Escolher outra foto")).toBeTruthy();
    // A recusa da foto não é um campo destacado: sem o aviso do USR 17.06.
    expect(texts()).not.toContain("A conta não foi criada");

    await press("Continuar sem foto");
    await press("Criar conta");

    expect(usersService.completeMyRegistration.mock.calls[1][0]).not.toHaveProperty("photoFileId");
    expect(texts()).toContain("Conta criada!");
  });
});
