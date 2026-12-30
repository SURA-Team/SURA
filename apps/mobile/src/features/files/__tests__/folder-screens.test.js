// Telas de pasta (SPEC-002): início de Arquivos com as pastas (ARQ 02.01, 02.08 e
// 02.49), conteúdo da pasta (ARQ 02.02 a 02.07), criar, renomear e organizar sem
// permissão (ARQ 02.09 a 02.16), negação ao `admin` (ARQ 02.35) e exclusão (ARQ
// 02.13 e 02.14). T039, T086 e T106.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

const mockAuth = { user: null };
const mockParams = {};
const mockRouter = {
  back: jest.fn(),
  canGoBack: () => true,
  navigate: jest.fn(),
  push: jest.fn(),
  replace: jest.fn(),
  setParams: jest.fn(),
};

jest.mock("expo-router", () => ({
  router: mockRouter,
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
// A Diretoria (`files.folders.readAll`) não tem papel próprio no mock: o teste dá
// a permissão a um papel de teste.
jest.mock("@/services/mocks/fixtures/permissions-fixtures", () => {
  const actual = jest.requireActual("@/services/mocks/fixtures/permissions-fixtures");
  return {
    ...actual,
    findPermissionsByRoles: (roles) =>
      [].concat(roles ?? []).includes("test-director")
        ? [...actual.findPermissionsByRoles(["hr"]), "files.folders.readAll"]
        : actual.findPermissionsByRoles(roles),
    findGrantsByRoles: (roles) =>
      [].concat(roles ?? []).includes("test-director")
        ? [...actual.findGrantsByRoles(["hr"]), { code: "files.folders.readAll" }]
        : actual.findGrantsByRoles(roles),
  };
});

const React = require("react");
const { StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const FilesScreen = require("@/app/files/index").default;
const FolderScreen = require("@/app/files/folders/[id]/index").default;
const { resetFilesMock } = require("@/services/files/files-service.mock");
const foldersMock = require("@/services/files/folders-service.mock");
const { resetFoldersMockState } = require("@/services/files/folders-mock-state");
const { MOCK_FOLDER_IDS, MOCK_FOLDER_USERS } = require("@/services/mocks/fixtures/folders-fixtures");
const { ROLES } = require("@/services/permissions/roles");
const { colors, fontVariants, shadows } = require("@/theme");

jest.setTimeout(20000);

const IDS = MOCK_FOLDER_IDS;
let renderer;

async function render(Component) {
  await act(async () => {
    renderer = create(React.createElement(Component));
  });
  await flush();
}

async function flush() {
  for (let index = 0; index < 6; index += 1) {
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

const hasText = (text) => texts().some((value) => value.includes(text));

function pressable(label) {
  return renderer.root.findAll(
    (node) =>
      (node.props.label === label || node.props.accessibilityLabel === label) &&
      typeof node.props.onPress === "function",
  )[0];
}

async function press(label) {
  const target = pressable(label);
  if (!target) throw new Error(`sem o botão "${label}"`);
  await act(async () => {
    await target.props.onPress();
  });
  await flush();
}

async function type(placeholderOrLabel, value) {
  const input = renderer.root
    .findAllByType(TextInput)
    .find(
      (node) =>
        node.props.placeholder === placeholderOrLabel || node.props.accessibilityLabel === placeholderOrLabel,
    );
  if (!input) throw new Error(`sem o campo "${placeholderOrLabel}"`);
  await act(async () => {
    input.props.onChangeText(value);
  });
}

function flatStyle(node) {
  const { style } = node.props;
  return StyleSheet.flatten(typeof style === "function" ? style({ pressed: false }) : style) ?? {};
}

/** Estilo dos textos com exatamente esse conteúdo, na ordem em que aparecem. */
function textStyles(content) {
  return renderer.root
    .findAllByType(Text)
    .filter((node) => node.props.children === content)
    .map(flatStyle);
}

function icon(name) {
  return renderer.root.findAll((node) => node.props.name === name && node.props.size !== undefined)[0];
}

function input(label) {
  return renderer.root.findAllByType(TextInput).find((node) => node.props.accessibilityLabel === label);
}

/** Cartão, seta e texto da busca, iguais no início e dentro da pasta. */
function expectFolderListLikeFrame(folderId, searchLabel) {
  const row = renderer.root.findAll((node) => node.props.testID === `folder-${folderId}`)[0];
  let card = row.parent;
  while (!flatStyle(card).borderWidth) card = card.parent;
  expect(flatStyle(card)).toMatchObject({ borderRadius: 16, borderColor: colors.palette.grey[200] });
  expect(Object.keys(flatStyle(card)).filter((key) => /^(shadow|elevation|boxShadow)/.test(key))).toEqual([]);
  expect(row.findAll((node) => node.props.name === "chevron-right")[0].props).toMatchObject({
    color: colors.palette.grey[400],
    size: 16,
  });
  expect(input(searchLabel).props.placeholderTextColor).toBe(colors.palette.grey[500]);
}

function expectUploadWiderThanNewFolder() {
  expect(flatStyle(pressable("Enviar arquivo")).flex).toBeGreaterThan(flatStyle(pressable("Nova pasta")).flex);
}

/** A barra de baixo tem a sombra leve de todos os frames. */
function expectActionBarShadow(label) {
  let bar = pressable(label);
  while (bar && !flatStyle(bar).borderTopWidth) bar = bar.parent;
  expect(flatStyle(bar)).toMatchObject(shadows.actionBar);
}

/** Título do pop-up em Inter 22 (ARQ 02.10, 02.13 e 02.14). */
function expectFrameModalTitle(title) {
  expect(textStyles(title).pop()).toMatchObject({
    ...fontVariants.inter.bold,
    fontSize: 22,
    lineHeight: 32,
    color: colors.palette.grey[900],
  });
}

function signIn(roles, userId) {
  mockAuth.user = { id: userId, roles };
}

function openFolderRoute(id, name) {
  for (const key of Object.keys(mockParams)) delete mockParams[key];
  Object.assign(mockParams, { id, ...(name ? { name } : {}) });
}

const asFinance = () => signIn([ROLES.HR], MOCK_FOLDER_USERS.FINANCE_MANAGER);
const asHotelManager = () => signIn([ROLES.MANAGER], MOCK_FOLDER_USERS.HOTEL_MANAGER);
const asMember = () => signIn([ROLES.MANAGER], MOCK_FOLDER_USERS.MEMBER);
const asAdmin = () => signIn([ROLES.ADMIN], MOCK_FOLDER_USERS.ADMIN);

beforeEach(() => {
  resetFilesMock();
  resetFoldersMockState();
  jest.clearAllMocks();
  openFolderRoute(undefined);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("início de Arquivos com pastas (ARQ 02.01, 02.08 e 02.49)", () => {
  it("mostra as pastas que a pessoa acessa e os arquivos fora de pastas", async () => {
    asFinance();
    await render(FilesScreen);

    expect(hasText("Contratos")).toBe(true);
    expect(hasText("Pasta vazia")).toBe(true);
    // A pasta do RH não é do Financeiro nem foi concedida ao perfil de RH.
    expect(hasText("Documentos admissionais")).toBe(false);
    expect(texts().some((text) => text.startsWith("Arquivos fora de pastas · "))).toBe(true);
    // Só a raiz: as subpastas ficam dentro da pasta.
    expect(hasText("2025")).toBe(false);
  });

  it("lista as pastas sem sombra, com a seta e a busca cinza, e \"Enviar arquivo\" mais largo (ARQ 02.01)", async () => {
    asFinance();
    await render(FilesScreen);

    expectFolderListLikeFrame(IDS.CONTRACTS, "Buscar arquivo ou pasta");
    expectUploadWiderThanNewFolder();
    expectActionBarShadow("Enviar arquivo");
  });

  it("oferece \"Nova pasta\" só quando o servidor diz que a pessoa pode criar (FR-001)", async () => {
    asFinance();
    await render(FilesScreen);
    expect(pressable("Nova pasta")).toBeDefined();

    act(() => renderer.unmount());
    asHotelManager();
    await render(FilesScreen);
    expect(pressable("Nova pasta")).toBeUndefined();
  });

  it("mostra a subpasta acessada sem a pasta-mãe junto das pastas da raiz (ARQ 02.49)", async () => {
    asMember();
    await render(FilesScreen);

    expect(hasText("Notas fiscais 2026")).toBe(true);
    expect(hasText("Fiscal")).toBe(false);
  });

  it("na visão da Diretoria, agrupa as pastas pela unidade dona (ARQ 02.08, T086)", async () => {
    signIn(["test-director"], "diretor-teste");
    await render(FilesScreen);

    expect(hasText("Acesso da Diretoria: vale para todas as unidades.")).toBe(true);
    expect(hasText("Documentos admissionais")).toBe(true);
    expect(hasText("Fotos das propriedades")).toBe(true);
    expect(hasText("Hotel Batel")).toBe(true);
  });
});

describe("conteúdo da pasta (ARQ 02.02 a 02.07)", () => {
  it("mostra o carregamento enquanto a pasta não chega (ARQ 02.04)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    act(() => {
      renderer = create(React.createElement(FolderScreen));
    });

    expect(renderer.root.findAll((node) => node.props.label === "Carregando a pasta…").length).toBeGreaterThan(0);
    await flush();
    expect(hasText("Contrato Hotel Batel")).toBe(true);
  });

  it("mostra as subpastas, os arquivos e quem acessa (ARQ 02.02)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);

    expect(hasText("2025")).toBe(true);
    expect(hasText("2026")).toBe(true);
    expect(hasText("Arquivos · 2")).toBe(true);
    expect(hasText("Contrato Hotel Batel")).toBe(true);
    expect(texts()).toContain("Do setor Financeiro · acesso: Gestor e Hotel Batel");
  });

  it("mostra \"Voltar\", o caminho todo cinza e o título do frame (ARQ 02.02 e 02.03)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS_2025, "2025");
    await render(FolderScreen);

    expect(textStyles("Voltar")[0]).toMatchObject({
      ...fontVariants.inter.medium,
      fontSize: 16,
      color: colors.brand.deep,
    });
    // "Arquivos › Contratos › 2025": o último nome é igual aos outros.
    const pathItem = { ...fontVariants.inter.medium, fontSize: 13, color: colors.palette.grey[500] };
    expect(textStyles("›")).toHaveLength(2);
    for (const label of ["Arquivos", "›", "Contratos", "2025"]) {
      expect(textStyles(label)[0]).toMatchObject(pathItem);
    }
    expect(textStyles("2025")[1]).toMatchObject({
      ...fontVariants.inter.bold,
      fontSize: 22,
      color: colors.palette.grey[900],
    });
  });

  it("o caminho leva às pastas de cima", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS_2025, "2025");
    await render(FolderScreen);
    const link = (label) =>
      renderer.root.findAll(
        (node) =>
          node.props.accessibilityRole === "link" &&
          typeof node.props.onPress === "function" &&
          node.findAllByType(Text).some((text) => text.props.children === label),
      )[0];

    // 44 de toque, sem alcançar o meio da linha de cima quando o caminho ocupa duas.
    const lineHeight = textStyles("Contratos")[0].lineHeight;
    const { top, bottom } = link("Contratos").props.hitSlop;
    expect(top + lineHeight + bottom).toBeGreaterThanOrEqual(44);
    expect(top).toBeLessThan(lineHeight / 2);

    act(() => link("Contratos").props.onPress());
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: "/files/folders/[id]",
      params: { id: IDS.CONTRACTS, name: "Contratos" },
    });
    act(() => link("Arquivos").props.onPress());
    expect(mockRouter.replace).toHaveBeenCalledWith("/files");
  });

  it("lista as subpastas sem sombra, com a seta e a busca cinza, e \"Enviar arquivo\" mais largo (ARQ 02.02)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);

    expectFolderListLikeFrame(IDS.CONTRACTS_2025, "Buscar em Contratos");
    expectUploadWiderThanNewFolder();
    expectActionBarShadow("Enviar arquivo");
  });

  it("mostra o vazio da pasta sem conteúdo (ARQ 02.03)", async () => {
    asFinance();
    openFolderRoute(IDS.EMPTY, "Pasta vazia");
    await render(FolderScreen);

    expect(hasText("Esta pasta está vazia")).toBe(true);
    expect(hasText("Envie um arquivo ou crie uma subpasta.")).toBe(true);
    const search = renderer.root
      .findAllByType(TextInput)
      .find((node) => node.props.placeholder === "Buscar em Pasta vazia");
    expect(search).toBeUndefined();
    expect(icon("archive").props).toMatchObject({ size: 32, color: colors.palette.grey[500] });
    for (const label of ["Enviar arquivo", "Nova pasta"]) {
      expect(textStyles(label)).toHaveLength(1);
      expect(textStyles(label)[0]).toMatchObject({ ...fontVariants.inter.semiBold, fontSize: 16 });
      expect(flatStyle(pressable(label)).borderRadius).toBe(12);
    }
  });

  it("a pasta vazia diz \"pasta vazia\" depois do dono, e se tem acesso próprio (ARQ 02.03)", async () => {
    asFinance();
    openFolderRoute(IDS.EMPTY, "Pasta vazia");
    await render(FolderScreen);
    expect(texts()).toContain("Do setor Financeiro · pasta vazia · acesso: só a unidade dona");

    act(() => renderer.unmount());
    await foldersMock.createFolderGrant(
      IDS.EMPTY,
      { type: "property", propertyId: "property-batel" },
      { roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER },
    );
    await render(FolderScreen);
    expect(texts()).toContain("Do setor Financeiro · pasta vazia · com acesso próprio");
  });

  it("mostra a busca sem resultado com \"Limpar busca\" (ARQ 02.05)", async () => {
    jest.useFakeTimers();
    try {
      asFinance();
      openFolderRoute(IDS.CONTRACTS, "Contratos");
      await render(FolderScreen);
      expect(pressable("Nova pasta")).toBeDefined();
      await type("Buscar em Contratos", "zzz");
      await act(async () => {
        jest.advanceTimersByTime(1000);
      });
      await flush();

      expect(hasText("Nada encontrado em Contratos")).toBe(true);
      expect(pressable("Limpar busca")).toBeDefined();
      expect(pressable("Nova pasta")).toBeUndefined();
    } finally {
      jest.useRealTimers();
    }
  });

  it("mostra a falha de carregamento com \"Tentar novamente\" (ARQ 02.06)", async () => {
    const spy = jest
      .spyOn(foldersMock, "getFolder")
      .mockRejectedValueOnce(Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }));
    try {
      asFinance();
      openFolderRoute(IDS.CONTRACTS, "Contratos");
      await render(FolderScreen);

      expect(hasText("Não foi possível abrir a pasta")).toBe(true);
      await press("Tentar novamente");
      expect(hasText("Arquivos · 2")).toBe(true);
    } finally {
      spy.mockRestore();
    }
  });

  it("nega a pasta sem acesso, sem mostrar o conteúdo (ARQ 02.07)", async () => {
    asMember();
    openFolderRoute(IDS.FISCAL, "Fiscal");
    await render(FolderScreen);

    expect(hasText("Você não tem acesso a esta pasta")).toBe(true);
    expect(hasText("Notas fiscais 2026")).toBe(false);
    expect(pressable("Voltar para Arquivos")).toBeDefined();
  });

  it("lista ao admin o nome das pastas da raiz, com cadeado, e abre a negação (FR-024)", async () => {
    asAdmin();
    await render(FilesScreen);

    const label = "Pasta, Contratos, do Financeiro, sem acesso";
    expect(pressable(label)).toBeDefined();
    // A subpasta não entra, e o admin não ganha a criação de pasta.
    expect(pressable("Pasta, 2026, do Financeiro, sem acesso")).toBeUndefined();
    expect(pressable("Nova pasta")).toBeUndefined();
    await press(label);

    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: "/files/folders/[id]",
      params: { id: IDS.CONTRACTS, name: "Contratos" },
    });
  });

  it("ao admin negado, oferece o acesso de emergência (ARQ 02.35)", async () => {
    asAdmin();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);

    expect(hasText("O administrador não acessa o conteúdo das pastas")).toBe(true);
    // Cadeado preto de 32 e botões com letra 16, como no frame.
    expect(icon("lock").props).toMatchObject({ color: "#000000", size: 32 });
    for (const label of ["Abrir acesso de emergência", "Voltar para Arquivos"]) {
      expect(textStyles(label)[0]).toMatchObject({ ...fontVariants.inter.semiBold, fontSize: 16, lineHeight: 20 });
    }
    await press("Abrir acesso de emergência");
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: "/files/folders/[id]/emergency",
      params: { id: IDS.CONTRACTS, name: "Contratos" },
    });
  });

  it("envia arquivo para a pasta com o folderId dela (FR-021)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);
    await press("Enviar arquivo");

    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: "/files/upload",
      params: { folderId: IDS.CONTRACTS, folderName: "Contratos" },
    });
  });
});

