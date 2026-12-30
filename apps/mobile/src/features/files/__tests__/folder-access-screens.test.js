// Telas de acesso (SPEC-002, US2; T062): quem pode acessar a pasta (ARQ 02.17 a
// 02.26), sem a contagem de pessoas (`DEC-066` q2), e o acesso do arquivo (ARQ
// 02.27 e 02.28), com as concessões da pasta copiadas (US2-c7).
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
// O controle usa o Reanimated, que não roda no Jest: aqui ele só repassa as props.
jest.mock("@/components/ui/SegmentedControl", () => {
  const { View } = require("react-native");
  return {
    __esModule: true,
    SEGMENTED_CONTROL_APPEARANCES: { SOFT: "soft" },
    default: function MockSegmentedControl(props) {
      return require("react").createElement(View, props);
    },
  };
});
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { ScrollView } = require("react-native");
  return function MockScrollView({ extraBottomInset, ...props }) {
    return require("react").createElement(ScrollView, props);
  };
});

const React = require("react");
const { StyleSheet, Text, TextInput, View } = require("react-native");
const { act, create } = require("react-test-renderer");
const AppModal = require("@/components/ui/AppModal").default;
const { avatarColor } = require("@/components/ui/Avatar");
const ToggleSwitch = require("@/components/ui/ToggleSwitch").default;
const FolderAccessScreen = require("@/app/files/folders/[id]/access").default;
const FileAccessScreen = require("@/app/files/folders/[id]/files/[fileId]/access").default;
const { resetFilesMock } = require("@/services/files/files-service.mock");
const foldersMock = require("@/services/files/folders-service.mock");
const { resetFoldersMockState } = require("@/services/files/folders-mock-state");
const { MOCK_FOLDER_IDS, MOCK_FOLDER_USERS } = require("@/services/mocks/fixtures/folders-fixtures");
const { ROLES } = require("@/services/permissions/roles");
const { shadows } = require("@/theme");

jest.setTimeout(20000);

const IDS = MOCK_FOLDER_IDS;
const FINANCE = { roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER };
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

const styleOf = (node) => StyleSheet.flatten(node.props.style);
const textStyle = (content) =>
  styleOf(renderer.root.findAllByType(Text).find((node) => node.props.children === content));

/** Estilo do contêiner mais próximo do texto que tem o traço pedido. */
function surroundingStyle(content, property) {
  let node = renderer.root.findAllByType(Text).find((text) => text.props.children === content);
  while (!styleOf(node)?.[property]) node = node.parent;
  return styleOf(node);
}

function pressable(label) {
  return renderer.root.findAll(
    (node) =>
      (node.props.label === label || node.props.accessibilityLabel === label) &&
      typeof node.props.onPress === "function",
  )[0];
}

/** Estilo de um botão que muda ao toque, no repouso. */
const restingStyle = (label) => StyleSheet.flatten(pressable(label).props.style({ pressed: false }));

const iconIn = (node, name) =>
  node.findAll((child) => child.props.name === name && child.props.size !== undefined)[0];

/** Textos da linha da lista em que está o botão. */
function surroundingTexts(label) {
  let node = pressable(label);
  while (!String(node.props.testID ?? "").startsWith("grant-")) node = node.parent;
  return node.findAllByType(Text).map((text) => text.props.children);
}

async function openUnits() {
  await press("Dar acesso");
  const segmented = renderer.root.findAll((node) => node.props.accessibilityLabel === "Dar acesso por")[0];
  await act(async () => segmented.props.onChange("unit"));
  await flush();
  return segmented;
}

async function press(label) {
  const target = pressable(label);
  if (!target) throw new Error(`sem o botão "${label}"`);
  await act(async () => {
    await target.props.onPress();
  });
  await flush();
}

function signIn(context) {
  mockAuth.user = { id: context.userId, roles: context.roles };
}

