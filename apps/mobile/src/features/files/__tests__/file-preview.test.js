// Testes de tela da pré-visualização (SPEC-001, História 4, T070; ARQ 01.23 a
// 01.31), com o mock de cliente do Serviço de Arquivos (ADR-021). O componente de
// PDF tem teste próprio (pdf-preview.test.js) e aqui é simulado.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = { user: null };
const mockParams = { id: undefined };

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), canGoBack: () => true, push: jest.fn(), replace: jest.fn() },
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
  useLocalSearchParams: () => mockParams,
}));
jest.mock("@/hooks/useAuth", () => () => mockAuth);
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("@/features/files/components/PdfPreview", () => ({
  __esModule: true,
  default: "PdfPreview",
}));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const FilePreviewScreen = require("@/app/files/[id]/index").default;
const filesMock = require("@/services/files/files-service.mock");
const { MOCK_FILE_IDS, MOCK_SHORT_ACCESS_MS } = require("@/services/mocks/fixtures/files-fixtures");
const { ROLES } = require("@/services/permissions/roles");

jest.setTimeout(20000);

let renderer;

async function flush() {
  for (let index = 0; index < 6; index += 1) {
    await act(async () => {});
  }
}

async function open(fileId) {
  mockParams.id = fileId;
  await act(async () => {
    renderer = create(React.createElement(FilePreviewScreen));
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

function previewImage() {
  return renderer.root.findAllByType("ExpoImage")[0];
}

function pdfPreview() {
  return renderer.root.findAllByType("PdfPreview")[0];
}

function hasContent() {
  return Boolean(previewImage() || pdfPreview());
}

// Nenhum estado oferece baixar o arquivo (FR-019).
function expectNoDownload() {
  expect(texts().some((text) => /baixar|download/i.test(text))).toBe(false);
  const labels = renderer.root
    .findAll((node) => typeof node.props.accessibilityLabel === "string")
    .map((node) => node.props.accessibilityLabel);
  expect(labels.some((label) => /baixar|download/i.test(label))).toBe(false);
}

function infoRow(label) {
  return texts().indexOf(label) >= 0;
}

function signIn(role) {
  mockAuth.user = { id: "11111111-1111-4111-8111-111111111111", roles: [role] };
}

beforeEach(() => {
  filesMock.resetFilesMock();
  router.back.mockClear();
  router.replace.mockClear();
  signIn(ROLES.ADMIN);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("pré-visualização (SPEC-001, História 4)", () => {
  it("abre a imagem liberada com o topo, a área e \"Informações\" (US4-c1, ARQ 01.23)", async () => {
    await open("file-001");

    expect(hasText("Fachada Hotel Batel")).toBe(true);
    expect(texts().some((text) => /^Enviado em \d{2}\/\d{2}\/\d{4}$/.test(text))).toBe(true);
    const image = previewImage();
    expect(image.props.source.uri).toEqual(expect.any(String));
    // Sem cache em disco: o conteúdo some quando o acesso vence (ADR-015).
    expect(image.props.cachePolicy).toBe("none");
    expect(image.props.contentFit).toBe("contain");
    expect(hasText("Informações")).toBe(true);
    expect(infoRow("Tipo")).toBe(true);
    // `File.sizeBytes`, opcional no contrato (ARQ 01.23).
    expect(infoRow("Tamanho")).toBe(true);
    expect(hasText("2,4 MB")).toBe(true);
    expect(infoRow("Enviado em")).toBe(true);
    expect(infoRow("Enviado por")).toBe(true);
    expect(hasText("Marina Souza")).toBe(true);
    expectNoDownload();
  });

  it("mostra a imagem HEIC, servida convertida para JPEG (US4-c1, FR-018)", async () => {
    const { items } = await filesMock.searchFiles(
      { page: 1, pageSize: 100, contentType: "image/heic" },
      { roles: [ROLES.ADMIN] },
    );
    await open(items[0].id);

    expect(previewImage()).toBeDefined();
    expect(hasText("HEIC")).toBe(true);
    expect(hasText("Prévia indisponível")).toBe(false);
  });

  it("mostra o PDF liberado pelo visualizador, com a URL de leitura (US4-c1, ARQ 01.24)", async () => {
    await open(MOCK_FILE_IDS.PDF);

    expect(hasText("Manual do colaborador")).toBe(true);
    expect(hasText("PDF")).toBe(true);
    const pdf = pdfPreview();
    expect(pdf.props.url).toEqual(expect.any(String));
    expect(pdf.props.label).toBe("Pré-visualização de Manual do colaborador");
    expect(previewImage()).toBeUndefined();
    expect(hasText("Informações")).toBe(true);
    expectNoDownload();
  });

  it("o erro ao abrir o PDF leva à falha de carregamento (US4-c8)", async () => {
    await open(MOCK_FILE_IDS.PDF);
    await act(async () => {
      pdfPreview().props.onError();
    });
    await flush();

    expect(pdfPreview()).toBeUndefined();
    expect(hasText("Não foi possível carregar o arquivo")).toBe(true);
  });

  it("mostra \"Prévia indisponível\" para o tipo sem pré-visualização (US4-c2, ARQ 01.25)", async () => {
    const previewSpy = jest.spyOn(filesMock, "getFilePreviewUrl");
    await open(MOCK_FILE_IDS.SPREADSHEET);

    expect(hasText("Escala de dezembro")).toBe(true);
    expect(hasText("Prévia indisponível")).toBe(true);
    expect(hasText("Não dá para mostrar este tipo de arquivo aqui. Veja os dados dele abaixo.")).toBe(
      true,
    );
    expect(hasText("Informações")).toBe(true);
    expect(hasContent()).toBe(false);
    // Nenhuma URL de leitura é pedida para o tipo sem pré-visualização.
    expect(previewSpy).not.toHaveBeenCalled();
    expectNoDownload();
  });

  it("não exibe conteúdo do arquivo em verificação (US4-c3, ARQ 01.27)", async () => {
    const previewSpy = jest.spyOn(filesMock, "getFilePreviewUrl");
    await open(MOCK_FILE_IDS.QUARANTINED);

    expect(hasText("Arquivo em verificação")).toBe(true);
    expect(hasText("A prévia aparece quando o arquivo for liberado.")).toBe(true);
    expect(hasText("Informações")).toBe(true);
    expect(hasContent()).toBe(false);
    expect(previewSpy).not.toHaveBeenCalled();
    expectNoDownload();
  });

  it("mostra o carregamento enquanto a consulta não responde (US4-c4, ARQ 01.26)", async () => {
    jest.spyOn(filesMock, "getFile").mockReturnValue(new Promise(() => {}));
    await open("file-001");

    const loading = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Carregando arquivo…" && node.props.accessibilityState,
    );
    expect(loading.length).toBeGreaterThan(0);
    expect(loading[0].props.accessibilityState.busy).toBe(true);
    expect(hasText("Carregando arquivo…")).toBe(true);
    expect(hasContent()).toBe(false);
    // Só o "Voltar" do topo, com o nome acessível da ação.
    const back = renderer.root.findAll(
      (node) =>
        node.props.accessibilityLabel === "Voltar para arquivos" &&
        typeof node.props.onPress === "function",
    );
    expect(back.length).toBeGreaterThan(0);
  });

  it("sem permissão, não recebe o conteúdo e volta para a lista (US4-c5, ARQ 01.28)", async () => {
    signIn(ROLES.EMPLOYEE);
    const previewSpy = jest.spyOn(filesMock, "getFilePreviewUrl");
    await open("file-001");

    expect(hasText("Arquivo")).toBe(true);
    expect(hasText("Você não tem acesso a esta área")).toBe(true);
    expect(hasText("Peça acesso a um administrador.")).toBe(true);
    expect(hasText("Fachada Hotel Batel")).toBe(false);
    expect(hasContent()).toBe(false);
    expect(previewSpy).not.toHaveBeenCalled();

    await press("Voltar para arquivos");
    expect(router.back).toHaveBeenCalled();
    expectNoDownload();
  });

  it("deixa de exibir o conteúdo quando o acesso vence, sem pedir novo acesso (US4-c6, ARQ 01.29)", async () => {
    jest.useFakeTimers();
    await open(MOCK_FILE_IDS.SHORT_ACCESS);
    expect(previewImage()).toBeDefined();

    await act(async () => {
      jest.advanceTimersByTime(MOCK_SHORT_ACCESS_MS);
    });

    expect(previewImage()).toBeUndefined();
    expect(hasText("O acesso a este arquivo venceu")).toBe(true);
    expect(hasText("Volte para a lista e abra o arquivo de novo.")).toBe(true);
    expect(button("Solicitar novo acesso")).toBeUndefined();
    expect(hasText("Solicitar novo acesso")).toBe(false);
    expect(button("Voltar para arquivos")).toBeDefined();
    expectNoDownload();
  });

  it("o PDF também some quando o acesso vence (US4-c6)", async () => {
    jest.useFakeTimers();
    const realPreviewUrl = filesMock.getFilePreviewUrl;
    jest.spyOn(filesMock, "getFilePreviewUrl").mockImplementation(async (...args) => ({
      ...(await realPreviewUrl(...args)),
      expiresAt: new Date(Date.now() + 1000).toISOString(),
    }));
    await open(MOCK_FILE_IDS.PDF);
    expect(pdfPreview()).toBeDefined();

    await act(async () => {
      jest.advanceTimersByTime(1000);
    });

    expect(pdfPreview()).toBeUndefined();
    expect(hasText("O acesso a este arquivo venceu")).toBe(true);
  });

  it("informa o arquivo removido como indisponível (US4-c7, ARQ 01.30)", async () => {
    await open(MOCK_FILE_IDS.REMOVED);

    expect(hasText("Arquivo indisponível")).toBe(true);
    expect(hasText("Este arquivo foi removido ou não está mais disponível.")).toBe(true);
    expect(hasContent()).toBe(false);
    expect(button("Voltar para arquivos")).toBeDefined();
  });

  it("informa o arquivo inexistente como indisponível (US4-c7)", async () => {
    await open("file-que-nao-existe");

    expect(hasText("Arquivo indisponível")).toBe(true);
    expect(hasContent()).toBe(false);
  });

  it("mostra a falha de carregamento e tenta de novo (US4-c8, ARQ 01.31)", async () => {
    await open(MOCK_FILE_IDS.LOAD_ERROR);

    expect(hasText("Não foi possível carregar o arquivo")).toBe(true);
    expect(hasText("Confira sua internet e tente novamente.")).toBe(true);
    expect(hasContent()).toBe(false);
    expectNoDownload();

    const getFileSpy = jest.spyOn(filesMock, "getFile");
    await press("Tentar novamente");
    expect(getFileSpy).toHaveBeenCalledTimes(1);
  });

  it("a nova tentativa abre o arquivo quando a rede volta (US4-c8)", async () => {
    jest
      .spyOn(filesMock, "getFile")
      .mockRejectedValueOnce(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));
    await open("file-001");
    expect(hasText("Não foi possível carregar o arquivo")).toBe(true);

    await press("Tentar novamente");
    expect(previewImage()).toBeDefined();
    expect(hasText("Fachada Hotel Batel")).toBe(true);
  });
});
