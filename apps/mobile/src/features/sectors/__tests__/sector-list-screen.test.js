// Lista de setores (SPEC-006, história 1; SET 06.01 e 06.13), sobre o mock de
// cliente. Casos da seção 1 de specs/006-setores/contracts/regras-do-aplicativo.md.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, { testID: "rolagem" }, children);
});
// O seletor de métrica usa o `react-native-reanimated`, que não roda no Jest.
jest.mock("@/components/ui/SegmentedControl", () => {
  const React = require("react");
  const { Text, View } = require("react-native");
  function MockSegmentedControl({ options = [] }) {
    return React.createElement(
      View,
      null,
      options.map((option) => React.createElement(Text, { key: option.value }, option.label)),
    );
  }
  return {
    __esModule: true,
    default: MockSegmentedControl,
    SEGMENTED_CONTROL_APPEARANCES: { SOFT: "soft" },
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useUserPermissions", () => ({ useUserPermissionsState: jest.fn() }));
jest.mock("@/services/sectors/sectors-service", () => {
  const actual = jest.requireActual("@/services/sectors/sectors-service");
  return {
    ...actual,
    listSectors: jest.fn(actual.listSectors),
    exportSectorsReport: jest.fn(actual.exportSectorsReport),
    getSectorFormOptions: jest.fn(actual.getSectorFormOptions),
    getSectorPresenceRanking: jest.fn(actual.getSectorPresenceRanking),
  };
});
jest.mock("@/services/files/deliver-file", () => ({ deliverFile: jest.fn(() => Promise.resolve()) }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const StateCard = require("@/components/ui/StateCard").default;
const { useUserPermissionsState } = require("@/hooks/useUserPermissions");
const sectorsService = require("@/services/sectors/sectors-service");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_SECTORS } = require("@/services/mocks/fixtures/sectors-fixtures");
const { resetPropertyTypeSectors } = require("@/services/mocks/property-type-sectors-store");
const { SECTOR_WITHOUT_PRESENCE_LABEL } = require("@/features/sectors/sector-presentation");
const SectorsScreen = require("../../../app/sectors/index").default;

const READER = ["structures.sectors.read"];
const CREATOR = ["structures.sectors.read", "structures.sectors.create"];

let renderer;

function permissionsState(permissions) {
  return { permissions, isLoaded: true, hasError: false, reload: jest.fn() };
}

async function render(permissions = CREATOR) {
  useUserPermissionsState.mockReturnValue(permissionsState(permissions));
  await act(async () => {
    renderer = create(React.createElement(SectorsScreen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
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
    await button(label).props.onPress();
  });
}

async function openFilters() {
  const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onFilterPress();
  });
}

async function chooseFilter(key, value) {
  const FilterPanel = require("@/components/ui/FilterPanel").default;
  await act(async () => {
    renderer.root.findByType(FilterPanel).props.onChange(key, value);
  });
  await act(async () => {});
}

/** Toque num botão sem `label`, pelo que o leitor de tela diz. */
async function tap(accessibilityLabel) {
  await act(async () => {
    renderer.root
      .findAll(
        (node) =>
          node.props.accessibilityLabel === accessibilityLabel &&
          typeof node.props.onPress === "function",
      )[0]
      .props.onPress();
  });
  await act(async () => {});
}

function panel() {
  const FilterPanel = require("@/components/ui/FilterPanel").default;
  return renderer.root.findByType(FilterPanel).props;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.clearAllMocks();
  resetPropertyTypeSectors();
});

describe("lista de setores (SPEC-006, história 1)", () => {
  it("abre em Todas, A–Z, página 1 com 10 itens, e com o painel de presença (cenário 1)", async () => {
    await render();

    expect(sectorsService.listSectors.mock.calls[0][0]).toEqual(
      expect.objectContaining({
        page: 1,
        pageSize: 10,
        sortBy: "name",
        sortOrder: "asc",
        filters: expect.objectContaining({ status: "all" }),
      }),
    );
    expect(hasText("Propriedades")).toBe(true);
    expect(hasText("Colaboradores")).toBe(true);
    expect(hasText("Maior presença")).toBe(true);
    expect(texts()).toContain(`${MOCK_SECTORS.length} setores`);
    expect(texts()).toContain("Ordenar: Nome");
  });

  it("\"Mostrar mais\" acrescenta itens e atualiza \"Mostrando X de Y setores\" (cenário 3)", async () => {
    await render();
    const total = MOCK_SECTORS.length;

    expect(texts()).toContain(`Mostrando ${Math.min(10, total)} de ${total} setores`);
    await press(`Mostrar mais ${Math.min(10, total - 10)}`);

    expect(texts()).toContain(`Mostrando ${Math.min(20, total)} de ${total} setores`);
    expect(sectorsService.listSectors).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 2, pageSize: 10 }),
    );
  });

  it("\"Ordenar\" inverte e troca para data, recomeçando da página 1 (AJUSTE-034)", async () => {
    await render();
    await press(`Mostrar mais ${Math.min(10, MOCK_SECTORS.length - 10)}`);

    await tap("Ordem: Nome, de A a Z");
    expect(sectorsService.listSectors).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, sortBy: "name", sortOrder: "desc" }),
    );

    await tap("Ordenar por nome");
    expect(texts()).toContain("Ordenar: Data");
    expect(sectorsService.listSectors).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 1, sortBy: "createdAt", sortOrder: "desc" }),
    );
  });

  it("\"Ver N setores\" conta antes de aplicar, e a lista só muda ao tocar (cenário 4)", async () => {
    await render();
    await openFilters();
    const before = sectorsService.listSectors.mock.calls.filter(([args]) => args.pageSize === 10)
      .length;

    await chooseFilter("status", "inactive");
    const inactive = MOCK_SECTORS.filter((sector) => sector.status === "inactive").length;

    expect(panel().applyLabel).toBe(
      inactive === 1 ? "Ver 1 setor" : `Ver ${inactive} setores`,
    );
    expect(
      sectorsService.listSectors.mock.calls.filter(([args]) => args.pageSize === 10).length,
    ).toBe(before);

    await act(async () => {
      await panel().onApply();
    });

    expect(sectorsService.listSectors).toHaveBeenLastCalledWith(
      expect.objectContaining({ pageSize: 10, filters: expect.objectContaining({ status: "inactive" }) }),
    );
  });

  it("\"Ver setores\" quando a contagem falha, e \"Ver 0 setores\" sem resultado (cenário 4)", async () => {
    await render();
    await openFilters();

    sectorsService.listSectors.mockRejectedValueOnce(new Error("falha"));
    await chooseFilter("type", "support");
    expect(panel().applyLabel).toBe("Ver setores");

    sectorsService.listSectors.mockResolvedValueOnce({
      items: [],
      pagination: { page: 1, pageSize: 1, totalItems: 0, totalPages: 1 },
    });
    await chooseFilter("presence", "headquarters");
    expect(panel().applyLabel).toBe("Ver 0 setores");
  });

  it("\"Limpar\" volta a Todas (cenário 5)", async () => {
    await render();
    await openFilters();
    await chooseFilter("status", "inactive");
    await act(async () => {
      await panel().onApply();
    });

    await openFilters();
    await act(async () => {
      await panel().onClear();
    });

    expect(sectorsService.listSectors).toHaveBeenLastCalledWith(
      expect.objectContaining({ filters: { presence: "", type: "", status: "all" } }),
    );
  });

  it("sem resultados, mostra o estado e esconde o painel de presença (cenário 6)", async () => {
    sectorsService.listSectors.mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 1 },
    });
    await render();
    await act(async () => {
      const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
      renderer.root.findByType(SearchFilterBar).props.onChangeText("nada");
    });
    await act(async () => {});

    expect(texts()).toContain("Nenhum setor encontrado");
    expect(renderer.root.findByType(StateCard).props.icon).toBe("search");
    expect(hasText("Maior presença")).toBe(false);
    sectorsService.listSectors.mockReset();
  });

  it.each([
    [CREATOR, true],
    [READER, false],
  ])("vazio: \"Cadastrar setor\" só para quem cadastra (cenário 7)", async (permissions, shows) => {
    const actual = jest.requireActual("@/services/sectors/sectors-service");
    sectorsService.listSectors.mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 1 },
    });
    await render(permissions);

    expect(texts()).toContain("Nenhum setor cadastrado ainda");
    expect(renderer.root.findByType(StateCard).props.icon).toBe("list");
    expect(Boolean(button("Cadastrar setor"))).toBe(shows);
    sectorsService.listSectors.mockImplementation(actual.listSectors);
  });

  it("erro com \"Tentar novamente\" (cenário 8)", async () => {
    const actual = jest.requireActual("@/services/sectors/sectors-service");
    sectorsService.listSectors.mockRejectedValueOnce(
      new ApiRequestError("Erro", { status: 500, code: "INTERNAL_SERVER_ERROR" }),
    );
    await render();

    expect(texts()).toContain("Não foi possível carregar os setores");
    sectorsService.listSectors.mockImplementation(actual.listSectors);
    await press("Tentar novamente");

    expect(texts()).toContain(`${MOCK_SECTORS.length} setores`);
  });

  it("\"Tentar novamente\" também recarrega o painel e os tipos de setor (cenário 8)", async () => {
    const failure = new ApiRequestError("Erro", { status: 502, code: "BAD_GATEWAY" });
    sectorsService.listSectors.mockRejectedValueOnce(failure);
    sectorsService.getSectorPresenceRanking.mockRejectedValueOnce(failure);
    sectorsService.getSectorFormOptions.mockRejectedValueOnce(failure);
    await render();
    await press("Tentar novamente");
    await act(async () => {});

    expect(texts()).toContain(`${MOCK_SECTORS.length} setores`);
    expect(hasText("Não foi possível carregar a comparação.")).toBe(false);
    expect(hasText("Maior presença")).toBe(true);

    await openFilters();
    const FilterPanel = require("@/components/ui/FilterPanel").default;
    const { fields } = renderer.root.findByType(FilterPanel).props;
    expect(JSON.stringify(fields)).toContain("operational");
  });

  it("carregando mostra o esqueleto (cenário 8)", async () => {
    const actual = jest.requireActual("@/services/sectors/sectors-service");
    sectorsService.listSectors.mockReturnValueOnce(new Promise(() => {}));
    await render();

    expect(hasText("Carregando setores")).toBe(true);
    sectorsService.listSectors.mockImplementation(actual.listSectors);
  });

  it("sem permissão de leitura, nem busca nem filtros (cenário 9)", async () => {
    await render([]);

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(sectorsService.listSectors).not.toHaveBeenCalled();
  });

  it("\"Cadastrar setor\" fica na barra fixa, fora da rolagem (cenário 10)", async () => {
    await render();
    const scroll = renderer.root.find((node) => node.props.testID === "rolagem");

    expect(button("Cadastrar setor")).toBeDefined();
    expect(
      scroll.findAll((node) => node.props.label === "Cadastrar setor" && node.props.onPress),
    ).toHaveLength(0);
    await press("Cadastrar setor");
    expect(router.push).toHaveBeenCalledWith("/sectors/new");
  });

  it("busca, \"Filtros\" e \"Exportar relatório\" vêm antes do quadro, sem \"Todos os setores\" (SET 06.01)", async () => {
    await render();
    const top = ["Buscar setor", "Filtros", "Exportar relatório", "Presença nos hotéis e sedes"];
    const order = renderer.root
      .findAll((node) => typeof node.type === "string")
      .map((node) => node.props.placeholder ?? node.props.children)
      .filter((value) => top.includes(value));

    expect(order).toEqual(top);
    expect(texts()).not.toContain("Todos os setores");
    expect(button("Cadastrar setor").props.iconLeft).toBeUndefined();
  });

  it("título em Inter, texto da busca cinza e \"Filtros\" com borda cinza e redonda (SET 06.01)", async () => {
    const { StyleSheet } = require("react-native");
    const { colors, fontFamilies } = require("@/theme");
    await render();
    const title = renderer.root.find(
      (node) => node.type === "Text" && node.props.children === "Setores",
    );
    const search = renderer.root.findAll(
      (node) => node.props.placeholder === "Buscar setor" && node.props.placeholderTextColor,
    )[0];

    expect(StyleSheet.flatten(title.props.style).fontFamily).toBe(fontFamilies.inter.bold);
    expect(search.props.placeholderTextColor).toBe(colors.palette.grey[500]);
    expect(StyleSheet.flatten(button("Filtros").props.style)).toMatchObject({
      borderColor: colors.palette.grey[200],
      borderRadius: 999,
    });
  });

  it("os filtros abrem na folha, e o \"x\" fecha sem aplicar a escolha (SET 06.13)", async () => {
    const FilterPanel = require("@/components/ui/FilterPanel").default;
    await render();
    await openFilters();
    expect(panel().presentation).toBe("scrollSheet");

    const hotel = () =>
      renderer.root.findAll(
        (node) =>
          node.props.accessibilityRole === "radio" &&
          node.props.accessibilityLabel === "Hotel" &&
          node.props.onPress,
      )[0];
    const toggleHotel = () =>
      act(async () => {
        hotel().props.onPress();
      });
    await toggleHotel();
    expect(hotel().props.accessibilityState.checked).toBe(true);
    // Tocar de novo desmarca: o frame não tem um botão para "todos".
    await toggleHotel();
    expect(hotel().props.accessibilityState.checked).toBe(false);
    await toggleHotel();

    await act(async () => {
      renderer.root
        .findAll((node) => node.props.accessibilityLabel === "Fechar" && node.props.onPress)[0]
        .props.onPress();
    });

    expect(renderer.root.findAllByType(FilterPanel)).toHaveLength(0);
    const listCalls = sectorsService.listSectors.mock.calls.filter(([args]) => args.pageSize === 10);
    expect(listCalls.every(([args]) => args.filters.presence === "")).toBe(true);
    await openFilters();
    expect(panel().values.presence).toBe("");
  });

  it("tocar no cartão abre o detalhe do setor (SET 06.01)", async () => {
    const SectorCard = require("@/features/sectors/components/SectorCard").default;
    await render();
    const card = renderer.root.findAllByType(SectorCard)[0];
    await act(async () => {
      card
        .findAll((node) => node.props.accessibilityRole === "button" && node.props.onPress)[0]
        .props.onPress();
    });

    expect(router.push).toHaveBeenCalledWith(`/sectors/${card.props.sector.id}`);
  });

  it("falha de rede mostra o estado sem conexão (caso de borda)", async () => {
    const actual = jest.requireActual("@/services/sectors/sectors-service");
    sectorsService.listSectors.mockRejectedValueOnce(
      new ApiRequestError("Sem conexão", { status: 0, code: "NETWORK_ERROR" }),
    );
    await render();

    expect(texts()).toContain("Sem conexão");
    expect(button("Tentar novamente")).toBeDefined();
    sectorsService.listSectors.mockImplementation(actual.listSectors);
  });

  it("setor sem tipo de propriedade mostra a presença vazia, e nenhum texto tem `SET-`", async () => {
    await render();
    // Carrega todas as páginas, para ver todos os setores do mock.
    for (let index = 0; index < 5; index += 1) {
      const more = renderer.root.findAll(
        (node) => String(node.props.label).startsWith("Mostrar mais") && node.props.onPress,
      )[0];
      if (!more) break;
      await act(async () => {
        await more.props.onPress();
      });
    }

    expect(hasText(SECTOR_WITHOUT_PRESENCE_LABEL)).toBe(true);
    expect(texts().some((text) => /SET-/.test(text))).toBe(false);
  });
});

