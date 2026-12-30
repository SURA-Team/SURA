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
// O visualizador de PDF tem teste próprio (pdf-preview.test.js).
jest.mock("@/features/files/components/PdfPreview", () => ({
  __esModule: true,
  default: "PdfPreview",
}));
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
const { Dimensions, StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const StateCard = require("@/components/ui/StateCard").default;
const { pickDate } = require("@/components/ui/test-support/pick-date");
const FilesScreen = require("@/app/files/index").default;
const FilePreviewScreen = require("@/app/files/[id]/index").default;
const { resetFilesMock } = require("@/services/files/files-service.mock");
const { MOCK_FILE_UPLOADERS } = require("@/services/mocks/fixtures/files-fixtures");
const { ROLES } = require("@/services/permissions/roles");
const { colors } = require("@/theme");

// A primeira renderização das telas de arquivos pode passar dos 5 s padrão
// em máquinas mais lentas.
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

// O vazio só aparece sem pastas também (SPEC-002, ARQ 02.01).
function mockRootWithoutFolders() {
  return jest
    .spyOn(require("@/services/files/folders-service.mock"), "listFolders")
    .mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 50, totalItems: 0, totalPages: 0 },
      canCreateFolder: false,
    });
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
  jest.restoreAllMocks();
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
        node.props.testID === "enviar-arquivo-fixo" &&
        typeof node.props.onPress === "function",
    )[0];
  }

  it("mostra o total, os cartões, a contagem acumulada e o botão fixo (ARQ 01)", async () => {
    await render(FilesScreen);

    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);
    expect(cardNames()).toHaveLength(10);
    // Quem enviou e a data, na linha do cartão (ARQ 01.32).
    expect(
      texts().some((text) => /^Enviado por .+ · \d{2}\/\d{2}\/\d{4}$/.test(text)),
    ).toBe(true);
    expect(hasText(`Mostrando 10 de ${RELEASED_TOTAL} arquivos`)).toBe(true);
    expect(button(NEXT_PAGE_LABEL)).toBeDefined();
    expect(hasText("Ordenar: Data")).toBe(true);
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

    await pressByAccessibilityLabel("Ordenar por data");
    expect(hasText("Ordenar: Nome")).toBe(true);
    const names = cardNames();
    expect(names).toEqual([...names].sort((first, second) => first.localeCompare(second)));

    await pressByAccessibilityLabel("Ordem:");
    const reversed = cardNames();
    expect(reversed).toEqual([...reversed].sort((first, second) => second.localeCompare(first)));

    // De volta à data, a do envio e dos mais recentes (AJUSTE-034).
    await pressByAccessibilityLabel("Ordenar por nome");
    expect(cardNames()).toEqual(newestFirst);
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
    // O gestor do mock recebe pastas por concessão.
    const foldersSpy = mockRootWithoutFolders();
    try {
      signIn(ROLES.MANAGER);
      await render(FilesScreen);

      expect(hasText("Nenhum arquivo enviado ainda")).toBe(true);
      expect(button("Enviar arquivo")).toBeUndefined();
    } finally {
      spy.mockRestore();
      foldersSpy.mockRestore();
    }
  });

  it("sem nenhum arquivo, mostra o vazio com o envio no cartão (ARQ 01.3)", async () => {
    const spy = jest.spyOn(filesMock, "searchFiles").mockResolvedValue(page([]));
    // O `admin` vê o nome das pastas da raiz (SPEC-002, FR-024).
    const foldersSpy = mockRootWithoutFolders();
    try {
      await render(FilesScreen);

      expect(hasText("Nenhum arquivo enviado ainda")).toBe(true);
      expect(button("Enviar arquivo")).toBeDefined();
      expect(fixedUploadButton()).toBeUndefined();
    } finally {
      spy.mockRestore();
      foldersSpy.mockRestore();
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

  it("conta na folha de filtros, aplica o tipo e remove o filtro aplicado (ARQ 01.33, 01.7 e 01.8)", async () => {
    await render(FilesScreen);
    await openFilters();

    expect(hasText("Filtrar arquivos")).toBe(true);
    expect(applyButton().props.label).toBe(`Ver ${RELEASED_TOTAL} arquivos`);
    expect(button("Limpar")).toBeDefined();
    // Com o painel aberto, o total e "Ordenar" continuam acima da lista (ARQ 01.1).
    expect(hasText(filesLabel(RELEASED_TOTAL))).toBe(true);

    // "Tipo de arquivo" é um campo de escolha na folha (ARQ 01.33).
    const typeField = renderer.root.findAll(
      (node) => node.props.label === "Tipo de arquivo" && typeof node.props.onChange === "function",
    )[0];
    expect(typeField.props.options[0]).toEqual({ value: "", label: "Todos os tipos" });
    await act(async () => {
      typeField.props.onChange("image/png");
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

  it("a folha de filtros tem o calendário nas datas e os campos do frame (ARQ 01.33)", async () => {
    await render(FilesScreen);
    await openFilters();
    const flat = (node) => {
      const { style } = node.props;
      return StyleSheet.flatten(typeof style === "function" ? style({ pressed: false }) : style) ?? {};
    };
    const box = { height: 51, borderRadius: 12 };

    for (const label of ["De", "Até"]) {
      const calendar = dateField(label).findAll((node) => node.props.name === "calendar")[0];
      expect(calendar.props).toMatchObject({ size: 20, color: colors.palette.grey[500] });
      expect(flat(dateField(label).findByType(TextInput))).toMatchObject({ ...box, fontSize: 16 });
      // Com a letra do sistema maior, o campo pede mais largura e passa para a linha de baixo.
      const { fontScale } = Dimensions.get("window");
      const pair = dateField(label).findAll((node) => flat(node).flexBasis)[0];
      expect(flat(pair)).toMatchObject({ flexBasis: 58 + 95 * fontScale, minWidth: 0 });
    }
    const typeTrigger = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Tipo de arquivo" && typeof node.props.onPress === "function",
    )[0];
    expect(flat(typeTrigger)).toMatchObject(box);

    for (const label of ["Tipo de arquivo", "Responsável pelo envio", "De", "Até"]) {
      const name = renderer.root.findAllByType(Text).find((node) => node.props.children === label);
      expect(flat(name)).toMatchObject({ fontSize: 13, letterSpacing: 0, color: colors.palette.grey[600] });
    }
  });

  it("fechar a folha de filtros não muda a lista", async () => {
    await render(FilesScreen);
    await openFilters();
    await typeDates("01011990", "02011990");
    await pressByAccessibilityLabel("Fechar");

    expect(hasText("Filtrar arquivos")).toBe(false);
    expect(hasText("Data de envio:")).toBe(false);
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
    expect(renderer.root.findByType(StateCard).props.icon).toBe("search");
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

  it("as datas também vêm do calendário (ARQ 01.33)", async () => {
    await render(FilesScreen);
    await openFilters();

    await pickDate(renderer.root, "Abrir o calendário: De", new Date(2024, 8, 1));
    await pickDate(renderer.root, "Abrir o calendário: Até", new Date(2024, 8, 30));

    expect(dateField("De").props.value).toBe("01/09/2024");
    expect(dateField("Até").props.value).toBe("30/09/2024");
    expect(button("Limpar (1)")).toBeDefined();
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

describe("responsável pelo envio (SPEC-001, História 5)", () => {
  const filesMock = require("@/services/files/files-service.mock");

  function page(items) {
    return {
      items,
      pagination: { page: 1, pageSize: 10, totalItems: items.length, totalPages: 1 },
    };
  }

  const FILE = {
    id: "file-001",
    name: "Fachada Hotel Batel",
    contentType: "image/jpeg",
    status: "released",
    uploadedById: "user-1",
    uploadedAt: "2024-09-12T12:00:00Z",
  };

  it("mostra \"Enviado por\" com o nome no cartão da lista (US5-c1, ARQ 01.32)", async () => {
    jest
      .spyOn(filesMock, "searchFiles")
      .mockResolvedValue(page([{ ...FILE, uploadedByName: "Marina Souza" }]));
    await render(FilesScreen);

    expect(hasText("Enviado por Marina Souza · 12/09/2024")).toBe(true);
  });

  it("sem o nome do responsável, o cartão mostra só a data (US5-c1, FR-020)", async () => {
    jest.spyOn(filesMock, "searchFiles").mockResolvedValue(page([FILE]));
    await render(FilesScreen);

    expect(texts()).toContain("Enviado em 12/09/2024");
    expect(hasText("Enviado por")).toBe(false);
  });

  it("mostra \"Enviado por\" no detalhe e some sem o nome (US5-c1)", async () => {
    mockParams.id = "file-001";
    await render(FilePreviewScreen);
    expect(texts()).toContain("Enviado por");
    expect(hasText(MOCK_FILE_UPLOADERS[0].name)).toBe(true);
    act(() => renderer.unmount());

    jest.spyOn(filesMock, "getFile").mockResolvedValue(FILE);
    await render(FilePreviewScreen);
    expect(hasText("Informações")).toBe(true);
    expect(texts()).not.toContain("Enviado por");
  });

  it("o filtro \"Responsável pelo envio\" traz quem enviou, em ordem alfabética (US5-c2, ARQ 01.33)", async () => {
    await render(FilesScreen);
    await act(async () => {
      renderer.root.findAll((node) => node.props.onFilterPress)[0].props.onFilterPress();
    });
    await flush();

    const field = renderer.root.findAll(
      (node) => node.props.label === "Responsável pelo envio" && Array.isArray(node.props.options),
    )[0];
    const names = field.props.options.filter((option) => option.value).map((option) => option.label);
    expect(names.length).toBeGreaterThan(0);
    expect(names).toEqual([...names].sort((first, second) => first.localeCompare(second, "pt-BR")));
    expect(names).toEqual(expect.arrayContaining(MOCK_FILE_UPLOADERS.map((uploader) => uploader.name)));
    expect(hasText("Aparecem só as pessoas que enviaram arquivos que você pode ver.")).toBe(true);
  });

  it("deixa de fora das opções quem vem sem nome (FR-020)", async () => {
    jest.spyOn(filesMock, "getFileUploaderOptions").mockResolvedValue({
      items: [{ id: "user-2", name: "Carlos Lima" }, { id: "user-3" }],
      pagination: { page: 1, pageSize: 100, totalItems: 2, totalPages: 1 },
    });
    await render(FilesScreen);
    await act(async () => {
      renderer.root.findAll((node) => node.props.onFilterPress)[0].props.onFilterPress();
    });
    await flush();

    const field = renderer.root.findAll(
      (node) => node.props.label === "Responsável pelo envio" && Array.isArray(node.props.options),
    )[0];
    expect(field.props.options.map((option) => option.value)).toEqual(["", "user-2"]);
  });
});
