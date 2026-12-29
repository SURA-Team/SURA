// Testes de tela do resultado do envio (SPEC-001, T033 e T052), com o mock de
// cliente do Serviço de Arquivos (ADR-021).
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
const { ScrollView, StyleSheet, Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const DocumentPicker = require("expo-document-picker");
const { router } = require("expo-router");
const UploadFileScreen = require("@/app/files/upload").default;
const filesMock = require("@/services/files/files-service.mock");
const { FILE_STATUS_POLL_MS } = require("@/features/files/useFileVerification");
const { ROLES } = require("@/services/permissions/roles");

jest.setTimeout(20000);

const MB = 1024 * 1024;

function pdf(name) {
  return { name, size: 2 * MB, mimeType: "application/pdf", uri: `file://${name}` };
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

/** Ação de texto (o "Enviar nova versão" da lista do ARQ 01.22). */
function textAction(label) {
  return renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.findAllByType(Text).some((text) => text.props.children === label),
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

async function advancePoll(times = 1) {
  for (let index = 0; index < times; index += 1) {
    await act(async () => {
      jest.advanceTimersByTime(FILE_STATUS_POLL_MS);
    });
  }
  await flush();
}

/** Escolhe os arquivos e os envia, até a tela de resultado. */
async function sendFiles(...assets) {
  DocumentPicker.getDocumentAsync.mockResolvedValueOnce({ canceled: false, assets });
  await press("Selecionar arquivos");
  await chooseSource("Escolher arquivos");
  await press("Continuar: Detalhes");
  await press("Continuar: Revisão");
  await press(assets.length === 1 ? "Enviar arquivo" : `Enviar ${assets.length} arquivos`);
}

beforeEach(() => {
  jest.useFakeTimers();
  filesMock.resetFilesMock();
  DocumentPicker.getDocumentAsync.mockReset();
  router.replace.mockClear();
  mockAuth.user = { id: "11111111-1111-4111-8111-111111111111", roles: [ROLES.ADMIN] };
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("resultado do envio (SPEC-001, Histórias 1 e 2)", () => {
  it("mostra enviado e em verificação, sem abrir e com a promessa do aviso (US1-c7, ARQ 01.19; SPEC-040)", async () => {
    await render();
    await sendFiles(pdf("relatorio-mensal.pdf"));

    expect(hasText("Arquivo enviado")).toBe(true);
    expect(
      hasText('Estamos conferindo "relatorio-mensal". Ele aparece em "Ver arquivos" quando for liberado.'),
    ).toBe(true);
    expect(hasText("Em verificação")).toBe(true);
    expect(button("Enviar outro arquivo")).toBeDefined();
    expect(button("Ver arquivos")).toBeDefined();
    expect(button("Ver arquivo")).toBeUndefined();
    expect(texts().some((value) => /baixar/i.test(value))).toBe(false);
    // A promessa do aviso voltou com as notificações (SPEC-040, FR-016; DEC-065 q1).
    expect(texts()).toContain("Você será avisado nas notificações quando o arquivo for liberado.");
  });

  it("o relógio do enviado é laranja, e a situação continua marrom (ARQ 01.19)", async () => {
    await render();
    await sendFiles(pdf("relatorio-mensal.pdf"));

    const clock = renderer.root.findAll((node) => node.props.name === "clock" && node.props.size === 32)[0];
    expect(clock.props.color).toBe("#B26A00");
    const status = renderer.root.findAllByType(Text).find((node) => node.props.children === "Em verificação");
    expect(StyleSheet.flatten(status.props.style).color).toBe("#7A4A00");
    // Sem o "Voltar", o cartão do resultado mantém o espaço de cima do frame.
    const { contentContainerStyle } = renderer.root.findByType(ScrollView).props;
    expect(StyleSheet.flatten(contentContainerStyle).paddingTop).toBe(24);
  });

  it('mostra o liberado com "Ver arquivo" (US2-c2, ARQ 01.20)', async () => {
    await render();
    await sendFiles(pdf("relatorio-mensal.pdf"));
    await advancePoll();

    expect(hasText("Arquivo liberado")).toBe(true);
    expect(hasText("Liberado")).toBe(true);
    await press("Ver arquivo");
    expect(router.replace).toHaveBeenCalledWith(expect.stringMatching(/^\/files\/.+/));
  });

  it('mostra o recusado sem motivo, e "Enviar nova versão" abre um envio novo (US2-c3, ARQ 01.21)', async () => {
    await render();
    await sendFiles(pdf("contrato-recusado.pdf"));
    await advancePoll();

    expect(hasText("Arquivo recusado")).toBe(true);
    expect(hasText("O arquivo não passou na verificação e foi removido.")).toBe(true);
    expect(hasText("Recusado")).toBe(true);

    await press("Enviar nova versão");
    expect(hasText("Etapa 1 de 3")).toBe(true);
    expect(button("Selecionar arquivos")).toBeDefined();
    expect(hasText("contrato-recusado")).toBe(false);
  });

  it("mostra o recusado quando o prazo da verificação termina sem resultado (US2-c4)", async () => {
    await render();
    await sendFiles(pdf("relatorio-mensal.pdf"));

    // O servidor remove o arquivo sem resultado no prazo do ADR-023.
    const getFile = filesMock.getFile;
    jest.spyOn(filesMock, "getFile").mockImplementation(async (fileId, context) => ({
      ...(await getFile(fileId, context)),
      status: "removed",
    }));
    await advancePoll();

    expect(hasText("Arquivo recusado")).toBe(true);
    expect(hasText("Arquivo liberado")).toBe(false);
  });

  it("nunca mostra como liberado enquanto está em verificação (US2-c5)", async () => {
    await render();
    await sendFiles(pdf("relatorio-mensal.pdf"));

    const getFile = filesMock.getFile;
    jest.spyOn(filesMock, "getFile").mockImplementation(async (fileId, context) => ({
      ...(await getFile(fileId, context)),
      status: "quarantined",
    }));
    await advancePoll(3);

    expect(hasText("Arquivo enviado")).toBe(true);
    expect(hasText("Em verificação")).toBe(true);
    expect(hasText("Liberado")).toBe(false);
    expect(button("Ver arquivo")).toBeUndefined();
  });

  it("mostra a situação de cada arquivo no envio de vários (ARQ 01.22)", async () => {
    await render();
    await sendFiles(pdf("escala-semana-1.pdf"), pdf("contrato-recusado.pdf"));

    expect(hasText("Envio concluído")).toBe(true);
    expect(texts().filter((value) => value === "Em verificação")).toHaveLength(2);

    await advancePoll();
    expect(hasText("Liberado")).toBe(true);
    expect(hasText("Recusado")).toBe(true);
    expect(hasText("Não passou na verificação e foi removido.")).toBe(true);
    expect(button("Enviar outros arquivos")).toBeDefined();
    expect(button("Ver arquivos")).toBeDefined();

    await act(async () => {
      textAction("Enviar nova versão").props.onPress();
    });
    await flush();
    expect(hasText("Etapa 1 de 3")).toBe(true);
  });
});
