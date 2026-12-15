// Testes de tela da falha e da nova tentativa do envio (SPEC-001, História 3,
// T063; ARQ 01.15 e 01.16), com o mock de cliente do Serviço de Arquivos (ADR-021).
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = { user: null };

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), canGoBack: () => true, push: jest.fn(), replace: jest.fn() },
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
  useLocalSearchParams: () => ({}),
}));
jest.mock("@/hooks/useAuth", () => () => mockAuth);
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { ScrollView } = require("react-native");
  return function MockScrollView({ extraBottomInset, ...props }) {
    return require("react").createElement(ScrollView, props);
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("expo-file-system", () => ({
  File: class {
    constructor() {
      this.exists = false;
      this.type = "";
    }
  },
}));
jest.mock("expo-document-picker", () => ({ getDocumentAsync: jest.fn() }));
jest.mock("expo-image-picker", () => ({
  launchImageLibraryAsync: jest.fn(),
  launchCameraAsync: jest.fn(),
  requestCameraPermissionsAsync: jest.fn(),
}));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const DocumentPicker = require("expo-document-picker");
const ImagePicker = require("expo-image-picker");
const { router } = require("expo-router");
const UploadFileScreen = require("@/app/files/upload").default;
const filesMock = require("@/services/files/files-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { ROLES } = require("@/services/permissions/roles");

jest.setTimeout(20000);

const MB = 1024 * 1024;

function pdf(name, sizeBytes = 2 * MB) {
  return { name, size: sizeBytes, mimeType: "application/pdf", uri: `file://${name}` };
}


let renderer;

async function flush() {
  for (let index = 0; index < 8; index += 1) {
    await act(async () => {});
  }
}

async function render() {
  await act(async () => {
    renderer = create(React.createElement(UploadFileScreen));
  });
  await flush();
}

function texts() {
  return renderer.root.findAllByType(Text).map((node) =>
    []
      .concat(node.props.children)
      .filter((child) => typeof child === "string" || typeof child === "number")
      .join(""),
  );
}

function hasText(text) {
  return texts().some((value) => value.includes(text));
}

function button(label) {
  return renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onPress === "function",
  )[0];
}

async function press(label) {
  await act(async () => {
    button(label).props.onPress();
  });
  await flush();
}

/**
 * Escolhe a origem na folha. No iOS, o seletor só abre depois do `onDismiss`
 * da folha, que o renderizador de teste não chama sozinho.
 */
async function chooseSource(label) {
  const sheet = renderer.root.findAll(
    (node) => typeof node.props.onDismiss === "function" && "visible" in node.props,
  )[0];
  await press(label);
  await act(async () => {
    sheet.props.onDismiss();
  });
  await flush();
}


function nameField(label = "Nome do arquivo") {
  return renderer.root.findAll(
    (node) => node.props.label === label && typeof node.props.onChangeText === "function",
  )[0];
}

async function pick(...assets) {
  DocumentPicker.getDocumentAsync.mockResolvedValueOnce({ canceled: false, assets });
  await press(button("Adicionar mais arquivos") ? "Adicionar mais arquivos" : "Selecionar arquivos");
  await chooseSource("Escolher arquivos");
}

function signIn(role) {
  mockAuth.user = { id: "11111111-1111-4111-8111-111111111111", roles: [role] };
}

beforeEach(() => {
  filesMock.resetFilesMock();
  DocumentPicker.getDocumentAsync.mockReset();
  ImagePicker.launchImageLibraryAsync.mockReset();
  ImagePicker.launchCameraAsync.mockReset();
  ImagePicker.requestCameraPermissionsAsync.mockReset();
  router.back.mockClear();
  signIn(ROLES.ADMIN);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});


function networkError() {
  return new ApiRequestError("Não foi possível enviar o conteúdo.", {
    status: 0,
    code: "NETWORK_ERROR",
  });
}

async function reachReview(...assets) {
  await render();
  await pick(...assets);
  await press("Continuar: Detalhes");
}

async function sendFromReview(label = "Enviar arquivo") {
  await press("Continuar: Revisão");
  await press(label);
}

describe("falha no envio (SPEC-001, História 3)", () => {
  it("mantém o arquivo e o nome preenchido na falha de um arquivo só (US3-c1, ARQ 01.15)", async () => {
    await reachReview(pdf("ata-falha-envio.pdf"));
    await act(async () => {
      nameField().props.onChangeText("Ata falha-envio de dezembro");
    });
    await sendFromReview();

    expect(hasText("Não foi possível enviar o arquivo")).toBe(true);
    expect(
      hasText("Confira sua internet e tente novamente. O que você preencheu continua aqui."),
    ).toBe(true);
    expect(hasText("Etapa 3 de 3")).toBe(true);
    expect(hasText("Ata falha-envio de dezembro")).toBe(true);
    expect(button("Tentar novamente")).toBeDefined();
    expect(button("Voltar")).toBeDefined();
  });

  it("mostra o envio incompleto quando só parte falha (US3-c1, ARQ 01.16)", async () => {
    await reachReview(pdf("escala-semana-1.pdf"), pdf("ata-falha-envio.pdf"));
    await sendFromReview("Enviar 2 arquivos");

    expect(hasText("Envio incompleto")).toBe(true);
    expect(hasText("1 de 2 arquivos não foi enviado.")).toBe(true);
    expect(hasText("O outro foi enviado e está em verificação.")).toBe(true);
    expect(hasText("Não foi possível enviar. O que você preencheu continua aqui.")).toBe(true);
    expect(hasText("ata-falha-envio")).toBe(true);
    expect(button("Tentar novamente (1)")).toBeDefined();
    expect(button("Ver arquivos")).toBeDefined();
  });

  it("tenta de novo no mesmo registro: confirma antes e reenvia pela mesma URL (US3-c2, FR-009)", async () => {
    const createSpy = jest.spyOn(filesMock, "createFile");
    const sendSpy = jest.spyOn(filesMock, "sendFileContent").mockRejectedValueOnce(networkError());
    const completeSpy = jest.spyOn(filesMock, "completeFileUpload");
    const renewSpy = jest.spyOn(filesMock, "renewFileUploadUrl");
    await reachReview(pdf("relatorio-mensal.pdf"));
    await sendFromReview();
    expect(hasText("Não foi possível enviar o arquivo")).toBe(true);
    const firstUrl = sendSpy.mock.calls[0][0].uploadUrl;

    await press("Tentar novamente");

    expect(hasText("Arquivo enviado")).toBe(true);
    expect(createSpy).toHaveBeenCalledTimes(1);
    expect(sendSpy).toHaveBeenCalledTimes(2);
    expect(sendSpy.mock.calls[1][0].uploadUrl).toBe(firstUrl);
    // A primeira confirmação da nova tentativa vem antes do reenvio.
    expect(completeSpy.mock.invocationCallOrder[0]).toBeLessThan(
      sendSpy.mock.invocationCallOrder[1],
    );
    expect(renewSpy).not.toHaveBeenCalled();
  });

  it("pede outra URL quando a da primeira tentativa venceu (US3-c2)", async () => {
    const realCreate = filesMock.createFile;
    jest.spyOn(filesMock, "createFile").mockImplementation(async (...args) => ({
      ...(await realCreate(...args)),
      uploadUrlExpiresAt: new Date(Date.now() - 1000).toISOString(),
    }));
    const sendSpy = jest.spyOn(filesMock, "sendFileContent").mockRejectedValueOnce(networkError());
    const renewSpy = jest.spyOn(filesMock, "renewFileUploadUrl");
    await reachReview(pdf("relatorio-mensal.pdf"));
    await sendFromReview();

    await press("Tentar novamente");

    expect(hasText("Arquivo enviado")).toBe(true);
    expect(filesMock.createFile).toHaveBeenCalledTimes(1);
    expect(renewSpy).toHaveBeenCalledTimes(1);
    // A URL do mock termina no `fileId` do registro.
    const fileId = sendSpy.mock.calls[0][0].uploadUrl.split("/").pop();
    expect(renewSpy.mock.calls[0][0]).toBe(fileId);
  });

  it("não reenvia o conteúdo que já chegou: só confirma de novo (US3-c2)", async () => {
    const sendSpy = jest.spyOn(filesMock, "sendFileContent");
    const completeSpy = jest
      .spyOn(filesMock, "completeFileUpload")
      .mockRejectedValueOnce(networkError());
    await reachReview(pdf("relatorio-mensal.pdf"));
    await sendFromReview();
    expect(hasText("Não foi possível enviar o arquivo")).toBe(true);

    await press("Tentar novamente");

    expect(hasText("Arquivo enviado")).toBe(true);
    expect(sendSpy).toHaveBeenCalledTimes(1);
    expect(completeSpy).toHaveBeenCalledTimes(2);
  });

  it("repete só os arquivos que falharam, sem criar registro novo (US3-c2)", async () => {
    const createSpy = jest.spyOn(filesMock, "createFile");
    const realSend = filesMock.sendFileContent;
    const sendSpy = jest.spyOn(filesMock, "sendFileContent");
    await reachReview(pdf("escala-semana-1.pdf"), pdf("ata.pdf"), pdf("escala-semana-2.pdf"));
    // O segundo envio cai uma vez.
    let calls = 0;
    sendSpy.mockImplementation((options) => {
      calls += 1;
      return calls === 2 ? Promise.reject(networkError()) : realSend(options);
    });
    await sendFromReview("Enviar 3 arquivos");
    expect(hasText("Envio incompleto")).toBe(true);
    const failedUrl = sendSpy.mock.calls[1][0].uploadUrl;

    await press("Tentar novamente (1)");

    expect(createSpy).toHaveBeenCalledTimes(3);
    expect(sendSpy).toHaveBeenCalledTimes(4);
    expect(sendSpy.mock.calls[3][0].uploadUrl).toBe(failedUrl);
    expect(hasText("Envio incompleto")).toBe(false);
  });
});