describe("criar, renomear e organizar (ARQ 02.09 a 02.16)", () => {
  it("cria a subpasta e avisa onde ela foi criada", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);

    await press("Nova pasta");
    await type("Nome da pasta", "2027");
    await press("Criar pasta");

    expect(hasText("Pasta \"2027\" criada em Contratos.")).toBe(true);
    expect(hasText("2027")).toBe(true);
  });

  it("desenha o pop-up \"Nova pasta\" como no frame (ARQ 02.10)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);
    await press("Nova pasta");

    expectFrameModalTitle("Nova pasta");
    expect(icon("archive").props.size).toBe(32);
    expect(textStyles("Nome da pasta")[0]).toMatchObject({
      fontSize: 13,
      letterSpacing: 0,
      color: colors.palette.grey[600],
    });
    expect(flatStyle(input("Nome da pasta"))).toMatchObject({ height: 53, borderRadius: 12, fontSize: 16 });
    // Com foco, a borda roxa do frame.
    act(() => input("Nome da pasta").props.onFocus?.({}));
    expect(renderer.root.findAll((node) => node.props.testID === "field-focus-border").length).toBeGreaterThan(0);
  });

  it("mostra no campo o nome repetido no mesmo nível (ARQ 02.11, FR-023)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);

    await press("Nova pasta");
    await type("Nome da pasta", "2025");
    await press("Criar pasta");

    expect(hasText('Já existe uma pasta "2025" em Contratos. Escolha outro nome.')).toBe(true);
  });

  it("renomeia a pasta e troca o título (ARQ 02.12)", async () => {
    asFinance();
    openFolderRoute(IDS.EMPTY, "Pasta vazia");
    await render(FolderScreen);

    await press("Ações da pasta");
    await press("Renomear pasta");
    await type("Nome da pasta", "Rascunhos");
    await press("Salvar nome");

    expect(hasText("Rascunhos")).toBe(true);
  });

  it("recusa renomear para o nome de uma irmã, sem diferenciar maiúsculas (ARQ 02.11, US1-c12)", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS_2025, "2025");
    await render(FolderScreen);

    await press("Ações da pasta");
    await press("Renomear pasta");
    await type("Nome da pasta", "2026");
    await press("Salvar nome");

    expect(hasText('Já existe uma pasta "2026" em Contratos. Escolha outro nome.')).toBe(true);
  });

  it("sem files.files.create, renomear leva ao aviso de permissão (ARQ 02.15)", async () => {
    asHotelManager();
    openFolderRoute(IDS.MANUALS, "Manuais e procedimentos");
    await render(FolderScreen);

    await press("Ações da pasta");
    await press("Renomear pasta");

    expect(hasText("Sem permissão para organizar")).toBe(true);
    expect(pressable("Enviar arquivo")).toBeUndefined();
  });
});

