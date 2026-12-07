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

describe("lista de arquivos (TASK-ARQ-008)", () => {
  const filesMock = require("@/services/files/files-service.mock");
  // Arquivos liberados da base do mock: os que a busca devolve sem filtros.
  const RELEASED_TOTAL = require("@/services/mocks/fixtures/files-fixtures")
    .buildInitialFiles()
    .filter((file) => file.status === "released" && file.purpose !== "profilePhoto").length;
  const NEXT_PAGE_LABEL = `Mostrar mais ${Math.min(10, RELEASED_TOTAL - 10)}`;

  function page(items, totalItems = items.length) {
    return {
      items,
      pagination: {
        page: 1,
        pageSize: 10,
        totalItems,
        totalPages: Math.max(1, Math.ceil(totalItems / 10)),
      },
    };
  }

  function cardNames() {
    return renderer.root
      .findAll((node) => node.props.accessibilityHint === "Abre a pré-visualização do arquivo")
      .filter((node) => typeof node.props.onPress === "function")
      .map((node) => node.props.accessibilityLabel.split(",")[0]);
  }

  function filesLabel(count) {
    return `${count} ${count === 1 ? "arquivo" : "arquivos"}`;
  }

  async function openFilters() {
    await act(async () => {
      renderer.root.findAll((node) => node.props.onFilterPress)[0].props.onFilterPress();
    });
    await flush();
  }

  function dateField(label) {
    return renderer.root.findAll((node) => node.props.label === label && node.props.onChangeText)[0];
  }

  async function typeDates(from, to) {
    await act(async () => {
      dateField("De").props.onChangeText(from);
      dateField("Até").props.onChangeText(to);
    });
    await flush();
  }

  async function pressByAccessibilityLabel(prefix) {
    const node = renderer.root.findAll(
      (item) =>
        typeof item.props.accessibilityLabel === "string" &&
        item.props.accessibilityLabel.startsWith(prefix) &&
        typeof item.props.onPress === "function",
    )[0];
    await act(async () => {
      node.props.onPress();
    });
    await flush();
  }

  function applyButton() {
    return renderer.root.findAll(
      (node) =>
        typeof node.props.label === "string" &&
        node.props.label.startsWith("Ver ") &&
        typeof node.props.onPress === "function",
    )[0];
  }

  // O botão fixo do rodapé tem o ícone de envio; o do cartão vazio não.
  function fixedUploadButton() {
    return renderer.root.findAll(
      (node) =>
        node.props.label === "Enviar arquivo" &&
        node.props.iconLeft === "upload" &&
        typeof node.props.onPress === "function",
    )[0];
  }

  it("mostra o total, os cartões, a contagem acumulada e o botão fixo (ARQ 01)", async () => {
    await render(FilesScreen);

    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);
    expect(cardNames()).toHaveLength(10);
    expect(texts().some((text) => /^Enviado em \d{2}\/\d{2}\/\d{4}$/.test(text))).toBe(true);
    // Como nos frames, o cartão não mostra quem enviou.
    expect(hasText("Enviado por")).toBe(false);
    expect(hasText(`Mostrando 10 de ${RELEASED_TOTAL} arquivos`)).toBe(true);
    expect(button(NEXT_PAGE_LABEL)).toBeDefined();
    expect(hasText("Data")).toBe(true);
    expect(fixedUploadButton()).toBeDefined();
  });

  it("\"Mostrar mais\" acrescenta os seguintes e some no fim", async () => {
    await render(FilesScreen);
    const firstPage = cardNames();

    await press(NEXT_PAGE_LABEL);

    const loaded = Math.min(20, RELEASED_TOTAL);
    expect(cardNames()).toHaveLength(loaded);
    expect(cardNames().slice(0, 10)).toEqual(firstPage);
    expect(hasText(`Mostrando ${loaded} de ${RELEASED_TOTAL} arquivos`)).toBe(true);
    const hasNextButton =
      renderer.root.findAll((node) => /^Mostrar mais/.test(node.props.label ?? "")).length > 0;
    expect(hasNextButton).toBe(loaded < RELEASED_TOTAL);
  });

  it("mantém os carregados e oferece nova tentativa quando \"Mostrar mais\" falha", async () => {
    await render(FilesScreen);
    const spy = jest
      .spyOn(filesMock, "searchFiles")
      .mockRejectedValueOnce(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));
    try {
      await press(NEXT_PAGE_LABEL);

      expect(cardNames()).toHaveLength(10);
      expect(hasText("Não foi possível carregar os arquivos")).toBe(true);
      expect(button("Tentar novamente")).toBeDefined();
    } finally {
      spy.mockRestore();
    }
  });

  it("ordena por data e por nome, nas duas direções (seção 4.4)", async () => {
    await render(FilesScreen);
    const newestFirst = cardNames();
    expect(newestFirst[0]).toBe("Teste – falha ao carregar");

    await pressByAccessibilityLabel("Ordem:");
    expect(cardNames()[0]).not.toBe(newestFirst[0]);

    await pressByAccessibilityLabel("Ordenar por");
    expect(hasText("Nome")).toBe(true);
    const names = cardNames();
    expect(names).toEqual([...names].sort((first, second) => first.localeCompare(second)));

    await pressByAccessibilityLabel("Ordem:");
    const reversed = cardNames();
    expect(reversed).toEqual([...reversed].sort((first, second) => second.localeCompare(first)));
  });

  it("mostra o carregamento enquanto a consulta não responde (ARQ 01.5)", async () => {
    // Consulta que não responde durante o teste.
    const spy = jest.spyOn(filesMock, "searchFiles").mockReturnValue(new Promise(() => {}));
    try {
      await render(FilesScreen);

      expect(
        renderer.root.findAll((node) => node.props.accessibilityLabel === "Carregando arquivos…")
          .length,
      ).toBeGreaterThan(0);
      expect(cardNames()).toHaveLength(0);
      expect(fixedUploadButton()).toBeDefined();
    } finally {
      spy.mockRestore();
    }
  });

  it("sem files.files.read, não mostra a busca, a lista nem o botão fixo (ARQ 01.6)", async () => {
    signIn(ROLES.EMPLOYEE);
    await render(FilesScreen);

    expect(hasText("Você não tem acesso a esta área")).toBe(true);
    expect(button("Voltar ao início")).toBeDefined();
    expect(renderer.root.findAll((node) => node.props.onFilterPress)).toHaveLength(0);
    expect(button("Enviar arquivo")).toBeUndefined();
  });

  // SPEC-020, US3 cenário 1 (FR-020): sem `files.files.create`, "Enviar arquivo"
  // não aparece, nem no rodapé nem no vazio, e nenhuma criação é pedida.
  it("sem files.files.create, mostra a lista sem \"Enviar arquivo\" e não cria nada", async () => {
    const createSpy = jest.spyOn(filesMock, "createFile");
    try {
      signIn(ROLES.MANAGER);
      await render(FilesScreen);

      expect(cardNames()).toHaveLength(10);
      expect(fixedUploadButton()).toBeUndefined();
      expect(button("Enviar arquivo")).toBeUndefined();
      expect(createSpy).not.toHaveBeenCalled();
    } finally {
      createSpy.mockRestore();
    }
  });

  it("sem files.files.create, o vazio não oferece o envio", async () => {
    const spy = jest.spyOn(filesMock, "searchFiles").mockResolvedValue(page([]));
    try {
      signIn(ROLES.MANAGER);
      await render(FilesScreen);

      expect(hasText("Nenhum arquivo enviado ainda")).toBe(true);
      expect(button("Enviar arquivo")).toBeUndefined();
    } finally {
      spy.mockRestore();
    }
  });

  it("sem nenhum arquivo, mostra o vazio com o envio no cartão (ARQ 01.3)", async () => {
    const spy = jest.spyOn(filesMock, "searchFiles").mockResolvedValue(page([]));
    try {
      await render(FilesScreen);

      expect(hasText("Nenhum arquivo enviado ainda")).toBe(true);
      expect(button("Enviar arquivo")).toBeDefined();
      expect(fixedUploadButton()).toBeUndefined();
    } finally {
      spy.mockRestore();
    }
  });

  it("mostra o erro de carregamento com nova tentativa (ARQ 01.4)", async () => {
    await render(FilesScreen);
    await act(async () => {
      renderer.root
        .findAll((node) => node.props.onFilterPress && node.props.onChangeText)[0]
        .props.onChangeText("falha");
    });
    // Espera o intervalo da busca digitada (300 ms).
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 350));
    });
    await flush();

    expect(hasText("Não foi possível carregar os arquivos")).toBe(true);
    expect(button("Tentar novamente")).toBeDefined();
    expect(fixedUploadButton()).toBeDefined();
  });

  // DEC-011 (UX/UI, 2026-11-16): o ARQ 01.10 saiu das telas da busca, que só
  // devolve arquivos liberados. O cartão não tem selo de situação.
  it("não mostra selo de situação no cartão da busca (DEC-011)", async () => {
    const quarantined = {
      id: "file-q",
      name: "Fachada Hotel Batel",
      contentType: "image/jpeg",
      status: "quarantined",
      uploadedById: "user-1",
      uploadedAt: "2024-09-12T12:00:00Z",
    };
    const spy = jest.spyOn(filesMock, "searchFiles").mockResolvedValue(page([quarantined]));
    try {
      await render(FilesScreen);

      expect(cardNames()).toEqual(["Fachada Hotel Batel"]);
      expect(
        renderer.root.findAll((node) => node.props.label === "Em verificação"),
      ).toHaveLength(0);
    } finally {
      spy.mockRestore();
    }
  });

  it("conta no painel, aplica o tipo em chip e remove o filtro aplicado (ARQ 01.1, 01.7 e 01.8)", async () => {
    await render(FilesScreen);
    await openFilters();

    expect(hasText("Filtrar arquivos")).toBe(true);
    expect(applyButton().props.label).toBe(`Ver ${RELEASED_TOTAL} arquivos`);
    expect(button("Limpar")).toBeDefined();
    // Com o painel aberto, o total e "Ordenar" continuam acima da lista (ARQ 01.1).
    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);

    const pngChip = renderer.root
      .findAll((node) => node.props.accessibilityRole === "radio" && typeof node.props.onPress === "function")
      .find((node) => node.findAllByType(Text).some((text) => text.props.children === "PNG"));
    await act(async () => {
      pngChip.props.onPress();
    });
    await flush();

    const pngTotal = (
      await filesMock.searchFiles(
        { page: 1, pageSize: 1, contentType: "image/png" },
        { roles: [ROLES.ADMIN] },
      )
    ).pagination.totalItems;
    expect(applyButton().props.label).toBe(`Ver ${filesLabel(pngTotal)}`);
    expect(button("Limpar (1)")).toBeDefined();

    await act(async () => {
      applyButton().props.onPress();
    });
    await flush();

    expect(hasText("Filtrar arquivos")).toBe(false);
    expect(hasText("Tipo: PNG")).toBe(true);
    expect(hasText(filesLabel(pngTotal))).toBe(true);

    await pressByAccessibilityLabel("Remover o filtro Tipo: PNG");
    expect(hasText("Tipo: PNG")).toBe(false);
    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);
  });

  it("filtros sem resultado mostram o estado e \"Limpar busca\" limpa tudo (ARQ 01.2)", async () => {
    await render(FilesScreen);
    await openFilters();
    await typeDates("01011990", "02011990");

    expect(applyButton().props.label).toBe("Ver 0 arquivos");
    await act(async () => {
      applyButton().props.onPress();
    });
    await flush();

    expect(hasText("Nenhum arquivo encontrado")).toBe(true);
    expect(hasText("Data de envio: 01/01/1990 – 02/01/1990")).toBe(true);
    expect(fixedUploadButton()).toBeDefined();

    await press("Limpar busca");
    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);
    expect(hasText("Data de envio:")).toBe(false);
  });

  it("\"Limpar busca\" depois de uma busca sem resultado recarrega na hora, sem esperar o intervalo", async () => {
    await render(FilesScreen);
    await act(async () => {
      renderer.root
        .findAll((node) => node.props.onFilterPress && node.props.onChangeText)[0]
        .props.onChangeText("termo-sem-arquivo");
    });
    // Espera o intervalo da busca digitada (300 ms).
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 350));
    });
    await flush();
    expect(hasText("Nenhum arquivo encontrado")).toBe(true);

    // Sem esperar os 300 ms: a lista volta já na primeira carga.
    await press("Limpar busca");
    expect(hasText("Nenhum arquivo encontrado")).toBe(false);
    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);
  });

  it("recusa data inicial maior que a final sem filtrar (ARQ 01.9)", async () => {
    await render(FilesScreen);
    await openFilters();
    const searchSpy = jest.spyOn(filesMock, "searchFiles");
    try {
      await typeDates("30092024", "01092024");

      // O erro aparece ao escolher as datas, sem tocar no botão, que fica bloqueado.
      expect(hasText("A data inicial não pode ser maior que a final.")).toBe(true);
      expect(button("Limpar (1)")).toBeDefined();
      expect(applyButton().props.disabled).toBe(true);
      expect(applyButton().props.label).toBe(`Ver ${RELEASED_TOTAL} arquivos`);
      // Nenhuma consulta sai com o período inválido, e a lista não é filtrada.
      expect(searchSpy).not.toHaveBeenCalled();
      expect(hasText("Data de envio:")).toBe(false);
    } finally {
      searchSpy.mockRestore();
    }
  });

  it("recusa ao aplicar a data incompleta", async () => {
    await render(FilesScreen);
    await openFilters();
    await typeDates("3009", "");

    expect(hasText("Informe a data no formato dd/mm/aaaa.")).toBe(false);
    await act(async () => {
      applyButton().props.onPress();
    });
    await flush();

    expect(hasText("Informe a data no formato dd/mm/aaaa.")).toBe(true);
    expect(hasText("Filtrar arquivos")).toBe(true);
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
