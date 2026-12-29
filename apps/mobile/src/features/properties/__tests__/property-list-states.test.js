// Estados da lista de propriedades (seção 4.1 da especificação de UX/UI de
// Estrutura Organizacional; PROP 01 a 01.6; TASK-ORG-012): carregando,
// preenchido, vazio, nenhum resultado, erro de carregamento e sem permissão.
// Vazio, erro e sem permissão não têm cenário no mock de cliente; aqui eles são
// provocados pelo serviço e pelas permissões simulados.
jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => jest.fn((value) => value));
jest.mock("@/hooks/useUserPermissions", () => ({ useUserPermissionsState: jest.fn() }));
jest.mock("@/services/properties/properties-service", () => ({
  ...jest.requireActual("@/services/properties/properties-service"),
  listProperties: jest.fn(),
  getPropertyFormOptions: jest.fn(() => Promise.resolve({ types: [], states: [], regions: [] })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const StateCard = require("@/components/ui/StateCard").default;
const { useUserPermissionsState } = require("@/hooks/useUserPermissions");
const {
  getPropertyFormOptions,
  listProperties,
} = require("@/services/properties/properties-service");
const PropertiesScreen = require("../../../app/properties/index").default;

const READER = ["structures.properties.read"];
const MANAGER = ["structures.properties.read", "structures.properties.create"];

function permissionsState(permissions, overrides = {}) {
  return { permissions, isLoaded: true, hasError: false, reload: jest.fn(), ...overrides };
}

function page(items, totalItems = items.length, number = 1) {
  return {
    items,
    pagination: { page: number, pageSize: 10, totalItems, totalPages: Math.max(1, Math.ceil(totalItems / 10)) },
  };
}

function properties(from, to) {
  return Array.from({ length: to - from + 1 }, (_, index) => ({
    ...PROPERTY,
    id: `property-${from + index}`,
    name: `Propriedade ${from + index}`,
  }));
}

function findLoadMore() {
  const Button = require("@/components/ui/Button").default;
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith("Mostrar mais"),
  )[0];
}

function findButton(label) {
  const Button = require("@/components/ui/Button").default;
  return renderer.root.findAll((node) => node.type === Button && node.props.label === label)[0];
}

const PROPERTY = {
  id: "property-1",
  name: "Sede Curitiba",
  type: "headquarters",
  status: "active",
  document: "46905193000120",
  city: "Curitiba",
  state: "Paraná",
  collaboratorsCount: 120,
};

let renderer;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(PropertiesScreen));
  });
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function hasText(text) {
  return texts().some((value) => value.includes(text));
}

afterEach(() => {
  act(() => renderer?.unmount());
  jest.clearAllMocks();
});

