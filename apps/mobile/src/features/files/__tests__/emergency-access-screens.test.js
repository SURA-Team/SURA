// Acesso de emergência do `admin` (SPEC-002, US5; T092): motivo (ARQ 02.36),
// motivo obrigatório (ARQ 02.37), abrindo (ARQ 02.38), falha (ARQ 02.39), acesso
// aberto com o tempo restante (ARQ 02.40), acesso encerrado (ARQ 02.41) e sem
// permissão (ARQ 02.42). O ARQ 02.35 está em folder-screens.test.js. Do aviso aos
// responsáveis, o ARQ 02.43 (central) e o 02.44 (detalhe).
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

const React = require("react");
const { Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const EmergencyScreen = require("@/app/files/folders/[id]/emergency").default;
const FolderScreen = require("@/app/files/folders/[id]/index").default;
const DetailScreen = require("@/app/files/folders/[id]/emergency-detail").default;
const notificationsMock = require("@/services/notifications/notifications-service.mock");
const { resolveNotificationTarget } = require("@/services/notifications/notification-targets");
const { notificationIcon } = require("@/features/notifications/notification-list-model");
const { resetFilesMock } = require("@/services/files/files-service.mock");
const foldersMock = require("@/services/files/folders-service.mock");
const { resetFoldersMockState } = require("@/services/files/folders-mock-state");
const { MOCK_FOLDER_IDS, MOCK_FOLDER_USERS } = require("@/services/mocks/fixtures/folders-fixtures");
const { ROLES } = require("@/services/permissions/roles");

jest.setTimeout(20000);

const IDS = MOCK_FOLDER_IDS;
const ADMIN = { roles: [ROLES.ADMIN], userId: MOCK_FOLDER_USERS.ADMIN };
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

async function typeReason(value) {
  const input = renderer.root
    .findAllByType(TextInput)
    .find((node) => node.props.placeholder === "Descreva a manutenção que precisa fazer");
  await act(async () => input.props.onChangeText(value));
}

function signIn(context) {
  mockAuth.user = { id: context.userId, roles: context.roles };
}

beforeEach(() => {
  resetFilesMock();
  resetFoldersMockState();
  jest.clearAllMocks();
  for (const key of Object.keys(mockParams)) delete mockParams[key];
  Object.assign(mockParams, { id: IDS.CONTRACTS, name: "Contratos" });
  signIn(ADMIN);
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.useRealTimers();
});

describe("formulário do acesso de emergência (ARQ 02.36 a 02.39 e 02.42)", () => {
  it("explica o prazo e o registro, sem prometer o aviso aos responsáveis (ARQ 02.36)", async () => {
    await render(EmergencyScreen);

    expect(hasText("Acesso de emergência")).toBe(true);
    expect(hasText("Para manutenção da pasta Contratos.")).toBe(true);
    expect(hasText("O acesso abre na hora e vale 1 hora. Não dá para estender.")).toBe(true);
    expect(hasText("A abertura, o motivo e cada arquivo aberto ficam registrados.")).toBe(true);
    expect(texts().some((text) => text.includes("avisad"))).toBe(false);
  });

  it("sem motivo, não abre (ARQ 02.37, US5-c3)", async () => {
    const spy = jest.spyOn(foldersMock, "openFolderEmergencyAccess");
    try {
      await render(EmergencyScreen);
      await press("Abrir acesso");

      expect(hasText("Informe o motivo para abrir o acesso.")).toBe(true);
      expect(spy).not.toHaveBeenCalled();
    } finally {
      spy.mockRestore();
    }
  });

  it("abre com o motivo e volta para a pasta (ARQ 02.38, US5-c2)", async () => {
    await render(EmergencyScreen);
    await typeReason("Correção de arquivo corrompido (chamado 4821).");
    await press("Abrir acesso");

    expect(mockRouter.replace).toHaveBeenCalledWith({
      pathname: "/files/folders/[id]",
      params: { id: IDS.CONTRACTS, name: "Contratos" },
    });
    expect(await foldersMock.getFolder(IDS.CONTRACTS, ADMIN)).toMatchObject({
      viewerAccess: { emergencyAccess: expect.objectContaining({ expiresAt: expect.any(String) }) },
    });
  });

  it("na falha, mantém o motivo e oferece \"Tentar novamente\" (ARQ 02.39)", async () => {
    const spy = jest
      .spyOn(foldersMock, "openFolderEmergencyAccess")
      .mockRejectedValueOnce(Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }));
    try {
      await render(EmergencyScreen);
      await typeReason("Correção de arquivo corrompido.");
      await press("Abrir acesso");

      expect(hasText("Não foi possível abrir o acesso agora. Nada foi aberto.")).toBe(true);
      expect(mockRouter.replace).not.toHaveBeenCalled();
      await press("Tentar novamente");
      expect(mockRouter.replace).toHaveBeenCalled();
    } finally {
      spy.mockRestore();
    }
  });

  it("a quem não é admin, mostra que só o administrador abre (ARQ 02.42)", async () => {
    signIn({ roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER });
    await render(EmergencyScreen);
    await typeReason("Preciso ver os contratos.");
    await press("Abrir acesso");

    expect(hasText("Sem permissão para o acesso de emergência")).toBe(true);
    expect(hasText("Só o administrador do sistema pode abrir o acesso de emergência.")).toBe(true);
  });
});