describe("excluir pasta (ARQ 02.13 e 02.14, T106)", () => {
  it("pede confirmação e exclui a pasta vazia", async () => {
    asFinance();
    openFolderRoute(IDS.EMPTY, "Pasta vazia");
    await render(FolderScreen);

    await press("Ações da pasta");
    await press("Excluir pasta");
    expect(hasText("Excluir a pasta Pasta vazia?")).toBe(true);
    expectFrameModalTitle("Excluir a pasta Pasta vazia?");
    expect(flatStyle(pressable("Sim, excluir pasta")).backgroundColor).toBe("#A9302D");

    await press("Sim, excluir pasta");
    expect(mockRouter.back).toHaveBeenCalled();
    await expect(foldersMock.getFolder(IDS.EMPTY, { roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER }))
      .rejects.toMatchObject({ code: "FOLDER_NOT_FOUND" });
  });

  it("recusa a exclusão da pasta com conteúdo e diz o que ela tem", async () => {
    asFinance();
    openFolderRoute(IDS.CONTRACTS, "Contratos");
    await render(FolderScreen);

    await press("Ações da pasta");
    await press("Excluir pasta");
    await press("Sim, excluir pasta");

    expect(hasText("Contratos ainda tem conteúdo")).toBe(true);
    expectFrameModalTitle("Contratos ainda tem conteúdo");
    expect(mockRouter.back).not.toHaveBeenCalled();
    expect(await foldersMock.getFolder(IDS.CONTRACTS, { roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER }))
      .toMatchObject({ id: IDS.CONTRACTS });
  });

  it("mantém a pasta em \"Manter pasta\"", async () => {
    asFinance();
    openFolderRoute(IDS.EMPTY, "Pasta vazia");
    await render(FolderScreen);

    await press("Ações da pasta");
    await press("Excluir pasta");
    await press("Manter pasta");

    expect(mockRouter.back).not.toHaveBeenCalled();
    expect(hasText("Esta pasta está vazia")).toBe(true);
  });
});