describe("estados da lista de propriedades", () => {
  it("carregando: esqueleto com \"Carregando propriedades…\" e a busca visível", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockReturnValue(new Promise(() => {}));

    await render();

    expect(
      renderer.root.findAll((node) => node.props.accessibilityLabel === "Carregando propriedades…").length,
    ).toBeGreaterThan(0);
    expect(renderer.root.findAll((node) => node.props.placeholder === "Buscar propriedade").length).toBeGreaterThan(0);
  });

  it("preenchido: cartões e \"Mostrando X de Y propriedades\"", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockResolvedValue(page([PROPERTY]));

    await render();

    expect(hasText("Sede Curitiba")).toBe(true);
    expect(hasText("Mostrando 1 de 1 propriedade")).toBe(true);
    expect(findLoadMore()).toBeUndefined();
  });

  it("sem o Serviço de Usuários, avisa acima da lista (PROP 11.03; SPEC-011, FR-010)", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockResolvedValue(page([{ ...PROPERTY, collaboratorsCount: null }]));

    await render();

    expect(
      hasText("Não foi possível mostrar os colaboradores agora. O resto da lista funciona normalmente."),
    ).toBe(true);
    expect(hasText("Colaboradores indisponíveis")).toBe(true);
  });

  it("vazio: bloco com o botão de adicionar dentro, sem o botão do topo", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(MANAGER));
    listProperties.mockResolvedValue(page([]));

    await render();

    expect(hasText("Nenhuma propriedade cadastrada ainda")).toBe(true);
    // Um único ponto de "Cadastrar propriedade": o do cartão (PROP 01.3).
    const Button = require("@/components/ui/Button").default;
    const addButtons = renderer.root.findAll(
      (node) => node.type === Button && node.props.label === "Cadastrar propriedade",
    );
    expect(addButtons).toHaveLength(1);
  });

  it("nenhum resultado: repete o termo buscado e oferece \"Limpar busca\"", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockResolvedValue(page([]));

    await render();
    const searchInput = renderer.root.find((node) => node.props.placeholder === "Buscar propriedade" && node.props.onChangeText);
    await act(async () => {
      searchInput.props.onChangeText("inexistente");
    });

    expect(hasText("Nenhuma propriedade encontrada")).toBe(true);
    expect(hasText("“inexistente”")).toBe(true);
    expect(renderer.root.findByType(StateCard).props.icon).toBe("search");
    expect(hasText("Limpar busca")).toBe(true);
    expect(hasText("Mostrando")).toBe(false);
  });

  it("erro de carregamento: \"Tentar novamente\" repete a consulta", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockRejectedValueOnce(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));

    await render();

    expect(hasText("Não foi possível carregar as propriedades")).toBe(true);
    expect(hasText("Verifique sua conexão e tente novamente.")).toBe(true);

    listProperties.mockResolvedValue(page([PROPERTY]));
    const retry = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Tentar novamente" || node.props.label === "Tentar novamente",
    )[0];
    await act(async () => {
      retry.props.onPress();
    });

    expect(listProperties).toHaveBeenCalledTimes(2);
    expect(hasText("Sede Curitiba")).toBe(true);
  });

  it("sem permissão: sem lista nem busca, com \"Voltar ao início\"", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState([]));

    await render();

    expect(hasText("Você não tem acesso a esta área")).toBe(true);
    expect(hasText("Fale com um administrador para liberar a visualização de propriedades.")).toBe(true);
    expect(hasText("Voltar ao início")).toBe(true);
    expect(renderer.root.findAll((node) => node.props.placeholder === "Buscar propriedade")).toHaveLength(0);
    expect(listProperties).not.toHaveBeenCalled();
  });
});