// SPEC-006, história 5 (D2, D9, D10 e D11; contracts/regras-do-aplicativo.md,
// seção 7).
describe("exportação do relatório de setores (SPEC-006, história 5)", () => {
  const AppModal = require("@/components/ui/AppModal").default;

  function exportButton() {
    return renderer.root.findAll(
      (node) => node.props.label === "Exportar relatório" && node.props.loadingLabel,
    )[0];
  }

  function modal() {
    const props = renderer.root.findByType(AppModal).props;
    return props.visible ? props : null;
  }

  function restoreList() {
    const actual = jest.requireActual("@/services/sectors/sectors-service");
    sectorsService.listSectors.mockImplementation(actual.listSectors);
    sectorsService.exportSectorsReport.mockImplementation(actual.exportSectorsReport);
  }

  afterEach(restoreList);

  it("com Hotel e \"Todas\" e a lista em Z–A, envia `presence=hotels` e `status=all`, sem ordem (cenários 1 e 2)", async () => {
    await render();
    await openFilters();
    await chooseFilter("presence", "hotels");
    await act(async () => {
      panel().onApply();
    });
    await act(async () => {});
    await tap("Ordem: Nome, de A a Z");
    await press("Exportar relatório");

    expect(sectorsService.exportSectorsReport).toHaveBeenCalledTimes(1);
    const [args] = sectorsService.exportSectorsReport.mock.calls[0];
    expect(args.filters).toEqual(expect.objectContaining({ status: "all", presence: "hotels" }));
    expect(Object.keys(args).sort()).toEqual(["filters", "search"]);
    expect(modal().title).toBe("Relatório de setores baixado.");
  });

  it("durante a geração, mostra \"Gerando relatório…\" e bloqueia o botão (cenário 3)", async () => {
    sectorsService.exportSectorsReport.mockReturnValue(new Promise(() => {}));
    await render();
    await act(async () => {
      exportButton().props.onPress();
    });

    expect(exportButton().props.loading).toBe(true);
    expect(exportButton().props.loadingLabel).toBe("Gerando relatório…");
    await act(async () => {
      exportButton().props.onPress();
    });
    expect(sectorsService.exportSectorsReport).toHaveBeenCalledTimes(1);
  });

  it("na falha, \"Tentar novamente\" repete com os mesmos filtros (cenário 3)", async () => {
    sectorsService.exportSectorsReport.mockRejectedValueOnce(
      new ApiRequestError("Erro", { status: 500, code: "INTERNAL_SERVER_ERROR" }),
    );
    await render();
    await press("Exportar relatório");

    expect(modal().title).toBe("Não foi possível gerar o relatório");
    expect(modal().description).toBe(
      "Tente novamente em instantes. Se o problema continuar, fale com o suporte.",
    );
    expect(modal().primaryAction.label).toBe("Tentar novamente");
    // Toca o botão do próprio pop-up, para passar pelo `AppModal`.
    await press("Tentar novamente");
    await act(async () => {});

    const calls = sectorsService.exportSectorsReport.mock.calls;
    expect(calls).toHaveLength(2);
    expect(calls[1][0]).toEqual(calls[0][0]);
    expect(modal()?.title).toBe("Relatório de setores baixado.");
  });

  it.each([
    [
      "na falha",
      new ApiRequestError("Erro", { status: 500, code: "INTERNAL_SERVER_ERROR" }),
      "Não foi possível gerar o relatório",
    ],
    [
      "sem conexão",
      new ApiRequestError("Sem conexão", { status: 0, code: "NETWORK_ERROR" }),
      "Sem conexão",
    ],
  ])("%s, se a nova tentativa falhar de novo, o aviso continua à vista (cenário 3)", async (_case, error, title) => {
    sectorsService.exportSectorsReport.mockRejectedValueOnce(error).mockRejectedValueOnce(error);
    await render();
    await press("Exportar relatório");
    await press("Tentar novamente");
    await act(async () => {});

    expect(sectorsService.exportSectorsReport).toHaveBeenCalledTimes(2);
    expect(modal()?.title).toBe(title);
  });

  it("sem conexão, mostra o aviso de sem conexão (D11)", async () => {
    sectorsService.exportSectorsReport.mockRejectedValueOnce(
      new ApiRequestError("Sem conexão", { status: 0, code: "NETWORK_ERROR" }),
    );
    await render();
    await press("Exportar relatório");

    expect(modal().title).toBe("Sem conexão");
    expect(modal().primaryAction.label).toBe("Tentar novamente");
  });

  it.each([
    ["sem resultados", "nada"],
    ["vazio", ""],
  ])("a ação aparece no estado %s (SET 01.2 e 01.3)", async (_state, search) => {
    sectorsService.listSectors.mockResolvedValue({
      items: [],
      pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 1 },
    });
    await render();
    if (search) {
      await act(async () => {
        const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
        renderer.root.findByType(SearchFilterBar).props.onChangeText(search);
      });
      await act(async () => {});
    }

    expect(exportButton()).toBeDefined();
  });

  it("a ação aparece no erro de carregamento (SET 01.4)", async () => {
    sectorsService.listSectors.mockRejectedValue(
      new ApiRequestError("Erro", { status: 500, code: "INTERNAL_SERVER_ERROR" }),
    );
    await render();

    expect(texts()).toContain("Não foi possível carregar os setores");
    expect(exportButton()).toBeDefined();
  });

  it("sem permissão de leitura, a ação não aparece (cenário 6)", async () => {
    await render([]);

    expect(exportButton()).toBeUndefined();
    expect(button("Exportar relatório")).toBeUndefined();
  });
});
