// Números de cargos na lista e no detalhe (SPEC-011, T011; cenários 1.3, 1.5 e
// 1.6; CARG 11.01 a 11.04), sobre o mock de cliente.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { formatLinkedCount } = require("@/features/job-titles/job-title-counts");
const JobTitleLinkedUsers =
  require("@/features/job-titles/components/JobTitleLinkedUsers").default;
const { setMockJobTitleUsersServiceAvailable } = require("@/services/mocks/fixtures/job-titles-fixtures");
const JobTitlesScreen = require("../../../app/job-titles/index").default;
const JobTitleDetailsScreen = require("../../../app/job-titles/[id]/index").default;

let renderer;

async function render(element, params = {}) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(element);
  });
}

function texts() {
  return renderer.root
    .findAll((node) => node.type === "Text" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function labels() {
  return renderer.root
    .findAll((node) => typeof node.props.accessibilityLabel === "string")
    .map((node) => node.props.accessibilityLabel);
}

const receptionist = { id: "job-title-receptionist" };

afterEach(async () => {
  await act(async () => renderer?.unmount());
  setMockJobTitleUsersServiceAvailable(true);
  jest.clearAllMocks();
});

describe("textos dos números", () => {
  it("1.3: N vinculados, Nenhum vinculado, indisponível e sem linha", () => {
    expect(formatLinkedCount(1284)).toBe("1.284 vinculados");
    expect(formatLinkedCount(1)).toBe("1 vinculado");
    expect(formatLinkedCount(0)).toBe("Nenhum vinculado");
    expect(formatLinkedCount(null)).toBe("Vinculados: indisponível");
    expect(formatLinkedCount(undefined)).toBeNull();
  });
});

describe("lista de cargos", () => {
  it("mostra os indicadores e os vinculados (CARG 11.01)", async () => {
    await render(React.createElement(JobTitlesScreen));

    expect(texts()).toEqual(
      expect.arrayContaining(["Indicadores", "Ativos", "Total", "Inativos", "Colaboradores"]),
    );
    expect(texts()).toContain("Nenhum vinculado");
    expect(texts().some((text) => /^\d+ vinculados$/.test(text))).toBe(true);
  });

  it("com Usuários fora, mostra o aviso e nunca zero (CARG 11.02)", async () => {
    setMockJobTitleUsersServiceAvailable(false);

    await render(React.createElement(JobTitlesScreen));

    expect(labels()).toContain("Colaboradores: indisponível");
    expect(texts()).toContain("Vinculados: indisponível");
    expect(texts().some((text) => text.startsWith("O número de colaboradores"))).toBe(true);
    expect(texts()).not.toContain("Nenhum vinculado");
  });
});

describe("detalhe do cargo", () => {
  it("1.5: resumo, prévia e Ver todos (N), que abre os usuários do cargo", async () => {
    await render(React.createElement(JobTitleDetailsScreen), receptionist);

    expect(labels()).toEqual(expect.arrayContaining(["Colaboradores: 6", "Propriedades: 3"]));
    expect(texts()).toEqual(
      expect.arrayContaining(["Adriana Almeida", "Hotel Curitiba Centro", "Ver todos (6)"]),
    );
    const showAll = renderer.root.find(
      (node) =>
        typeof node.props.onPress === "function" &&
        node.props.accessibilityHint === "Abre a lista de usuários com este cargo",
    );
    await act(async () => showAll.props.onPress());

    expect(router.push).toHaveBeenCalledWith("/users?jobTitleId=job-title-receptionist");
  });

  it("12 entre cada pessoa e o traço que as separa (CARG 11.03; AJUSTE-034)", async () => {
    const linkedUsers = {
      items: [
        { id: "u-1", name: "Ana Lima" },
        { id: "u-2", name: "Bruno Dias" },
        { id: "u-3", name: "Carla Nunes" },
      ],
      totalCount: 3,
    };
    await render(React.createElement(JobTitleLinkedUsers, { linkedUsers }));

    const dividers = renderer.root
      .findAll((node) => node.type === "View")
      .map((node) => StyleSheet.flatten(node.props.style) ?? {})
      .filter((style) => style.height === 1);
    expect(dividers.map((style) => style.marginVertical)).toEqual([12, 12]);
  });

  it("1.6: sem total, Ver todos sem número; sem permissão, sem a seção", async () => {
    const linkedUsers = { items: [{ id: "u-1", name: "Ana Lima" }] };
    await render(React.createElement(JobTitleLinkedUsers, { linkedUsers }));
    expect(texts()).toContain("Ver todos");

    await render(React.createElement(JobTitleLinkedUsers, { linkedUsers: undefined }));
    expect(renderer.toJSON()).toBeNull();
  });

  it("com Usuários fora, mostra o aviso com Tentar novamente (CARG 11.04)", async () => {
    setMockJobTitleUsersServiceAvailable(false);

    await render(React.createElement(JobTitleDetailsScreen), receptionist);

    expect(labels()).toContain("Colaboradores: indisponível");
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Não foi possível carregar os colaboradores agora.",
        "Tentar novamente",
      ]),
    );
  });
});