describe("\"Mostrar mais\" na lista de propriedades (TASK-ORG-029)", () => {
  it("pede 10 por vez e junta a página seguinte às já carregadas", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties
      .mockResolvedValueOnce(page(properties(1, 10), 15))
      .mockResolvedValueOnce(page(properties(11, 15), 15, 2));

    await render();

    expect(listProperties).toHaveBeenLastCalledWith(expect.objectContaining({ page: 1, pageSize: 10 }));
    expect(hasText("Mostrando 10 de 15 propriedades")).toBe(true);
    // Faltam 5: o botão diz quantas a próxima carga traz.
    expect(findLoadMore().props.label).toBe("Mostrar mais 5");

    await act(async () => {
      findLoadMore().props.onPress();
    });

    expect(listProperties).toHaveBeenLastCalledWith(expect.objectContaining({ page: 2, pageSize: 10 }));
    expect(hasText("Propriedade 1")).toBe(true);
    expect(hasText("Propriedade 15")).toBe(true);
    expect(hasText("Mostrando 15 de 15 propriedades")).toBe(true);
    expect(findLoadMore()).toBeUndefined();
  });

  it("falha na carga seguinte: mantém as carregadas e oferece \"Tentar novamente\"", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties
      .mockResolvedValueOnce(page(properties(1, 10), 15))
      .mockRejectedValueOnce(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }))
      .mockResolvedValueOnce(page(properties(11, 15), 15, 2));

    await render();
    await act(async () => {
      findLoadMore().props.onPress();
    });

    expect(hasText("Propriedade 10")).toBe(true);
    expect(hasText("Não foi possível carregar as propriedades")).toBe(true);

    await act(async () => {
      findButton("Tentar novamente").props.onPress();
    });

    expect(listProperties).toHaveBeenLastCalledWith(expect.objectContaining({ page: 2 }));
    expect(hasText("Mostrando 15 de 15 propriedades")).toBe(true);
  });

  it("não trava quando um item volta repetido entre duas cargas (revisão do #54)", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    // Um cadastro entre as cargas desloca a ordem: a página 2 repete o item 10
    // e o total passa a 21, mas as páginas acabam na 3.
    listProperties
      .mockResolvedValueOnce(page(properties(1, 10), 20))
      .mockResolvedValueOnce(page(properties(10, 19), 21, 2))
      .mockResolvedValueOnce(page(properties(20, 21), 21, 3));

    await render();
    await act(async () => {
      findLoadMore().props.onPress();
    });
    await act(async () => {
      findLoadMore().props.onPress();
    });

    expect(listProperties).toHaveBeenLastCalledWith(expect.objectContaining({ page: 3 }));
    expect(hasText("Mostrando 21 de 21 propriedades")).toBe(true);
    expect(findLoadMore()).toBeUndefined();
  });

  it("uma página que chega depois de uma busca nova não volta a contar (revisão do #54)", async () => {
    const useDebouncedValue = require("@/hooks/useDebouncedValue");
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    let resolvePage2;
    listProperties
      .mockResolvedValueOnce(page(properties(1, 10), 30))
      .mockReturnValueOnce(new Promise((resolve) => { resolvePage2 = resolve; }))
      .mockResolvedValue(page(properties(1, 10), 30));

    await render();
    await act(async () => {
      findLoadMore().props.onPress();
    });

    // A busca muda, mas o debounce ainda não a entregou.
    useDebouncedValue.mockImplementation(() => "");
    const searchInput = renderer.root.find(
      (node) => node.props.placeholder === "Buscar propriedade" && node.props.onChangeText,
    );
    await act(async () => {
      searchInput.props.onChangeText("Rede");
    });
    await act(async () => {
      resolvePage2(page(properties(11, 20), 30, 2));
    });

    // O debounce entrega a busca, sem outra tecla: só a primeira página é pedida.
    useDebouncedValue.mockImplementation((value) => value);
    listProperties.mockClear();
    await act(async () => {
      renderer.update(React.createElement(PropertiesScreen));
    });

    expect(listProperties).toHaveBeenCalledTimes(1);
    expect(listProperties).toHaveBeenCalledWith(expect.objectContaining({ page: 1, search: "Rede" }));
    expect(hasText("Mostrando 10 de 30 propriedades")).toBe(true);
  });

  it("um espaço digitado durante a carga não deixa a lista presa (revisão do #54)", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    let resolveFirst;
    listProperties.mockReturnValueOnce(new Promise((resolve) => { resolveFirst = resolve; }));

    await render();
    const searchInput = renderer.root.find(
      (node) => node.props.placeholder === "Buscar propriedade" && node.props.onChangeText,
    );
    // A busca efetiva continua vazia (`search.trim()`): não há carga nova.
    await act(async () => {
      searchInput.props.onChangeText(" ");
    });
    await act(async () => {
      resolveFirst(page(properties(1, 10), 30));
    });

    expect(listProperties).toHaveBeenCalledTimes(1);
    expect(hasText("Mostrando 10 de 30 propriedades")).toBe(true);
  });

  it("uma busca nova volta para a primeira carga", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties
      .mockResolvedValueOnce(page(properties(1, 10), 15))
      .mockResolvedValueOnce(page(properties(11, 15), 15, 2))
      .mockResolvedValue(page(properties(1, 1), 1));

    await render();
    await act(async () => {
      findLoadMore().props.onPress();
    });
    const searchInput = renderer.root.find(
      (node) => node.props.placeholder === "Buscar propriedade" && node.props.onChangeText,
    );
    await act(async () => {
      searchInput.props.onChangeText("Propriedade 1");
    });

    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, search: "Propriedade 1" }),
    );
    expect(hasText("Mostrando 1 de 1 propriedade")).toBe(true);
  });

  it("mostra o total e ordena por nome e por data, voltando à primeira carga (AJUSTE-034)", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties
      .mockResolvedValueOnce(page(properties(1, 10), 70))
      .mockResolvedValueOnce(page(properties(11, 20), 70, 2))
      .mockResolvedValue(page(properties(1, 10), 70));

    await render();

    expect(hasText("70 propriedades")).toBe(true);
    expect(hasText("Ordenar: Nome")).toBe(true);
    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({ sortBy: "name", sortOrder: "asc" }),
    );

    await act(async () => {
      findLoadMore().props.onPress();
    });
    const tap = async (label) => {
      const [target] = renderer.root.findAll(
        (node) =>
          node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
      );
      await act(async () => {
        target.props.onPress();
      });
    };

    await tap("Ordem: Nome, de A a Z");
    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, sortBy: "name", sortOrder: "desc" }),
    );
    expect(hasText("Mostrando 10 de 70 propriedades")).toBe(true);

    await tap("Ordenar por nome");
    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, sortBy: "createdAt", sortOrder: "desc" }),
    );
    expect(hasText("Ordenar: Data")).toBe(true);
  });
});