describe("pasta com o acesso de emergência (ARQ 02.40 e 02.41)", () => {
  it("mostra o tempo restante e que cada arquivo aberto fica registrado (ARQ 02.40)", async () => {
    await foldersMock.openFolderEmergencyAccess(IDS.CONTRACTS, { reason: "Manutenção" }, ADMIN);
    await render(FolderScreen);

    expect(hasText("Acesso de emergência aberto")).toBe(true);
    expect(texts().some((text) => /^Termina às \d{2}:\d{2} \(faltam (60|59) min\)\. Cada arquivo aberto fica registrado\.$/.test(text))).toBe(true);
    expect(hasText("Contrato Hotel Batel")).toBe(true);
    // Um cartão só, com as subpastas antes dos arquivos e sem os títulos das seções.
    const shown = texts();
    expect(shown.indexOf("2025")).toBeGreaterThan(-1);
    expect(shown.indexOf("2026")).toBeLessThan(shown.indexOf("Contrato Hotel Batel"));
    expect(shown.some((text) => /^(Pastas|Arquivos) · /.test(text))).toBe(false);
    expect(hasText("PDF · Enviado em 02/10/2026")).toBe(true);
    // O ARQ 02.40 não desenha as ações da pasta, o resumo do acesso nem a busca.
    expect(pressable("Ações da pasta")).toBeUndefined();
    expect(hasText("Do setor Financeiro")).toBe(false);
    expect(pressable("Enviar arquivo")).toBeUndefined();
  });

  it("abre a subpasta sem pedir outro acesso, com o mesmo prazo (ARQ 02.40, US5-c6)", async () => {
    const access = await foldersMock.openFolderEmergencyAccess(IDS.CONTRACTS, { reason: "Manutenção" }, ADMIN);
    await render(FolderScreen);

    await press("Pasta, 2025");

    expect(mockRouter.push).toHaveBeenCalledWith(
      expect.objectContaining({ params: expect.objectContaining({ id: IDS.CONTRACTS_2025 }) }),
    );
    await expect(foldersMock.getFolder(IDS.CONTRACTS_2025, ADMIN)).resolves.toMatchObject({
      viewerAccess: { emergencyAccess: { id: access.id, expiresAt: access.expiresAt } },
    });
  });

  it("no fim do prazo, encerra sozinho e volta a negar o conteúdo (ARQ 02.41, US5-c4)", async () => {
    jest.useFakeTimers();
    const start = Date.now();
    jest.setSystemTime(start);
    await foldersMock.openFolderEmergencyAccess(IDS.CONTRACTS, { reason: "Manutenção" }, ADMIN);
    await render(FolderScreen);
    expect(hasText("Acesso de emergência aberto")).toBe(true);

    jest.setSystemTime(start + 61 * 60 * 1000);
    await act(async () => {
      jest.advanceTimersByTime(30000);
    });
    await flush();

    expect(hasText("O acesso de emergência terminou")).toBe(true);
    expect(hasText("Contrato Hotel Batel")).toBe(false);
    await press("Abrir novo acesso");
    expect(mockRouter.push).toHaveBeenCalledWith({
      pathname: "/files/folders/[id]/emergency",
      params: { id: IDS.CONTRACTS, name: "Contratos" },
    });
    await expect(foldersMock.getFolder(IDS.CONTRACTS, ADMIN)).rejects.toMatchObject({ code: "FOLDER_ACCESS_DENIED" });
  });
});

describe("aviso aos responsáveis (FR-018; T102)", () => {
  const MANAGER = { roles: [ROLES.MANAGER], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER };

  async function openAndReadNotice() {
    notificationsMock.resetNotificationsMock();
    const access = await foldersMock.openFolderEmergencyAccess(
      IDS.CONTRACTS,
      { reason: "Arquivo corrompido" },
      ADMIN,
    );
    const { items } = await notificationsMock.listNotifications({}, MANAGER);
    return { access, notice: items[0] };
  }

  test("ARQ 02.43: o responsável recebe o aviso, e o toque leva ao detalhe", async () => {
    const { access, notice } = await openAndReadNotice();

    expect(notice.title).toBe("Acesso de emergência em Contratos");
    expect(notice.summary).toMatch(/^O administrador abriu às \d\d:\d\d para manutenção\. Vale até \d\d:\d\d\.$/);
    expect(notice.summary).not.toContain("Arquivo corrompido");
    expect(notificationIcon(notice)).toBe("shield");
    expect(await resolveNotificationTarget(notice, MANAGER)).toEqual({
      pathname: "/files/folders/[id]/emergency-detail",
      params: { id: IDS.CONTRACTS, emergencyAccessId: access.id },
    });
  });

  test("ARQ 02.43: quem não é responsável abre o item indisponível", async () => {
    const { notice } = await openAndReadNotice();
    const member = { roles: [ROLES.MANAGER], userId: MOCK_FOLDER_USERS.MEMBER };

    expect(await resolveNotificationTarget(notice, member)).toEqual({
      pathname: "/notifications/unavailable",
    });
  });

  test("ARQ 02.44: mostra quem abriu, o prazo, o motivo e leva à pasta", async () => {
    const { access } = await openAndReadNotice();
    mockAuth.user = { id: MANAGER.userId, roles: MANAGER.roles };
    Object.assign(mockParams, { id: IDS.CONTRACTS, emergencyAccessId: access.id });

    await render(DetailScreen);
    const texts = renderer.root
      .findAllByType(Text)
      .map((node) => [].concat(node.props.children).join(""));

    expect(texts).toEqual(
      expect.arrayContaining([
        "Acesso de emergência",
        "Aberto pelo administrador numa pasta do setor Financeiro.",
        "Contratos",
        "Marina Souza",
        "Aberto · faltam 60 min",
        "Arquivo corrompido",
        "Você recebeu este aviso porque é responsável do setor Financeiro. A abertura e os arquivos abertos ficam registrados.",
        "Ver pasta",
      ]),
    );
  });
});
