// Escolha do destino da transferência (SPEC-018, T015 e T029; cenários 1.3 e 2.4,
// FR-003 e FR-014; PROP 18.11 a 18.17, 18.25 e 18.26).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockPermissions = { current: null };

jest.mock("expo-router", () => ({ router: { replace: jest.fn() } }));
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useUserPermissions", () => ({
  useUserPermissionsState: () => mockPermissions.current,
}));
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Button = require("@/components/ui/Button").default;
const SearchField = require("@/components/ui/SearchField").default;
const { ApiRequestError } = require("@/services/http/errors");
const propertiesService = require("@/services/properties/properties-service");
const TransferDestinationStep = require("../components/TransferDestinationStep").default;

const ORIGIN = { id: "p1", name: "Hotel Praia Grande" };
const OTHERS = [
  { id: "p2", name: "Hotel Centro" },
  { id: "p3", name: "Sede Curitiba" },
];
const SELECTED = [
  { id: "u1", name: "Marina Souza" },
  { id: "u2", name: "Carlos Lima" },
];
const OFFLINE =
  "Sem internet. Quem você marcou continua marcado. Transferir volta quando a internet voltar.";

let renderer;
let list;
const onBack = jest.fn();
const onTransfer = jest.fn();

/** O passo com a escolha guardada, como a tela faz. */
function Host({ selected = SELECTED }) {
  const [destination, setDestination] = React.useState(null);
  return React.createElement(TransferDestinationStep, {
    originPropertyId: ORIGIN.id,
    selected,
    destination,
    onChoose: setDestination,
    onBack,
    onTransfer,
  });
}

function pageOf(items, totalItems = items.length) {
  return {
    items,
    pagination: { page: 1, pageSize: 10, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / 10)) },
  };
}

function permissions(overrides = {}) {
  return {
    grants: [{ code: "users.users.transfer" }],
    isLoaded: true,
    hasError: false,
    reload: jest.fn(),
    ...overrides,
  };
}