describe("botão fixo \"Cadastrar propriedade\" (TASK-ORG-029; PROP 11.01)", () => {
  function addButtons() {
    const Button = require("@/components/ui/Button").default;
    return renderer.root.findAll(
      (node) => node.type === Button && node.props.label === "Cadastrar propriedade",
    );
  }

  function scrollArea() {
    const ScrollView = require("@/components/layout/KeyboardAwareScrollView");
    return renderer.root.find((node) => node.type === ScrollView);
  }

  it("fica fora da área que rola, no rodapé", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(MANAGER));
    listProperties.mockResolvedValue(page([PROPERTY]));

    await render();

    expect(addButtons()).toHaveLength(1);
    // Sem o "+" (PROP 11.01).
    expect(addButtons()[0].props.iconLeft).toBeUndefined();
    const Button = require("@/components/ui/Button").default;
    expect(scrollArea().findAll((node) => node.type === Button && node.props.label === "Cadastrar propriedade"))
      .toHaveLength(0);
  });

  it("aparece ao carregar e no erro de carregamento (PROP 01.4 e 01.5)", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(MANAGER));
    listProperties.mockReturnValue(new Promise(() => {}));
    await render();
    expect(addButtons()).toHaveLength(1);
    act(() => renderer.unmount());

    listProperties.mockRejectedValue(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));
    await render();
    expect(hasText("Não foi possível carregar as propriedades")).toBe(true);
    expect(addButtons()).toHaveLength(1);
  });

  it("não aparece sem a permissão de cadastro nem sem a de leitura (PROP 01.6)", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockResolvedValue(page([PROPERTY]));
    await render();
    expect(addButtons()).toHaveLength(0);
    act(() => renderer.unmount());

    useUserPermissionsState.mockReturnValue(permissionsState(["structures.properties.create"]));
    await render();
    expect(hasText("Você não tem acesso a esta área")).toBe(true);
    expect(addButtons()).toHaveLength(0);
  });
});

describe("topo da lista (PROP 11.01)", () => {
  it("a frase abaixo do título e o texto da busca são cinza", async () => {
    const { StyleSheet } = require("react-native");
    const { colors } = require("@/theme");
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockResolvedValue(page([PROPERTY]));

    await render();

    const subtitle = renderer.root.find(
      (node) => node.type === "Text" && node.props.children === "Gerencie todas as propriedades cadastradas.",
    );
    const search = renderer.root.findAll((node) => node.props.placeholder === "Buscar propriedade" && node.props.placeholderTextColor)[0];
    expect(StyleSheet.flatten(subtitle.props.style).color).toBe(colors.palette.grey[500]);
    expect(search.props.placeholderTextColor).toBe(colors.palette.grey[500]);
  });
});

