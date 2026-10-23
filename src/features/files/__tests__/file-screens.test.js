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
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { ScrollView } = require("react-native");
  return function MockScrollView({ extraBottomInset, ...props }) {
    return require("react").createElement(ScrollView, props);
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
// Arquivos locais do aparelho, lidos pelo `expo-file-system` (TASK-ARQ-007).
const mockLocalFiles = new Map();
jest.mock("expo-file-system", () => ({
  File: class {
    constructor(uri) {
      this.entry = mockLocalFiles.get(uri);
      this.exists = Boolean(this.entry);
      this.type = this.entry?.type ?? "";
    }

    async bytes() {
      return this.entry.bytes;
    }
  },
}));
jest.mock("expo-image-picker", () => ({
  launchImageLibraryAsync: jest.fn(),
  requestMediaLibraryPermissionsAsync: jest.fn(async () => ({ granted: true })),
}));

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const ImagePicker = require("expo-image-picker");
const FilesScreen = require("@/app/files/index").default;
const FilePreviewScreen = require("@/app/files/[id]/index").default;
const UploadFileScreen = require("@/app/files/upload").default;
const { resetFilesMock } = require("@/services/files/files-service.mock");
const { MOCK_FILE_IDS, MOCK_SHORT_ACCESS_MS } = require("@/services/mocks/fixtures/files-fixtures");
const { FILE_STATUS_POLL_MS } = require("@/features/files/useFileVerification");
const { ROLES } = require("@/services/permissions/roles");

// A primeira renderização do fluxo de envio carrega o Stepper e o seletor, e
// passa dos 5 s padrão em máquinas mais lentas.
jest.setTimeout(20000);

let renderer;

async function render(Component) {
  await act(async () => {
    renderer = create(React.createElement(Component));
  });
  await flush();
}

async function flush() {
  for (let index = 0; index < 5; index += 1) {
    await act(async () => {});
  }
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

function visibleModal(title) {
  return renderer.root.findAll(
    (node) => node.props.title === title && node.props.visible === true,
  )[0];
}

function signIn(role) {
  mockAuth.user = { id: "11111111-1111-4111-8111-111111111111", roles: [role] };
}

beforeEach(() => {
  resetFilesMock();
  mockLocalFiles.clear();
  signIn(ROLES.ADMIN);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.useRealTimers();
});

describe("lista de arquivos (TASK-ARQ-005)", () => {
  it("mostra os cartões, a contagem e a paginação (ARQ 01)", async () => {
    await render(FilesScreen);

    expect(hasText("Arquivos da rede")).toBe(true);
    expect(hasText("6 exibidos")).toBe(true);
    expect(hasText("Teste – falha ao carregar")).toBe(true);
    expect(texts().some((text) => /^Enviado em \d{2}\/\d{2}\/\d{4}$/.test(text))).toBe(true);
    expect(hasText("Enviado por Carlos Lima")).toBe(true);
    expect(hasText("Mostrando 1–6 de")).toBe(true);
  });

  it("sem files.files.read, não mostra a busca nem a lista (ARQ 01.6)", async () => {
    signIn(ROLES.EMPLOYEE);
    await render(FilesScreen);

    expect(hasText("Você não tem acesso aos arquivos")).toBe(true);
    expect(hasText("Arquivos da rede")).toBe(false);
    expect(button("Enviar arquivo")).toBeUndefined();
  });

  it("filtros sem resultado mostram o estado e limpam tudo (ARQ 01.2)", async () => {
    await render(FilesScreen);
    await act(async () => {
      renderer.root.findAll((node) => node.props.onFilterPress)[0].props.onFilterPress();
    });

    const dateField = (label) =>
      renderer.root.findAll((node) => node.props.label === label && node.props.onChangeText)[0];
    await act(async () => {
      dateField("De").props.onChangeText("01011990");
      dateField("Até").props.onChangeText("02011990");
    });
    await press("Aplicar filtros");

    expect(hasText("Nenhum arquivo encontrado")).toBe(true);
    expect(hasText("Data de envio: 01/01/1990 – 02/01/1990")).toBe(true);

    await press("Limpar busca");
    expect(hasText("Arquivos da rede")).toBe(true);
  });

  it("recusa data inicial maior que a final (ARQ 01.9)", async () => {
    await render(FilesScreen);
    await act(async () => {
      renderer.root.findAll((node) => node.props.onFilterPress)[0].props.onFilterPress();
    });
    const dateField = (label) =>
      renderer.root.findAll((node) => node.props.label === label && node.props.onChangeText)[0];
    await act(async () => {
      dateField("De").props.onChangeText("30092024");
      dateField("Até").props.onChangeText("01092024");
    });
    await press("Aplicar filtros");

    expect(hasText("A data inicial não pode ser maior que a final.")).toBe(true);
  });
});

describe("pré-visualização (FEAT-ARQ-002)", () => {
  async function open(fileId) {
    mockParams.id = fileId;
    await render(FilePreviewScreen);
  }

  function previewImage() {
    return renderer.root.findAllByType("ExpoImage")[0];
  }

  it("abre o arquivo liberado com o bloco Informações (ARQ 03)", async () => {
    await open("file-001");

    expect(previewImage().props.source.uri).toEqual(expect.any(String));
    expect(hasText("Informações")).toBe(true);
    expect(hasText("Fachada Hotel Batel")).toBe(true);
    expect(hasText("Enviado por")).toBe(true);
    expect(hasText("Marina Souza")).toBe(true);
  });

  it("não abre o arquivo em verificação (ARQ 03.3)", async () => {
    await open(MOCK_FILE_IDS.QUARANTINED);

    expect(previewImage()).toBeUndefined();
    expect(hasText("Arquivo em verificação")).toBe(true);
    expect(hasText("Informações")).toBe(true);
  });

  it("informa o arquivo removido como indisponível (ARQ 03.6)", async () => {
    await open(MOCK_FILE_IDS.REMOVED);

    expect(previewImage()).toBeUndefined();
    expect(hasText("Arquivo indisponível")).toBe(true);
  });

  it("deixa de exibir o conteúdo quando o acesso expira (ARQ 03.5)", async () => {
    jest.useFakeTimers();
    await open(MOCK_FILE_IDS.SHORT_ACCESS);
    expect(previewImage()).toBeDefined();

    await act(async () => {
      jest.advanceTimersByTime(MOCK_SHORT_ACCESS_MS);
    });
    expect(previewImage()).toBeUndefined();
    expect(hasText("O acesso a este arquivo expirou")).toBe(true);

    await press("Solicitar novo acesso");
    expect(previewImage()).toBeDefined();
  });

  it("mostra o erro de carregamento com nova tentativa (ARQ 03.7)", async () => {
    await open(MOCK_FILE_IDS.LOAD_ERROR);

    expect(hasText("Não foi possível carregar o arquivo")).toBe(true);
    expect(button("Tentar novamente")).toBeDefined();
  });
});

describe("envio de arquivo (FEAT-ARQ-001)", () => {
  function pickNext(asset) {
    ImagePicker.launchImageLibraryAsync.mockResolvedValueOnce({ canceled: false, assets: [asset] });
  }

  const PHOTO = {
    uri: "file://fachada.jpg",
    fileName: "Fachada nova.jpg",
    fileSize: 2_400_000,
    mimeType: "image/jpeg",
  };

  it("envia, mostra em verificação e depois liberado (ARQ 02.9 e 02.10)", async () => {
    jest.useFakeTimers();
    await render(UploadFileScreen);

    await press("Próximo");
    expect(hasText("Selecione um arquivo.")).toBe(true);

    pickNext(PHOTO);
    await press("Selecionar arquivo");
    await press("Próximo");
    const nameField = renderer.root.findAll(
      (node) => node.props.label === "Nome do arquivo" && node.props.onChangeText,
    )[0];
    expect(nameField.props.value).toBe("Fachada nova.jpg");

    await press("Próximo");
    expect(hasText("Detalhes do envio")).toBe(true);
    expect(hasText("2,3 MB")).toBe(true);

    await press("Enviar arquivo");
    expect(hasText("Arquivo enviado")).toBe(true);
    expect(hasText("Em verificação")).toBe(true);
    expect(button("Ver arquivos")).toBeDefined();

    await act(async () => {
      jest.advanceTimersByTime(FILE_STATUS_POLL_MS);
    });
    await flush();
    expect(hasText("Arquivo liberado")).toBe(true);
    expect(hasText("Liberado")).toBe(true);
  });

  it("mostra a recusa da verificação (ARQ 02.11)", async () => {
    jest.useFakeTimers();
    await render(UploadFileScreen);
    pickNext({ ...PHOTO, fileName: "Foto recusada.jpg" });
    await press("Selecionar arquivo");
    await press("Próximo");
    await press("Próximo");
    await press("Enviar arquivo");

    await act(async () => {
      jest.advanceTimersByTime(FILE_STATUS_POLL_MS);
    });
    await flush();
    expect(hasText("Arquivo recusado")).toBe(true);
    expect(hasText('A verificação não aprovou "Foto recusada.jpg". Envie outro arquivo.')).toBe(true);
  });

  it("recusa o tipo não aceito na etapa Arquivo (ARQ 02.5)", async () => {
    await render(UploadFileScreen);
    pickNext({ ...PHOTO, fileName: "contrato.pdf", mimeType: "application/pdf" });
    await press("Selecionar arquivo");

    expect(hasText("Tipo de arquivo não aceito")).toBe(true);
    expect(hasText('O arquivo "contrato.pdf" não é de um tipo aceito.')).toBe(true);
    expect(button("Próximo").props.disabled).toBe(true);
  });

  it("recusa nome vazio na etapa Detalhes (ARQ 02.7)", async () => {
    await render(UploadFileScreen);
    pickNext(PHOTO);
    await press("Selecionar arquivo");
    await press("Próximo");
    await act(async () => {
      renderer.root
        .findAll((node) => node.props.label === "Nome do arquivo" && node.props.onChangeText)[0]
        .props.onChangeText("  ");
    });
    await press("Próximo");

    expect(hasText("Revise o nome do arquivo.")).toBe(true);
    expect(hasText("Detalhes do envio")).toBe(false);
  });

  it("mantém os dados e oferece nova tentativa na falha do envio (ARQ 02.12)", async () => {
    await render(UploadFileScreen);
    pickNext({ ...PHOTO, fileName: "falha-envio.jpg" });
    await press("Selecionar arquivo");
    await press("Próximo");
    await press("Próximo");
    await press("Enviar arquivo");

    expect(hasText("Não foi possível enviar o arquivo")).toBe(true);
    expect(button("Tentar novamente")).toBeDefined();
    expect(hasText("Detalhes do envio")).toBe(true);
  });

  it("sem files.files.create, mostra o pop-up de permissão (ARQ 02.13)", async () => {
    signIn(ROLES.MANAGER);
    await render(UploadFileScreen);
    pickNext(PHOTO);
    await press("Selecionar arquivo");
    await press("Próximo");
    await press("Próximo");
    await press("Enviar arquivo");

    expect(visibleModal("Sem permissão para enviar")).toBeDefined();
  });

  it("sem tamanho no seletor, lê o tamanho e recusa acima de 10 MB (ARQ 02.6)", async () => {
    mockLocalFiles.set(PHOTO.uri, { bytes: new Uint8Array(11 * 1024 * 1024) });

    await render(UploadFileScreen);
    pickNext({ ...PHOTO, fileSize: undefined });
    await press("Selecionar arquivo");

    expect(hasText("Arquivo acima do tamanho máximo")).toBe(true);
    expect(hasText('O arquivo "Fachada nova.jpg" tem 11 MB.')).toBe(true);
  });

  it("deixa de prometer o aviso quando a verificação não se confirma no prazo", async () => {
    jest.useFakeTimers();
    const filesMock = require("@/services/files/files-service.mock");
    await render(UploadFileScreen);
    pickNext(PHOTO);
    await press("Selecionar arquivo");
    await press("Próximo");
    await press("Próximo");
    await press("Enviar arquivo");

    const getFileSpy = jest
      .spyOn(filesMock, "getFile")
      .mockRejectedValue(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));
    try {
      // Prazo do ADR-023 (15 min) mais a margem de 1 min, em rodadas de 5 s.
      for (let round = 0; round < (16 * 60 * 1000) / FILE_STATUS_POLL_MS + 1; round += 1) {
        await act(async () => {
          jest.advanceTimersByTime(FILE_STATUS_POLL_MS);
        });
      }
      await flush();

      expect(hasText("Ainda não foi possível confirmar a verificação")).toBe(true);
      expect(hasText("Você será avisado")).toBe(false);
      expect(hasText("Em verificação")).toBe(true);
    } finally {
      getFileSpy.mockRestore();
    }
  });

  it("mantém o resultado quando o contexto muda depois da verificação", async () => {
    jest.useFakeTimers();
    const filesMock = require("@/services/files/files-service.mock");
    const useFileVerification = require("@/features/files/useFileVerification").default;
    const getFileSpy = jest
      .spyOn(filesMock, "getFile")
      .mockResolvedValue({ id: "file-1", status: "released" });
    let result = null;
    function Probe({ context }) {
      result = useFileVerification("file-1", context);
      return null;
    }

    try {
      await act(async () => {
        renderer = create(React.createElement(Probe, { context: { roles: [ROLES.ADMIN] } }));
      });
      await act(async () => {
        jest.advanceTimersByTime(FILE_STATUS_POLL_MS);
      });
      await flush();
      expect(result.status).toBe("released");

      getFileSpy.mockRejectedValue(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));
      const callsBefore = getFileSpy.mock.calls.length;
      await act(async () => {
        renderer.update(React.createElement(Probe, { context: { roles: [ROLES.ADMIN] } }));
      });
      await act(async () => {
        jest.advanceTimersByTime(FILE_STATUS_POLL_MS * 2);
      });
      await flush();

      expect(result.status).toBe("released");
      expect(getFileSpy.mock.calls.length).toBe(callsBefore);
    } finally {
      getFileSpy.mockRestore();
    }
  });

  it("pede confirmação para descartar um envio em andamento (ARQ 02.4)", async () => {
    await render(UploadFileScreen);
    pickNext(PHOTO);
    await press("Selecionar arquivo");
    await press("Cancelar");

    expect(visibleModal("Descartar este envio?")).toBeDefined();
  });
});