async function render(props) {
  await act(async () => {
    renderer = create(React.createElement(Host, props));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function radio(label) {
  return renderer.root.findAll(
    (node) =>
      node.props.accessibilityRole === "radio" &&
      node.props.accessibilityLabel === label &&
      "onPress" in node.props,
  )[0];
}

function button(prefix) {
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith(prefix),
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
  mockPermissions.current = permissions();
  list = jest
    .spyOn(propertiesService, "listProperties")
    .mockResolvedValue(pageOf([OTHERS[0], ORIGIN, OTHERS[1]]));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

describe("escolha (cenário 1.3)", () => {
  it("diz quem vai, consulta só as ativas e mostra a atual desabilitada", async () => {
    await render();

    // Sem `status`, `listProperties` devolve só as ativas.
    expect(list).toHaveBeenCalledWith({ page: 1, pageSize: 10, search: "" });
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Transferir colaboradores",
        "Escolha a propriedade que vai receber Marina Souza e Carlos Lima.",
        "Propriedade de destino",
        "Escolha uma propriedade. Todos vão para ela com o mesmo cargo e setor.",
        "Hotel Centro",
        "Hotel Praia Grande · atual",
        "Mostrando 1–3 de 3 propriedades",
      ]),
    );
    expect(radio("Hotel Praia Grande · atual").props).toMatchObject({
      disabled: true,
      accessibilityState: { checked: false, disabled: true },
    });
  });

  it("aceita uma só propriedade e só avança com destino", async () => {
    await render();
    expect(button("Transferir").props).toMatchObject({ label: "Transferir (2)", disabled: true });

    await press(radio("Hotel Centro"));
    expect(texts()).toContain("Destino: Hotel Centro");
    await press(radio("Sede Curitiba"));
    expect(texts()).toContain("Destino: Sede Curitiba");
    expect(radio("Hotel Centro").props.accessibilityState.checked).toBe(false);
    expect(radio("Sede Curitiba").props.accessibilityState.checked).toBe(true);

    expect(button("Transferir").props.disabled).toBe(false);
    await press(button("Transferir"));
    expect(onTransfer).toHaveBeenCalledTimes(1);
  });

  it("busca pelo nome, e o destino escolhido continua", async () => {
    await render();
    await press(radio("Hotel Centro"));
    list.mockResolvedValue(pageOf([OTHERS[1]]));

    await search("sede");

    expect(list).toHaveBeenLastCalledWith({ page: 1, pageSize: 10, search: "sede" });
    expect(texts()).toEqual(
      expect.arrayContaining(["Destino: Hotel Centro", "Mostrando 1 de 1 propriedade"]),
    );
    expect(button("Transferir").props.disabled).toBe(false);
  });

  it("com muita gente, resume os nomes", async () => {
    await render({ selected: [...SELECTED, { id: "u3", name: "Rafael Costa" }, { id: "u4" }] });

    expect(texts()).toContain(
      "Escolha a propriedade que vai receber Marina Souza, Carlos Lima e mais 2 colaboradores.",
    );
  });

  it("\"Cancelar\" volta à lista", async () => {
    await render();
    await press(button("Cancelar"));
    expect(onBack).toHaveBeenCalledTimes(1);
  });
});

describe("estados", () => {
  it("carregando (PROP 18.13)", async () => {
    list.mockReturnValue(new Promise(() => {}));
    await render();

    expect(texts()).toContain("Carregando propriedades…");
    expect(button("Transferir").props.disabled).toBe(true);
  });

  it("sem resultados (PROP 18.14)", async () => {
    await render();
    list.mockResolvedValue(pageOf([]));
    await search("Florianópolis");

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhuma propriedade encontrada",
        "Nenhuma propriedade ativa corresponde a \"Florianópolis\".",
      ]),
    );
    list.mockResolvedValue(pageOf([OTHERS[0]]));
    await press(button("Limpar busca"));
    expect(texts()).toContain("Hotel Centro");
  });

  it.each([
    [
      "erro (PROP 18.15)",
      500,
      "Não foi possível carregar as propriedades",
      "Confira sua internet e tente novamente.",
    ],
    [
      "indisponível (PROP 18.25)",
      503,
      "Serviço indisponível no momento",
      "Não foi possível carregar as propriedades agora. Tente novamente em alguns instantes.",
    ],
  ])("%s", async (_, status, title, description) => {
    list.mockRejectedValueOnce(new ApiRequestError("Falha", { status, code: "FALHA" }));
    await render();
    expect(texts()).toEqual(expect.arrayContaining([title, description]));

    await press(button("Tentar novamente"));
    expect(texts()).toContain("Hotel Centro");
  });

  it("sem conexão, a lista e o destino continuam, e Transferir espera (PROP 18.26)", async () => {
    await render();
    await press(radio("Hotel Centro"));
    list.mockRejectedValueOnce(new ApiRequestError("Sem rede", { status: 0, code: "NETWORK" }));
    await search("sede");

    expect(texts()).toEqual(
      expect.arrayContaining([OFFLINE, "Destino: Hotel Centro", "Sede Curitiba"]),
    );
    expect(button("Transferir").props.disabled).toBe(true);
  });

  it.each([
    ["403 na lista", permissions(), 1],
    ["sem a permissão de transferir, sem consultar", permissions({ grants: [] }), 0],
  ])("sem permissão (PROP 18.16): %s", async (_, current, calls) => {
    mockPermissions.current = current;
    list.mockRejectedValue(new ApiRequestError("Proibido", { status: 403, code: "FORBIDDEN" }));
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Você não tem acesso a esta área",
        "Você não tem permissão para transferir para outras propriedades.",
      ]),
    );
    expect(list).toHaveBeenCalledTimes(calls);
    expect(button("Transferir").props.disabled).toBe(true);
    await press(button("Voltar ao início"));
    expect(router.replace).toHaveBeenCalledWith("/home");
  });

  it("nenhuma outra propriedade além da atual (PROP 18.17)", async () => {
    list.mockResolvedValue(pageOf([ORIGIN]));
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhuma propriedade disponível",
        "Não há outra propriedade ativa que você possa usar para receber os colaboradores.",
      ]),
    );
    expect(button("Transferir").props.disabled).toBe(true);
  });

  it("permissão só com escopo: o mesmo estado, sem consultar a lista (D6)", async () => {
    mockPermissions.current = permissions({
      grants: [{ code: "users.users.transfer", scope: "property" }],
    });
    await render();

    expect(texts()).toContain("Nenhuma propriedade disponível");
    expect(list).not.toHaveBeenCalled();
  });

  it("com uma concessão sem escopo e outra com escopo, consulta a lista", async () => {
    mockPermissions.current = permissions({
      grants: [{ code: "users.users.transfer", scope: "property" }, { code: "users.users.transfer" }],
    });
    await render();

    expect(texts()).toContain("Hotel Centro");
  });

  it("espera as permissões antes de consultar, e a falha delas pede nova tentativa", async () => {
    mockPermissions.current = permissions({ grants: [], isLoaded: false });
    await render();
    expect(texts()).toContain("Carregando propriedades…");
    expect(list).not.toHaveBeenCalled();

    const failed = permissions({ grants: [], hasError: true });
    mockPermissions.current = failed;
    await act(async () => renderer.update(React.createElement(Host, { selected: [...SELECTED] })));
    expect(texts()).toContain("Não foi possível carregar as propriedades");
    await press(button("Tentar novamente"));
    expect(failed.reload).toHaveBeenCalledTimes(1);
    expect(list).not.toHaveBeenCalled();
  });
});
