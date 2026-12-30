// Testes de tela do envio de arquivos (SPEC-001, T032 e T044), com o mock de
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

function jpeg(name, sizeBytes = 2 * MB) {
  return { name, size: sizeBytes, mimeType: "image/jpeg", uri: `file://${name}` };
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

function visibleModals() {
  return renderer.root.findAll(
    (node) => typeof node.props.title === "string" && node.props.visible === true,
  );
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

describe("envio de arquivos (SPEC-001, História 1)", () => {
  it("mostra as três etapas com o tempo estimado (US1-c1)", async () => {
    await render();
    expect(hasText("Etapa 1 de 3")).toBe(true);
    expect(hasText("cerca de 1 min")).toBe(true);

    await pick(pdf("relatorio-mensal.pdf"));
    await press("Continuar: Detalhes");
    expect(hasText("Etapa 2 de 3")).toBe(true);

    await press("Continuar: Revisão");
    expect(hasText("Etapa 3 de 3")).toBe(true);
  });

  it("o \"Voltar\" fica perto do topo nas três etapas (ARQ 01.01)", async () => {
    const paddingTop = () =>
      StyleSheet.flatten(renderer.root.findByType(ScrollView).props.contentContainerStyle).paddingTop;
    await render();
    expect(paddingTop()).toBe(11);

    await pick(pdf("relatorio-mensal.pdf"));
    await press("Continuar: Detalhes");
    expect(paddingTop()).toBe(11);
    await press("Continuar: Revisão");
    expect(paddingTop()).toBe(11);
  });

  it("no Android, pede ao seletor o endereço do sistema, sem cópia no cache", async () => {
    // A cópia do Expo Go fica fora do que o `File` lê, e o envio falhava com
    // `FILE_READ_FAILED` antes do `createFile`.
    const { Platform } = require("react-native");
    jest.replaceProperty(Platform, "OS", "android");
    await render();
    await pick(pdf("relatorio-mensal.pdf"));

    expect(DocumentPicker.getDocumentAsync).toHaveBeenCalledWith(
      expect.objectContaining({ multiple: true, copyToCacheDirectory: false }),
    );
  });

  it("no iOS, mantém a cópia do seletor no cache", async () => {
    await render();
    await pick(pdf("relatorio-mensal.pdf"));

    expect(DocumentPicker.getDocumentAsync).toHaveBeenCalledWith(
      expect.objectContaining({ copyToCacheDirectory: true }),
    );
  });

  it("não avança sem arquivo escolhido (US1-c2, ARQ 01.07)", async () => {
    await render();
    await press("Continuar: Detalhes");

    expect(hasText("Selecione um arquivo.")).toBe(true);
    expect(hasText("Etapa 1 de 3")).toBe(true);
  });

  it("recusa o tipo não aceito com o nome e o motivo (US1-c3, ARQ 01.08)", async () => {
    await render();
    await pick({ name: "video.mp4", size: 2 * MB, mimeType: "video/mp4", uri: "file://video.mp4" });

    expect(hasText("Tipo de arquivo não aceito")).toBe(true);
    expect(hasText('O arquivo "video.mp4" não é de um tipo aceito.')).toBe(true);
    await press("Continuar: Detalhes");
    expect(hasText("Etapa 1 de 3")).toBe(true);
  });

  it("recusa o arquivo acima do tamanho com o nome e o tamanho (US1-c4, ARQ 01.09)", async () => {
    await render();
    await pick(jpeg("foto-grande.jpg", 11 * MB));

    expect(hasText("Arquivo acima do tamanho máximo")).toBe(true);
    expect(hasText('O arquivo "foto-grande.jpg" tem 11 MB.')).toBe(true);
    expect(hasText("Documentos podem ter até 25 MB, e imagens, até 10 MB.")).toBe(true);
  });

  it("deixa o recusado de fora e segue com os aceitos (ARQ 01.12)", async () => {
    await render();
    await pick(pdf("relatorio.pdf"), jpeg("foto-grande.jpg", 11 * MB));

    expect(hasText("Acima do tamanho máximo · não será enviado")).toBe(true);
    await press("Continuar com 1 arquivo");
    expect(hasText("Etapa 2 de 3")).toBe(true);
    expect(nameField().props.value).toBe("relatorio");
    expect(nameField().props.hint).toBe("Usamos o nome do arquivo escolhido. Você pode mudar.");
  });

  it("não avança com o nome vazio (US1-c5, ARQ 01.10)", async () => {
    await render();
    await pick(pdf("relatorio-mensal.pdf"));
    await press("Continuar: Detalhes");
    await act(async () => {
      nameField().props.onChangeText("   ");
    });
    await press("Continuar: Revisão");

    expect(hasText("Revise o nome do arquivo.")).toBe(true);
    expect(hasText("Etapa 2 de 3")).toBe(true);
  });

  it("volta aos Detalhes com o aviso genérico na recusa sem campo (US1-c5, ARQ 01.11)", async () => {
    jest.spyOn(filesMock, "createFile").mockRejectedValue(
      new ApiRequestError("Um ou mais campos são inválidos.", {
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "purpose" },
      }),
    );
    await render();
    await pick(pdf("relatorio-mensal.pdf"));
    await press("Continuar: Detalhes");
    await press("Continuar: Revisão");
    await press("Enviar arquivo");

    expect(hasText("Revise os dados do arquivo e tente novamente.")).toBe(true);
    expect(hasText("Etapa 2 de 3")).toBe(true);
  });

  it("mostra nome, tipo e tamanho na Revisão e o andamento sem tempo restante (US1-c6)", async () => {
    // Segura o envio na metade e, ao liberar, segue pelo envio do mock.
    const sendContent = filesMock.sendFileContent;
    let finishContent;
    jest.spyOn(filesMock, "sendFileContent").mockImplementation((options) => {
      options.onProgress({ sentBytes: options.sizeBytes / 2, totalBytes: options.sizeBytes });
      return new Promise((resolve) => {
        finishContent = () => resolve(sendContent(options));
      });
    });
    await render();
    await pick(pdf("relatorio-mensal.pdf", 2 * MB));
    await press("Continuar: Detalhes");
    await press("Continuar: Revisão");

    expect(hasText("relatorio-mensal")).toBe(true);
    expect(hasText("PDF")).toBe(true);
    expect(hasText("2 MB")).toBe(true);

    await press("Enviar arquivo");
    expect(hasText("Enviando arquivo…")).toBe(true);
    expect(hasText("50%")).toBe(true);
    expect(hasText("1 MB de 2 MB")).toBe(true);
    expect(texts().some((value) => /restante/i.test(value))).toBe(false);
    expect(button("Enviando…").props.disabled).toBe(true);

    await act(async () => {
      finishContent();
    });
    await flush();
    expect(hasText("Arquivo enviado")).toBe(true);
  });

  it("mostra o pop-up de permissão com o 403 do servidor (US1-c8, ARQ 01.17)", async () => {
    signIn(ROLES.MANAGER);
    await render();
    await pick(pdf("relatorio-mensal.pdf"));
    await press("Continuar: Detalhes");
    await press("Continuar: Revisão");
    await press("Enviar arquivo");

    const modal = visibleModals().find((node) => node.props.title === "Sem permissão para enviar");
    expect(modal).toBeDefined();
    expect(modal.props.description).toBe("Você não tem permissão para enviar arquivos.");
    // Título numa linha, como no frame, também em telas mais estreitas.
    expect(modal.props.titleSingleLine).toBe(true);
  });

  it("envia vários arquivos, e a falha de um não desfaz os outros (US1-c9, ARQ 01.16)", async () => {
    await render();
    await pick(pdf("escala-semana-1.pdf"), pdf("ata-falha-envio.pdf"), pdf("escala-semana-2.pdf"));
    await press("Continuar: Detalhes");
    expect(nameField("Nome do arquivo 1").props.value).toBe("escala-semana-1");
    expect(nameField("Nome do arquivo 3").props.value).toBe("escala-semana-2");
    await press("Continuar: Revisão");
    expect(hasText("3 arquivos")).toBe(true);

    await press("Enviar 3 arquivos");

    expect(hasText("Envio incompleto")).toBe(true);
    expect(hasText("1 de 3 arquivos não foi enviado.")).toBe(true);
    expect(hasText("Os outros 2 foram enviados e estão em verificação.")).toBe(true);
    expect(texts().filter((value) => value === "Enviado · em verificação")).toHaveLength(2);
    expect(button("Tentar novamente (1)")).toBeDefined();
  });

  it("mantém os 10 primeiros e avisa do limite (US1-c10, ARQ 01.34)", async () => {
    await render();
    expect(hasText("Você pode escolher até 10 arquivos de uma vez")).toBe(true);

    await pick(...Array.from({ length: 12 }, (_, index) => pdf(`escala-${index + 1}.pdf`)));

    expect(
      hasText("Você pode enviar até 10 arquivos por vez. Ficaram os 10 primeiros que você escolheu."),
    ).toBe(true);
    expect(hasText("escala-10")).toBe(true);
    expect(hasText("escala-11")).toBe(false);
    expect(button("Continuar com 10")).toBeDefined();
  });

  it('"Cancelar" sai sem pop-up e o envio reaberto começa do zero (US1-c11, FR-014)', async () => {
    await render();
    await pick(pdf("relatorio-mensal.pdf"));
    await press("Cancelar");

    expect(router.back).toHaveBeenCalledTimes(1);
    expect(visibleModals()).toHaveLength(0);

    act(() => renderer.unmount());
    await render();
    expect(hasText("Etapa 1 de 3")).toBe(true);
    expect(hasText("relatorio-mensal")).toBe(false);
    expect(hasText("Continuar de onde parou?")).toBe(false);
  });

  it("volta das etapas Detalhes e Revisão sem pop-up (US1-c11, FR-014)", async () => {
    await render();
    await pick(pdf("relatorio-mensal.pdf"));
    await press("Continuar: Detalhes");
    await press("Continuar: Revisão");

    await press("Voltar");
    expect(hasText("Etapa 2 de 3")).toBe(true);
    await press("Voltar");
    expect(hasText("Etapa 1 de 3")).toBe(true);
    await press("Cancelar");

    expect(router.back).toHaveBeenCalledTimes(1);
    expect(visibleModals()).toHaveLength(0);
  });

  describe("origem dos arquivos (T040)", () => {
    function photo(fileName) {
      return { fileName, fileSize: 2 * MB, mimeType: "image/jpeg", uri: `file://${fileName}` };
    }

    it("abre a folha com galeria, arquivos e câmera, e Cancelar não abre seletor", async () => {
      await render();
      await press("Selecionar arquivos");

      expect(hasText("Adicionar arquivos")).toBe(true);
      expect(button("Escolher da galeria")).toBeDefined();
      expect(button("Escolher arquivos")).toBeDefined();
      expect(button("Tirar foto")).toBeDefined();

      const cancelButtons = renderer.root.findAll(
        (node) => node.props.label === "Cancelar" && typeof node.props.onPress === "function",
      );
      await act(async () => {
        cancelButtons[cancelButtons.length - 1].props.onPress();
      });
      await flush();
      expect(DocumentPicker.getDocumentAsync).not.toHaveBeenCalled();
      expect(ImagePicker.launchImageLibraryAsync).not.toHaveBeenCalled();
    });

    it("escolhe fotos da galeria limitadas às vagas que restam até 10 (M6)", async () => {
      jest.useFakeTimers({ now: new Date(2026, 11, 11, 16, 59) });
      await render();
      await pick(pdf("escala-1.pdf"), pdf("escala-2.pdf"), pdf("escala-3.pdf"));

      ImagePicker.launchImageLibraryAsync.mockResolvedValueOnce({
        canceled: false,
        assets: [photo("foto-loja-centro.jpg"), photo("foto-fachada.jpg")],
      });
      await press("Adicionar mais arquivos");
      await chooseSource("Escolher da galeria");

      expect(ImagePicker.launchImageLibraryAsync).toHaveBeenCalledWith(
        expect.objectContaining({
          mediaTypes: ["images"],
          allowsMultipleSelection: true,
          selectionLimit: 7,
        }),
      );
      expect(hasText("5 arquivos escolhidos")).toBe(true);
      // A galeria do Android não traz nome legível: as fotos ganham o sugerido.
      expect(hasText("Foto de 11/12/2026 16:59.jpg")).toBe(true);
      expect(hasText("Foto de 11/12/2026 16:59 (2).jpg")).toBe(true);
      expect(hasText("JPEG · 2 MB")).toBe(true);
    });

    it("tira uma foto com a câmera e a acrescenta com o nome sugerido", async () => {
      jest.useFakeTimers({ now: new Date(2026, 11, 11, 9, 5) });
      ImagePicker.requestCameraPermissionsAsync.mockResolvedValueOnce({ granted: true });
      ImagePicker.launchCameraAsync.mockResolvedValueOnce({
        canceled: false,
        assets: [photo("ca3f11b5-0260-4189-9334-1a2b3c4d5e6f.jpg")],
      });
      await render();
      await press("Selecionar arquivos");
      await chooseSource("Tirar foto");

      expect(hasText("Foto de 11/12/2026 09:05.jpg")).toBe(true);
      await press("Continuar: Detalhes");
      expect(nameField().props.value).toBe("Foto de 11/12/2026 09:05");
      expect(nameField().props.hint).toBe("Sugerimos um nome com a data e a hora. Você pode mudar.");
    });

    it("avisa quando a câmera não tem permissão", async () => {
      ImagePicker.requestCameraPermissionsAsync.mockResolvedValueOnce({ granted: false });
      await render();
      await press("Selecionar arquivos");
      await chooseSource("Tirar foto");

      expect(ImagePicker.launchCameraAsync).not.toHaveBeenCalled();
      expect(
        hasText("Permita o acesso à câmera nas configurações do aparelho para tirar a foto."),
      ).toBe(true);
    });
  });
});