function route(params) {
  for (const key of Object.keys(mockParams)) delete mockParams[key];
  Object.assign(mockParams, params);
}

const activeGrants = async (folderId = IDS.CONTRACTS) =>
  (await foldersMock.getFolderAccess(folderId, FINANCE)).grants;

beforeEach(() => {
  resetFilesMock();
  resetFoldersMockState();
  jest.clearAllMocks();
  route({ id: IDS.CONTRACTS, name: "Contratos" });
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("acesso da pasta (ARQ 02.17 a 02.26)", () => {
  it("lista quem acessa por perfil, unidade e pessoa, sem contagem de pessoas (ARQ 02.17)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    expect(hasText("Quem pode acessar")).toBe(true);
    expect(hasText("Pasta do setor Financeiro (Sede Curitiba)")).toBe(true);
    expect(hasText("POR PERFIL · 1")).toBe(true);
    expect(hasText("POR UNIDADE · 1")).toBe(true);
    expect(hasText("POR PESSOA (EXCEÇÃO) · 1")).toBe(true);
    expect(hasText("Gestor")).toBe(true);
    expect(hasText("Hotel Batel")).toBe(true);
    expect(texts().some((text) => /\d+ pessoas? acessa/.test(text))).toBe(false);
    expect(pressable("Salvar acesso").props.disabled).toBe(true);
  });

  it("\"Voltar\", título e caixa lilás seguem o Figma (ARQ 02.17)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    expect(textStyle("Voltar")).toMatchObject({
      fontFamily: "Inter_500Medium",
      fontSize: 16,
      color: "#1A1265",
    });
    expect(textStyle("Quem pode acessar")).toMatchObject({
      fontFamily: "Inter_700Bold",
      fontSize: 22,
      lineHeight: 32,
      color: "#131927",
    });
    expect(textStyle("Pasta do setor Financeiro (Sede Curitiba)").color).toBe("#1A1265");
    const owner = texts().find((text) => text.startsWith("Os responsáveis do Financeiro"));
    expect(textStyle(owner)).toMatchObject({ fontSize: 13, color: "#4D5461" });
    expect(surroundingStyle("Cancelar", "borderTopWidth")).toMatchObject(shadows.actionBar);
  });

  it("a lista de quem acessa tem o X, os títulos e as linhas do Figma (ARQ 02.17)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    for (const title of ["POR PERFIL · 1", "POR UNIDADE · 1", "POR PESSOA (EXCEÇÃO) · 1"]) {
      expect(textStyle(title)).toMatchObject({
        fontFamily: "Inter_600SemiBold",
        fontSize: 13,
        lineHeight: 19,
        color: "#4D5461",
      });
      expect(textStyle(title)).not.toHaveProperty("letterSpacing");
    }

    const remove = pressable("Retirar o acesso de Gestor");
    expect(iconIn(remove, "x").props).toMatchObject({ color: "#6D717F", size: 20 });
    // Caixa de 32 com 10 de folga em cada lado: 52 de toque, acima dos 44.
    expect(restingStyle("Retirar o acesso de Gestor")).toMatchObject({ width: 32, height: 32 });
    expect(remove.props.hitSlop).toBe(10);

    expect(textStyle("Gestor")).toMatchObject({ fontSize: 16, lineHeight: 23, color: "#131927" });
    expect(textStyle("Perfil")).toMatchObject({ fontSize: 13, lineHeight: 19, color: "#6D717F" });
    expect(surroundingStyle("Gestor", "gap").gap).toBe(4);
    expect(surroundingStyle("Gestor", "paddingVertical").paddingVertical).toBe(12);
    expect(surroundingStyle("Gestor", "borderWidth")).toMatchObject({
      borderRadius: 16,
      paddingHorizontal: 16,
      paddingVertical: 4,
      borderColor: "#E5E7EA",
    });
  });

  it("o círculo da pessoa é colorido, com as iniciais brancas (ARQ 02.17)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    expect(textStyle("FR")).toMatchObject({ fontSize: 18, color: "#FFFFFF" });
    expect(surroundingStyle("FR", "backgroundColor")).toMatchObject({
      width: 40,
      height: 40,
      backgroundColor: avatarColor("Fernanda Rocha"),
    });
  });

  it("mostra o vazio quando só a unidade dona acessa (ARQ 02.18)", async () => {
    signIn(FINANCE);
    route({ id: IDS.EMPTY, name: "Pasta vazia" });
    await render(FolderAccessScreen);

    expect(hasText("Só o Financeiro acessa esta pasta")).toBe(true);
    expect(pressable("Dar acesso")).toBeDefined();
  });

  it("mostra a falha de carregamento e tenta de novo (ARQ 02.20)", async () => {
    const spy = jest
      .spyOn(foldersMock, "getFolderAccess")
      .mockRejectedValueOnce(Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }));
    try {
      signIn(FINANCE);
      await render(FolderAccessScreen);
      expect(hasText("Não foi possível carregar o acesso")).toBe(true);

      await press("Tentar novamente");
      expect(hasText("POR PERFIL · 1")).toBe(true);
    } finally {
      spy.mockRestore();
    }
  });

  it("a quem não é responsável, mostra só a lista, sem dar nem tirar acesso (ARQ 02.21, US2-c3)", async () => {
    signIn({ roles: [ROLES.MANAGER], userId: MOCK_FOLDER_USERS.HOTEL_MANAGER });
    await render(FolderAccessScreen);

    expect(hasText("Você pode ver quem acessa, mas só os responsáveis do Financeiro dão ou tiram acesso.")).toBe(true);
    expect(pressable("Dar acesso")).toBeUndefined();
    expect(pressable("Retirar o acesso de Gestor")).toBeUndefined();
    expect(pressable("Salvar acesso")).toBeUndefined();
  });

  it("dá acesso a uma unidade pelas opções do servidor e salva (ARQ 02.22, 02.24 e 02.26)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    await openUnits();
    // A propriedade que já tem acesso não aparece de novo.
    expect(pressable("Hotel Batel, Propriedade")).toBeUndefined();
    await press("Hotel Centro, Propriedade");
    await press("Dar acesso a 1 unidade");

    expect(hasText("POR UNIDADE · 2")).toBe(true);
    await press("Salvar acesso");

    expect(mockRouter.navigate).toHaveBeenCalledWith({
      pathname: "/files/folders/[id]",
      params: { id: IDS.CONTRACTS, name: "Contratos", notice: "accessSaved" },
    });
    expect((await activeGrants()).some((grant) => grant.propertyId === "property-centro")).toBe(true);
  });

  it("a folha \"Dar acesso\" tem o título, o seletor, a busca e as linhas do Figma (ARQ 02.22)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);
    const segmented = await openUnits();

    const title = renderer.root
      .findAllByType(Text)
      .find((node) => node.props.children === "Dar acesso" && node.props.accessibilityRole === "header");
    expect(styleOf(title)).toMatchObject({
      fontFamily: "Inter_700Bold",
      fontSize: 18,
      lineHeight: 26,
      color: "#131927",
    });
    expect(segmented.props.appearance).toBe("soft");
    const hint = "Toda a unidade passa a acessar Contratos. As subpastas precisam de acesso próprio.";
    expect(textStyle(hint)).toMatchObject({ fontSize: 13, lineHeight: 19, color: "#6D717F" });

    const search = renderer.root
      .findAllByType(TextInput)
      .find((node) => node.props.placeholder === "Buscar setor ou propriedade");
    expect(search.props.placeholderTextColor).toBe("#6D717F");
    let frame = search;
    while (!styleOf(frame)?.borderWidth) frame = frame.parent;
    expect(styleOf(frame).borderRadius).toBe(12);

    expect(textStyle("Hotel Centro")).toMatchObject({ fontSize: 16, lineHeight: 23, color: "#131927" });
    expect(textStyle("Setor da sede")).toMatchObject({ fontSize: 13, lineHeight: 19, color: "#6D717F" });
    expect(surroundingStyle("Hotel Centro", "gap").gap).toBe(4);
    expect(surroundingStyle("Hotel Centro", "borderWidth")).toMatchObject({ borderRadius: 16, paddingVertical: 4 });

    const box = () =>
      pressable("Hotel Centro, Propriedade")
        .findAllByType(View)
        .map(styleOf)
        .find((style) => style?.borderWidth);
    expect(box()).toMatchObject({ width: 22, borderRadius: 6, borderWidth: 2, borderColor: "#9EA2AE" });
    await press("Hotel Centro, Propriedade");
    expect(box()).toMatchObject({ borderColor: "#4A45C0", backgroundColor: "#4A45C0" });
  });

  it("o setor da sede aparece como \"Setor da sede\" na folha e, depois de escolhido, na lista (ARQ 02.17 e 02.22)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);
    await openUnits();

    expect(hasText("Setor · Sede Curitiba")).toBe(false);
    await press("RH, Setor da sede");
    await press("Dar acesso a 1 unidade");

    expect(hasText("POR UNIDADE · 2")).toBe(true);
    expect(pressable("Retirar o acesso de RH")).toBeDefined();
    expect(surroundingTexts("Retirar o acesso de RH")).toContain("Setor da sede");
  });

  it("confirma a retirada sem contagem e retira ao salvar (ARQ 02.23, US2-c2)", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    await press("Retirar o acesso de Gestor");
    expect(hasText("Retirar o acesso do Gestor?")).toBe(true);
    expect(
      hasText("Quem tem o perfil Gestor deixa de acessar Contratos. Subpastas e arquivos com acesso próprio não mudam."),
    ).toBe(true);
    expect(textStyle("Retirar o acesso do Gestor?")).toMatchObject({
      fontFamily: "Inter_700Bold",
      fontSize: 22,
    });
    expect(styleOf(pressable("Sim, retirar acesso")).backgroundColor).toBe("#A9302D");
    await press("Sim, retirar acesso");
    expect(hasText("POR PERFIL")).toBe(false);

    await press("Salvar acesso");
    expect((await activeGrants()).some((grant) => grant.type === "role")).toBe(false);
  });

  it("em \"Manter acesso\", não muda nada", async () => {
    signIn(FINANCE);
    await render(FolderAccessScreen);

    await press("Retirar o acesso de Gestor");
    await press("Manter acesso");

    expect(hasText("POR PERFIL · 1")).toBe(true);
    expect(pressable("Salvar acesso").props.disabled).toBe(true);
  });

  it("na falha ao salvar, mantém as escolhas marcadas (ARQ 02.25)", async () => {
    const spy = jest
      .spyOn(foldersMock, "deleteFolderGrant")
      .mockRejectedValueOnce(Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }));
    try {
      signIn(FINANCE);
      await render(FolderAccessScreen);

      await press("Retirar o acesso de Gestor");
      await press("Sim, retirar acesso");
      await press("Salvar acesso");

      expect(hasText("Não foi possível salvar o acesso. Suas escolhas continuam marcadas.")).toBe(true);
      expect(hasText("POR PERFIL")).toBe(false);
      expect(mockRouter.navigate).not.toHaveBeenCalled();

      await press("Tentar novamente");
      expect((await activeGrants()).some((grant) => grant.type === "role")).toBe(false);
    } finally {
      spy.mockRestore();
    }
  });
});