describe("painel \"Filtrar propriedades\" (TASK-ORG-029; PROP 05.50)", () => {
  async function openPanel() {
    const filters = renderer.root.find(
      (node) => node.props.accessibilityLabel === "Exibir filtros" && node.props.onPress,
    );
    await act(async () => {
      filters.props.onPress();
    });
  }

  function chip(label) {
    return renderer.root.find(
      (node) => node.props.accessibilityRole === "radio" && node.props.onPress
        && node.findAll((child) => child.props.children === label).length > 0,
    );
  }

  function statusPill() {
    return renderer.root.find(
      (node) =>
        node.props.accessibilityHint === "Escolhe a situação das propriedades da lista" &&
        node.props.onPress,
    );
  }

  const radios = () =>
    renderer.root.findAll((node) => node.props.accessibilityRole === "radio" && node.props.onPress);

  // SPEC-019, história 1 (PROP 19.01, DEC-114 q3): a situação fica na pílula da
  // lista, fora do painel.
  it("a pílula \"Situação: Todas\" mostra a dica; escolher \"Inativas\" aplica na lista", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockImplementation(async () => page([PROPERTY], 58));

    await render();

    expect(hasText("Situação: Todas")).toBe(true);
    expect(hasText('"Todas" inclui ativos e inativos.')).toBe(true);
    expect(listProperties).toHaveBeenCalledWith(
      expect.objectContaining({ pageSize: 10, filters: expect.objectContaining({ status: "all" }) }),
    );
    expect(radios()).toHaveLength(0);

    await act(async () => {
      statusPill().props.onPress();
    });
    expect(radios()).toHaveLength(3);
    expect(chip("Todas").props.accessibilityState).toEqual({ checked: true });

    await act(async () => {
      chip("Inativas").props.onPress();
    });

    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, pageSize: 10, filters: expect.objectContaining({ status: "inactive" }) }),
    );
    expect(hasText("Situação: Inativas")).toBe(true);
    expect(hasText('"Todas" inclui ativos e inativos.')).toBe(false);
    expect(radios()).toHaveLength(0);
  });

  it("o painel não tem a situação; \"Ver N propriedades\" conta com a busca e a situação da pílula", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockImplementation(async ({ pageSize, filters }) =>
      pageSize === 1
        ? page([], filters.type === "hotel" ? 12 : 58)
        : page([PROPERTY], 58),
    );

    await render();
    await act(async () => {
      statusPill().props.onPress();
    });
    await act(async () => {
      chip("Inativas").props.onPress();
    });
    const searchInput = renderer.root.find(
      (node) => node.props.placeholder === "Buscar propriedade" && node.props.onChangeText,
    );
    await act(async () => {
      searchInput.props.onChangeText("Rede");
    });
    await openPanel();

    expect(hasText("Filtrar propriedades")).toBe(true);
    expect(radios()).toHaveLength(0);
    // A folha sobe por cima da tela: a lista atrás dela não muda.
    const FilterPanel = require("@/components/ui/FilterPanel").default;
    expect(renderer.root.findByType(FilterPanel).props.presentation).toBe("scrollSheet");
    expect(texts()).toContain("58 propriedades encontradas");
    expect(hasText("Situação: Inativas")).toBe(true);

    const InlineSelect = require("@/components/ui/InlineSelect").default;
    await act(async () => {
      renderer.root
        .find((node) => node.type === InlineSelect && node.props.label === "Tipo de propriedade")
        .props.onChange("hotel");
    });

    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({
        pageSize: 1,
        search: "Rede",
        filters: expect.objectContaining({ type: "hotel", status: "inactive" }),
      }),
    );
    expect(hasText("Ver 12 propriedades")).toBe(true);
    expect(hasText("Limpar (1)")).toBe(true);
  });

  it("\"Limpar (n)\" volta tipo e região ao padrão, mantém a situação e aplica na lista", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockImplementation(async () => page([PROPERTY], 58));

    await render();
    await act(async () => {
      statusPill().props.onPress();
    });
    await act(async () => {
      chip("Ativas").props.onPress();
    });
    await openPanel();
    const InlineSelect = require("@/components/ui/InlineSelect").default;
    await act(async () => {
      renderer.root
        .find((node) => node.type === InlineSelect && node.props.label === "Tipo de propriedade")
        .props.onChange("hotel");
    });
    const Button = require("@/components/ui/Button").default;
    await act(async () => {
      renderer.root.find((node) => node.type === Button && node.props.label === "Ver 58 propriedades").props.onPress();
    });
    await openPanel();

    expect(hasText("Limpar (1)")).toBe(true);
    await act(async () => {
      renderer.root
        .find(
          (node) =>
            node.props.accessibilityRole === "button" &&
            node.props.onPress &&
            typeof node.props.style === "function" &&
            node.findAll((child) => child.props.children === "Limpar (1)").length > 0,
        )
        .props.onPress();
    });

    expect(hasText("Limpar (1)")).toBe(false);
    const listCalls = listProperties.mock.calls.filter(([args]) => args.pageSize === 10);
    expect(listCalls[listCalls.length - 1][0].filters).toMatchObject({ type: "", status: "active" });
  });

  it("o \"x\" fecha o painel sem aplicar a escolha", async () => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockImplementation(async () => page([PROPERTY], 58));
    const FilterPanel = require("@/components/ui/FilterPanel").default;

    await render();
    await openPanel();
    await act(async () => {
      renderer.root.findByType(FilterPanel).props.onChange("type", "hotel");
    });
    await act(async () => {
      renderer.root
        .find((node) => node.props.accessibilityLabel === "Fechar" && node.props.onPress)
        .props.onPress();
    });

    expect(renderer.root.findAllByType(FilterPanel)).toHaveLength(0);
    const listCalls = listProperties.mock.calls.filter(([args]) => args.pageSize === 10);
    expect(listCalls.every(([args]) => args.filters.type === "")).toBe(true);

    await openPanel();
    expect(renderer.root.findByType(FilterPanel).props.values.type).toBe("");
  });
});

