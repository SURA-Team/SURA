// Estados da lista de colaboradores vinculados (SPEC-018, T014 e T029; FR-013 e
// SC-006; PROP 18.04 a 18.10).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: { id: "property-4" } };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    Stack: { Screen: () => null },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
    usePreventRemove: () => {},
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const SearchField = require("@/components/ui/SearchField").default;
const { ApiRequestError } = require("@/services/http/errors");
const permissionsService = require("@/services/permissions/permissions-service");
const propertiesService = require("@/services/properties/properties-service");
const usersService = require("@/services/users/users-service");
const CollaboratorsScreen = require("../../../app/properties/[id]/collaborators").default;

const OFFLINE =
  "Sem internet. Quem você marcou continua marcado. Transferir volta quando a internet voltar.";

let renderer;
let list;

function pageOf(names, totalItems = names.length) {
  return {
    items: names.map((name) => ({
      id: name,
      name,
      sector: { id: "s1", name: "Recepção" },
      jobTitle: { id: "j1", name: "Recepcionista" },
    })),
    pagination: { page: 1, pageSize: 10, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / 10)) },
  };
}

function failure(status, code = "FALHA") {
  return new ApiRequestError("Falha", { status, code });
}

async function render() {
  await act(async () => {
    renderer = create(React.createElement(CollaboratorsScreen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function pressable(label) {
  return renderer.root.findAll(
    (node) =>
      (node.props.label === label || node.props.accessibilityLabel === label) &&
      typeof node.props.onPress === "function",
  )[0];
}

/** "Tentar novamente" da faixa, que é um texto tocável. */
function bannerRetry() {
  return renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.findAll((child) => child.props.children === "Tentar novamente").length > 0,
  )[0];
}

function transferButton() {
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith("Transferir"),
  )[0];
}

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
  await act(async () => {});
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchField).props.onChangeText(value);
  });
  await act(async () => {});
}

