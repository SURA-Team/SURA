// Acesso individual, a exceção (SPEC-002, US3; T077): formulário (ARQ 02.29),
// motivo e validade obrigatórios (ARQ 02.30), salvando (ARQ 02.31), falha (ARQ
// 02.32), concedido (ARQ 02.33) e vencido (ARQ 02.34).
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
const { StyleSheet, Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const { pickDate } = require("@/components/ui/test-support/pick-date");
const FolderAccessScreen = require("@/app/files/folders/[id]/access").default;
const { resetFilesMock } = require("@/services/files/files-service.mock");
const foldersMock = require("@/services/files/folders-service.mock");
const { resetFoldersMockState } = require("@/services/files/folders-mock-state");
const { MOCK_FOLDER_IDS, MOCK_FOLDER_USERS } = require("@/services/mocks/fixtures/folders-fixtures");
const { ROLES } = require("@/services/permissions/roles");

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

async function choosePerson(search, name) {
  await type("Buscar pelo nome ou e-mail", search);
  // A busca espera a pessoa parar de digitar (300 ms) antes de consultar.
  await act(() => new Promise((resolve) => setTimeout(resolve, 400)));
  await flush();
  const suggestion = renderer.root
    .findAll((node) => node.props.accessibilityRole === "button" && typeof node.props.onPress === "function")
    .find((node) => node.findAll((child) => child.type === Text && child.props.children === name).length);
  if (!suggestion) throw new Error(`sem a sugestão "${name}"`);
  await act(async () => suggestion.props.onPress());
  await flush();
}

function nextYearDate() {
  return `31/12/${new Date().getFullYear() + 1}`;
}

async function openIndividualForm() {
  await press("Dar acesso");
  const segmented = renderer.root.findAll((node) => node.props.accessibilityLabel === "Dar acesso por")[0];
  await act(async () => segmented.props.onChange("person"));
  await flush();
  await press("Escolher pessoa");
}

beforeEach(() => {
  resetFilesMock();
  resetFoldersMockState();
  jest.clearAllMocks();
  for (const key of Object.keys(mockParams)) delete mockParams[key];
  Object.assign(mockParams, { id: IDS.CONTRACTS, name: "Contratos" });
  mockAuth.user = { id: FINANCE.userId, roles: FINANCE.roles };
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("acesso por pessoa (ARQ 02.29 a 02.34)", () => {
  it("abre o formulário de exceção a partir de \"Dar acesso\" (ARQ 02.29)", async () => {
    await render(FolderAccessScreen);
    await openIndividualForm();

    expect(hasText("Acesso por pessoa")).toBe(true);
    expect(hasText("Use só como exceção. O normal é dar acesso por perfil ou por unidade.")).toBe(true);
    expect(hasText("O acesso termina sozinho nesta data.")).toBe(true);
  });

  it("topo, nomes e campos seguem o Figma (ARQ 02.29)", async () => {
    await render(FolderAccessScreen);
    await openIndividualForm();

    expect(textStyle("Voltar")).toMatchObject({ fontFamily: "Inter_500Medium", color: "#1A1265" });
    expect(textStyle("Acesso por pessoa")).toMatchObject({ fontSize: 22, color: "#131927" });
    for (const name of ["PESSOA", "MOTIVO", "VÁLIDO ATÉ"]) {
      expect(textStyle(name)).toMatchObject({ fontSize: 13, letterSpacing: 0, color: "#4D5461" });
    }

    const field = (label) =>
      renderer.root.findAllByType(TextInput).find((node) => node.props.accessibilityLabel === label);
    // A moldura fica no próprio campo ou, na busca, em volta dele.
    const frameOf = (label) => {
      let node = field(label);
      while (!styleOf(node)?.borderWidth) node = node.parent;
      return styleOf(node);
    };
    for (const name of ["PESSOA", "VÁLIDO ATÉ"]) {
      expect(styleOf(field(name)).fontSize).toBe(16);
      expect(frameOf(name)).toMatchObject({ height: 51, borderRadius: 12 });
    }

    await choosePerson("Menezes", "Carlos Menezes");
    expect(textStyle("PESSOA")).toMatchObject({ fontSize: 13, letterSpacing: 0, color: "#4D5461" });
    expect(textStyle("Carlos Menezes")).toMatchObject({ fontFamily: "Inter_500Medium", fontSize: 16 });
  });

  it("sem pessoa, o erro usa o vermelho do Figma (ARQ 02.30)", async () => {
    await render(FolderAccessScreen);
    await openIndividualForm();
    await press("Dar acesso");

    expect(textStyle("Escolha a pessoa.").color).toBe("#B3261E");
  });

  it("sem motivo nem validade, não cria e diz o que falta (ARQ 02.30, US3-c2)", async () => {
    const spy = jest.spyOn(foldersMock, "createFolderGrant");
    try {
      await render(FolderAccessScreen);
      await openIndividualForm();
      await choosePerson("Menezes", "Carlos Menezes");
      await press("Dar acesso");

      expect(hasText("Informe o motivo do acesso.")).toBe(true);
      expect(hasText("Informe até quando o acesso vale.")).toBe(true);
      expect(spy).not.toHaveBeenCalled();
    } finally {
      spy.mockRestore();
    }
  });

  it("recusa a validade que já passou", async () => {
    await render(FolderAccessScreen);
    await openIndividualForm();
    await choosePerson("Menezes", "Carlos Menezes");
    await type("Por que esta pessoa precisa de acesso?", "Revisão dos contratos");
    await type("dd/mm/aaaa", "01012020");
    await press("Dar acesso");

    expect(hasText("Informe uma data a partir de hoje.")).toBe(true);
  });

  it("concede até a data e avisa (ARQ 02.31 e 02.33, US3-c1)", async () => {
    await render(FolderAccessScreen);
    await openIndividualForm();
    await choosePerson("Menezes", "Carlos Menezes");
    await type("Por que esta pessoa precisa de acesso?", "Revisão dos contratos de 2026.");
    await type("dd/mm/aaaa", nextYearDate().replace(/\//g, ""));
    await press("Dar acesso");

    expect(hasText(`Acesso de Carlos Menezes válido até ${nextYearDate()}.`)).toBe(true);
    expect(hasText("POR PESSOA (EXCEÇÃO) · 2")).toBe(true);
    const access = await foldersMock.getFolderAccess(IDS.CONTRACTS, FINANCE);
    const created = access.grants.find((grant) => grant.userName === "Carlos Menezes");
    expect(created).toMatchObject({ type: "user", reason: "Revisão dos contratos de 2026.", expired: false });
  });

  it("a validade também vem do calendário, a partir de hoje (ARQ 02.29)", async () => {
    await render(FolderAccessScreen);
    await openIndividualForm();
    const nextYear = new Date().getFullYear() + 1;

    const calendar = await pickDate(
      renderer.root,
      "Abrir o calendário: VÁLIDO ATÉ",
      new Date(nextYear, 11, 31),
    );

    expect(calendar.minimumDate.toDateString()).toBe(new Date().toDateString());
    expect(calendar.maximumDate).toBeUndefined();
    const field = renderer.root
      .findAllByType(TextInput)
      .find((node) => node.props.accessibilityLabel === "VÁLIDO ATÉ");
    expect(field.props.value).toBe(nextYearDate());
    expect(hasText("O acesso termina sozinho nesta data.")).toBe(true);
  });

  it("na falha, mantém o que foi preenchido (ARQ 02.32)", async () => {
    const spy = jest
      .spyOn(foldersMock, "createFolderGrant")
      .mockRejectedValueOnce(Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }));
    try {
      await render(FolderAccessScreen);
      await openIndividualForm();
      await choosePerson("Menezes", "Carlos Menezes");
      await type("Por que esta pessoa precisa de acesso?", "Revisão dos contratos");
      await type("dd/mm/aaaa", nextYearDate().replace(/\//g, ""));
      await press("Dar acesso");

      expect(hasText("Não foi possível dar o acesso. O que você preencheu continua aqui.")).toBe(true);
      expect(hasText("Carlos Menezes")).toBe(true);
      const reason = renderer.root
        .findAllByType(TextInput)
        .find((node) => node.props.placeholder === "Por que esta pessoa precisa de acesso?");
      expect(reason.props.value).toBe("Revisão dos contratos");
      expect(pressable("Tentar novamente")).toBeDefined();
    } finally {
      spy.mockRestore();
    }
  });

  it("mostra a concessão vencida apagada, com o selo \"Vencido\" (ARQ 02.34, US3-c3)", async () => {
    await render(FolderAccessScreen);

    expect(hasText("Fernanda Rocha")).toBe(true);
    expect(hasText("Venceu em 30/11/2026")).toBe(true);
    expect(hasText("Vencido")).toBe(true);
    // O círculo é o da pessoa, com as iniciais brancas, apagado junto com a linha.
    expect(textStyle("FR")).toMatchObject({ fontSize: 18, color: "#FFFFFF" });
    expect(hasText("Quando o acesso vence, a pasta some para a pessoa automaticamente.")).toBe(true);
    // A vencida não tem o "x": ela já não vale.
    expect(pressable("Retirar o acesso de Fernanda Rocha")).toBeUndefined();
  });
});