describe("acesso do arquivo (ARQ 02.27 e 02.28)", () => {
  beforeEach(() => {
    route({ id: IDS.CONTRACTS, fileId: "file-contrato-batel", folderName: "Contratos", fileName: "Contrato Hotel Batel" });
  });

  const toggle = () => renderer.root.findAllByType(ToggleSwitch)[0];

  it("seguindo a pasta, mostra as concessões da pasta, só leitura (ARQ 02.27)", async () => {
    signIn(FINANCE);
    await render(FileAccessScreen);

    expect(hasText("Usar o mesmo acesso da pasta Contratos")).toBe(true);
    expect(hasText("Quem acessa a pasta acessa este arquivo.")).toBe(true);
    expect(toggle().props.value).toBe(true);
    expect(hasText("Gestor")).toBe(true);
    expect(pressable("Retirar o acesso de Gestor")).toBeUndefined();
    expect(pressable("Concluir")).toBeDefined();
  });

  it("com acesso próprio, começa com a cópia das concessões da pasta (ARQ 02.28, US2-c7)", async () => {
    signIn(FINANCE);
    await render(FileAccessScreen);

    await act(async () => toggle().props.onChange(false));
    await flush();

    expect(toggle().props.value).toBe(false);
    expect(hasText("Este arquivo passa a ter acesso próprio.")).toBe(true);
    expect(hasText("Os responsáveis do Financeiro e a Diretoria continuam com acesso.")).toBe(true);
    expect(hasText("Gestor")).toBe(true);
    expect(hasText("Hotel Batel")).toBe(true);
    expect(pressable("Retirar o acesso de Gestor")).toBeDefined();
    expect(iconIn(pressable("Retirar o acesso de Gestor"), "x").props.color).toBe("#6D717F");
    const fileAccess = await foldersMock.getFileAccess(IDS.CONTRACTS, "file-contrato-batel", FINANCE);
    expect(fileAccess.mode).toBe("own");
    expect(fileAccess.grants.map((grant) => grant.type).sort()).toEqual(["property", "role"]);
  });

  it("o aviso de acesso próprio tem o amarelo e o texto marrom do Figma (ARQ 02.28)", async () => {
    await foldersMock.setFileAccessMode(IDS.CONTRACTS, "file-contrato-batel", { mode: "own" }, FINANCE);
    signIn(FINANCE);
    await render(FileAccessScreen);

    const notice = renderer.root
      .findAllByType(View)
      .find((node) => node.props.accessibilityRole === "alert");
    expect(styleOf(notice)).toMatchObject({ backgroundColor: "#FFF3D6", borderRadius: 12 });
    expect(styleOf(notice).borderWidth).toBeUndefined();
    const message = texts().find((text) => text.startsWith("Este arquivo passa a ter acesso próprio."));
    expect(textStyle(message)).toMatchObject({ fontFamily: "Inter_500Medium", color: "#7A4A00" });
  });

  it("voltar a seguir a pasta pede confirmação e retira as concessões do arquivo (M4)", async () => {
    await foldersMock.setFileAccessMode(IDS.CONTRACTS, "file-contrato-batel", { mode: "own" }, FINANCE);
    signIn(FINANCE);
    await render(FileAccessScreen);

    await act(async () => toggle().props.onChange(true));
    await flush();
    expect(hasText("Voltar a usar o acesso da pasta?")).toBe(true);
    const dialog = renderer.root.findAllByType(AppModal).find((node) => node.props.visible);
    expect(dialog.props).toMatchObject({ variant: "frame", iconBackground: "#FFF3D6", iconColor: "#B26A00" });
    await press("Usar o acesso da pasta");

    const fileAccess = await foldersMock.getFileAccess(IDS.CONTRACTS, "file-contrato-batel", FINANCE);
    expect(fileAccess.mode).toBe("folder");
    expect(fileAccess.grants).toEqual([]);
    expect(toggle().props.value).toBe(true);
  });

  it("a quem não gere o acesso, a chave fica travada", async () => {
    signIn({ roles: [ROLES.MANAGER], userId: MOCK_FOLDER_USERS.HOTEL_MANAGER });
    await render(FileAccessScreen);

    expect(toggle().props.disabled).toBe(true);
  });
});