beforeEach(() => {
  jest.spyOn(propertiesService, "getProperty").mockResolvedValue({
    property: { id: "property-4", name: "Hotel Praia Grande" },
  });
  list = jest.spyOn(propertiesService, "listPropertyLinkedUsers");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

it("carregando: o esqueleto, sem busca e com Transferir indisponível (PROP 18.04)", async () => {
  list.mockReturnValue(new Promise(() => {}));
  await render();

  expect(texts()).toContain("Colaboradores vinculados");
  expect(texts()).toContain("Carregando colaboradores…");
  expect(renderer.root.findAllByType(SearchField)).toHaveLength(0);
  expect(transferButton().props.disabled).toBe(true);
});

it("vazio: sem busca nem ação (PROP 18.05)", async () => {
  list.mockResolvedValue(pageOf([]));
  await render();

  expect(texts()).toEqual(
    expect.arrayContaining([
      "Nenhum colaborador nesta propriedade",
      "Não há colaboradores ativos para transferir. Convites pendentes não impedem a inativação.",
    ]),
  );
  expect(renderer.root.findAllByType(SearchField)).toHaveLength(0);
  expect(transferButton().props.disabled).toBe(true);
});

it("sem resultados: mantém quem já foi marcado, e \"Limpar busca\" traz a lista (PROP 18.06)", async () => {
  list.mockImplementation(async (_, { search: text }) => (text ? pageOf([]) : pageOf(["Ana", "Bia"])));
  await render();
  await press(pressable("Ana, Recepcionista · Recepção"));

  await search("Henrique");
  expect(texts()).toEqual(
    expect.arrayContaining([
      "Nenhum colaborador encontrado",
      "Não encontramos colaboradores com \"Henrique\". Quem você já marcou continua marcado.",
    ]),
  );
  expect(renderer.root.findByType(SearchField).props.value).toBe("Henrique");
  expect(transferButton().props).toMatchObject({ label: "Transferir (1)", disabled: false });

  await press(pressable("Limpar busca"));
  expect(texts()).toContain("1 de 2 selecionado");
  expect(renderer.root.findByType(SearchField).props.value).toBe("");
});

it.each([
  [
    "erro (PROP 18.07)",
    500,
    "Não foi possível carregar os colaboradores",
    "Confira sua internet e tente novamente.",
  ],
  [
    "indisponível (PROP 18.09)",
    503,
    "Serviço indisponível no momento",
    "Não foi possível carregar os colaboradores agora. Tente novamente em alguns instantes.",
  ],
])("%s: \"Tentar novamente\" carrega de novo", async (_, status, title, description) => {
  list.mockRejectedValueOnce(failure(status)).mockResolvedValue(pageOf(["Ana"]));
  await render();

  expect(texts()).toEqual(expect.arrayContaining([title, description]));
  expect(transferButton().props.disabled).toBe(true);

  await press(pressable("Tentar novamente"));
  expect(texts()).toContain("Ana");
});

describe("sem conexão (PROP 18.10)", () => {
  it("com a lista carregada, ela continua, com a faixa, e Transferir espera a internet", async () => {
    list.mockResolvedValueOnce(pageOf(["Ana", "Bia"]));
    await render();
    await press(pressable("Ana, Recepcionista · Recepção"));

    list.mockRejectedValueOnce(failure(0));
    await search("Bi");
    expect(texts()).toEqual(expect.arrayContaining([OFFLINE, "Ana", "Bia", "1 de 2 selecionado"]));
    expect(transferButton().props).toMatchObject({ label: "Transferir (1)", disabled: true });

    list.mockResolvedValue(pageOf(["Bia"]));
    await press(bannerRetry());
    expect(texts()).not.toContain(OFFLINE);
    expect(transferButton().props.disabled).toBe(false);
  });

  it("ao carregar mais, \"Tentar novamente\" repete a mesma página", async () => {
    list.mockResolvedValueOnce(pageOf(["Ana"], 11)).mockRejectedValueOnce(failure(0));
    await render();
    await press(pressable("Mostrar mais 1"));
    expect(texts()).toEqual(expect.arrayContaining([OFFLINE, "Ana"]));

    list.mockResolvedValue(pageOf(["Bia"], 11));
    await press(bannerRetry());
    expect(list).toHaveBeenLastCalledWith(
      "property-4",
      { page: 2, pageSize: 10, search: "" },
      expect.anything(),
    );
    expect(texts()).toEqual(expect.arrayContaining(["Ana", "Bia"]));
  });

  it("na primeira carga, só a faixa", async () => {
    list.mockRejectedValueOnce(failure(0)).mockResolvedValue(pageOf(["Ana"]));
    await render();
    expect(texts()).toContain(OFFLINE);
    expect(transferButton().props.disabled).toBe(true);

    await press(bannerRetry());
    expect(texts()).toContain("Ana");
  });
});

it("outra falha ao carregar mais mantém a lista, com o aviso", async () => {
  list.mockResolvedValueOnce(pageOf(["Ana"], 11)).mockRejectedValueOnce(failure(500));
  await render();
  await press(pressable("Mostrar mais 1"));

  expect(texts()).toEqual(
    expect.arrayContaining([
      "Ana",
      "Não foi possível carregar mais colaboradores. Tente novamente.",
    ]),
  );
});

it("a resposta de uma busca antiga não troca a lista da busca atual", async () => {
  list.mockResolvedValueOnce(pageOf(["Ana", "Bia"]));
  await render();

  let answerOld;
  list.mockReturnValueOnce(new Promise((resolve) => (answerOld = resolve)));
  await search("A");
  expect(texts()).toContain("Carregando colaboradores…");
  list.mockResolvedValueOnce(pageOf(["Bia"]));
  await search("Bi");
  await act(async () => answerOld(pageOf(["Ana"])));

  expect(texts()).toContain("Bia");
  expect(texts()).not.toContain("Ana");
});

describe("sem permissão (cenário 2.4; PROP 18.08)", () => {
  const ALL = ["structures.properties.read", "users.links.read", "users.users.transfer"];
  const FORBIDDEN =
    "Você não tem permissão para transferir colaboradores. Fale com o administrador do SURA.";

  function grant(...grants) {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue(grants);
  }

  function expectForbidden() {
    expect(texts()).toEqual(expect.arrayContaining(["Você não tem acesso a esta área", FORBIDDEN]));
    expect(transferButton().props.disabled).toBe(true);
  }

  it.each(ALL)("sem %s, nada é consultado", async (missing) => {
    grant(...ALL.filter((code) => code !== missing).map((code) => ({ code })));
    await render();

    expectForbidden();
    expect(list).not.toHaveBeenCalled();
    expect(propertiesService.getProperty).not.toHaveBeenCalled();

    await press(pressable("Voltar ao início"));
    expect(router.replace).toHaveBeenCalledWith("/home");
  });

  /** Permissão de transferir restrita à propriedade do vínculo da pessoa. */
  async function renderScoped(ownPropertyId, scope = "property") {
    grant({ code: ALL[0] }, { code: ALL[1] }, { code: ALL[2], scope });
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
      officialLink: { property: { id: ownPropertyId }, sector: { id: "s1" } },
    });
    list.mockResolvedValue(pageOf(["Ana"]));
    await render();
  }

  it("transferir só em outra propriedade não libera esta", async () => {
    await renderScoped("property-1");

    expectForbidden();
    expect(list).not.toHaveBeenCalled();
  });

  it("transferir só num setor não libera a propriedade", async () => {
    await renderScoped("property-4", "sector");

    expectForbidden();
    expect(list).not.toHaveBeenCalled();
  });

  it("transferir nesta propriedade mostra a lista", async () => {
    await renderScoped("property-4");

    expect(texts()).toContain("Ana");
  });

  it("enquanto as permissões carregam, só o esqueleto, sem consultar a lista", async () => {
    jest.spyOn(permissionsService, "getUserGrants").mockReturnValue(new Promise(() => {}));
    await render();

    expect(texts()).toContain("Carregando colaboradores…");
    expect(list).not.toHaveBeenCalled();
  });

  it("a falha das permissões não é falta de acesso: pede nova tentativa", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(failure(503))
      .mockResolvedValue(ALL.map((code) => ({ code })));
    list.mockResolvedValue(pageOf(["Ana"]));
    await render();
    expect(texts()).toContain("Não foi possível carregar os colaboradores");
    expect(list).not.toHaveBeenCalled();

    await press(pressable("Tentar novamente"));
    expect(texts()).toContain("Ana");
  });

  it("a recusa do servidor (403) mostra o mesmo estado", async () => {
    list.mockRejectedValue(failure(403, "FORBIDDEN"));
    await render();

    expectForbidden();
  });
});
