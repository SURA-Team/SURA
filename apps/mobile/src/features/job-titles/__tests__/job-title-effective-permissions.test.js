// Telas de cargos com os mocks desligados (TASK-AUTH-040): o que a tela oferece
// vem das permissões efetivas de `GET /auth/me/permissions`, e não dos papéis
// da sessão. A falha da consulta é falha de carregamento, sem formulário.
process.env.EXPO_PUBLIC_USE_MOCKS = "false";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] } };
const mockApi = { permissions: () => ({ permissions: [] }) };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => ({}),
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
jest.mock("@/services/http/client", () => ({
  apiRequest: jest.fn(async (path) => {
    if (path === "/auth/me/permissions") return mockApi.permissions();
    if (path.startsWith("/job-titles") || path.startsWith("/roles")) {
      return { items: [], pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 0 } };
    }
    throw new Error(`Chamada inesperada: ${path}`);
  }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { apiRequest } = require("@/services/http/client");
const { ApiRequestError } = require("@/services/http/errors");
const { PERMISSIONS } = require("@/services/permissions/permissions-service");
const JobTitlesScreen = require("../../../app/job-titles/index").default;
const NewJobTitleScreen = require("../../../app/job-titles/new").default;

let renderer;

function grant(...codes) {
  mockApi.permissions = () => ({ permissions: codes.map((code) => ({ code })) });
}

async function render(Screen) {
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function hasNodeWith(prop, value) {
  return renderer.root.findAll((node) => node.props[prop] === value).length > 0;
}

function hasAction(label) {
  return renderer.root.findAll(
    (node) =>
      (node.props.label === label && typeof node.props.onPress === "function") ||
      node.props.action?.label === label,
  ).length > 0;
}

beforeEach(() => {
  mockSession.user = { roles: ["admin"] };
  apiRequest.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("permissões efetivas nas telas de cargos", () => {
  it("consulta `/auth/me/permissions` e não oferece o cadastro ao `admin` sem `structures.jobTitles.create`", async () => {
    grant(PERMISSIONS.JOB_TITLES_READ);

    await render(JobTitlesScreen);

    expect(apiRequest).toHaveBeenCalledWith("/auth/me/permissions", { authenticated: true });
    expect(texts()).toContain("Nenhum cargo cadastrado ainda");
    expect(hasAction("Adicionar cargo")).toBe(false);
  });

  it("oferece o cadastro quando as permissões efetivas do formulário o concedem", async () => {
    grant(
      PERMISSIONS.JOB_TITLES_READ,
      PERMISSIONS.JOB_TITLES_CREATE,
      PERMISSIONS.ROLES_READ,
      PERMISSIONS.JOB_TITLE_ROLES_UPDATE,
    );

    await render(JobTitlesScreen);

    expect(hasAction("Adicionar cargo")).toBe(true);
  });

  // SPEC-020, pesquisa D11: o cadastro só aparece a quem consegue concluí-lo.
  it("não oferece o cadastro a quem tem `structures.jobTitles.create` sem as permissões dos perfis", async () => {
    grant(PERMISSIONS.JOB_TITLES_READ, PERMISSIONS.JOB_TITLES_CREATE);

    await render(JobTitlesScreen);

    expect(hasAction("Adicionar cargo")).toBe(false);
  });

  it("o cadastro de cargo sem `structures.jobTitles.create` mostra sem permissão, sem \"Cadastrar cargo\"", async () => {
    grant(
      PERMISSIONS.JOB_TITLES_READ,
      PERMISSIONS.ROLES_READ,
      PERMISSIONS.JOB_TITLE_ROLES_UPDATE,
    );

    await render(NewJobTitleScreen);

    expect(texts()).toContain("Sem permissão para esta ação");
    expect(hasNodeWith("submitLabel", "Cadastrar cargo")).toBe(false);
  });

  it("com HTTP 503 na consulta, o cadastro mostra a falha de carregamento com \"Tentar novamente\" e sem formulário", async () => {
    mockApi.permissions = () => {
      throw new ApiRequestError("Serviço temporariamente indisponível.", {
        status: 503,
        code: "SERVICE_UNAVAILABLE",
      });
    };

    await render(NewJobTitleScreen);

    expect(texts()).toContain("Não foi possível carregar o cadastro");
    expect(hasAction("Tentar novamente")).toBe(true);
    expect(hasNodeWith("submitLabel", "Cadastrar cargo")).toBe(false);
    expect(texts()).not.toContain("Sem permissão para esta ação");

    // A nova tentativa consulta de novo e, com a permissão concedida, abre o formulário.
    grant(
      PERMISSIONS.JOB_TITLES_CREATE,
      PERMISSIONS.ROLES_READ,
      PERMISSIONS.JOB_TITLE_ROLES_UPDATE,
    );
    const retry = renderer.root.find((node) => node.props.action?.label === "Tentar novamente");
    await act(async () => {
      retry.props.action.onPress();
    });

    expect(hasNodeWith("submitLabel", "Cadastrar cargo")).toBe(true);
  });
});