// SPEC-005, história 5; estados do campo Região na tabela "Telas e estados" (D8).
describe("campo Região do filtro", () => {
  const REGIONS = [
    { label: "Norte", value: "north" },
    { label: "Centro-Oeste", value: "center_west" },
  ];

  function regionSelect() {
    const InlineSelect = require("@/components/ui/InlineSelect").default;
    return renderer.root.find((node) => node.type === InlineSelect && node.props.label === "Região");
  }

  async function openFilters() {
    const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
    await act(async () => {
      renderer.root.findByType(SearchFilterBar).props.onFilterPress();
    });
  }

  beforeEach(() => {
    useUserPermissionsState.mockReturnValue(permissionsState(READER));
    listProperties.mockResolvedValue(page([PROPERTY]));
  });

  it("carregando: o campo avisa e a lista continua", async () => {
    getPropertyFormOptions.mockReturnValueOnce(new Promise(() => {}));
    await render();
    await openFilters();

    expect(regionSelect().props.placeholder).toBe("Carregando as opções…");
    expect(regionSelect().props.options).toEqual([{ label: "Todas as regiões", value: "" }]);
    expect(hasText("Sede Curitiba")).toBe(true);
  });

  it("disponível: as opções do servidor à vista, com \"Todas as regiões\" primeiro e marcada", async () => {
    getPropertyFormOptions.mockResolvedValueOnce({ types: [], states: [], regions: REGIONS });
    await render();
    await openFilters();

    const options = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "radio" && node.props.onPress,
    );
    expect(options.map((node) => node.props.accessibilityLabel)).toEqual([
      "Todas as regiões",
      "Norte",
      "Centro-Oeste",
    ]);
    expect(options.map((node) => node.props.accessibilityState.checked)).toEqual([true, false, false]);

    await act(async () => {
      options[1].props.onPress();
    });
    expect(listProperties).toHaveBeenLastCalledWith(
      expect.objectContaining({ pageSize: 1, filters: expect.objectContaining({ region: "north" }) }),
    );
  });

  it("erro ao obter as opções: só o campo Região fica indisponível", async () => {
    getPropertyFormOptions.mockRejectedValueOnce(new Error("indisponível"));
    await render();
    await openFilters();

    expect(regionSelect().props.placeholder).toBe("Indisponível");
    expect(hasText(
      "Não foi possível carregar as regiões. Os outros filtros e a lista continuam funcionando.",
    )).toBe(true);
    expect(regionSelect().props.options).toEqual([{ label: "Todas as regiões", value: "" }]);
    expect(hasText("Sede Curitiba")).toBe(true);
    const InlineSelect = require("@/components/ui/InlineSelect").default;
    const type = renderer.root.find(
      (node) => node.type === InlineSelect && node.props.label === "Tipo de propriedade",
    );
    expect(type.props.options.length).toBe(3);
  });
});
