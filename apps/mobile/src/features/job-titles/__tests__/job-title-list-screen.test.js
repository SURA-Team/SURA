// Lista de cargos (SPEC-007, história 1; CARG 01 a 01.9), sobre o mock de
// cliente. Casos da seção 1 de specs/007-cargos/contracts/regras-do-aplicativo.md.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { roles: ["admin"] } };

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
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useDebouncedValue", () => (value) => value);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/hooks/useUserPermissions", () => {
  const actual = jest.requireActual("@/hooks/useUserPermissions");
  return { ...actual, useUserPermissionsState: jest.fn(actual.useUserPermissionsState) };
});
jest.mock("@/services/job-titles/job-titles-service", () => {
  const actual = jest.requireActual("@/services/job-titles/job-titles-service");
  return { ...actual, listJobTitles: jest.fn(actual.listJobTitles) };
});
jest.mock("@/services/users/users-service", () => {
  const actual = jest.requireActual("@/services/users/users-service");
  const spied = {};
  Object.keys(actual).forEach((key) => {
    spied[key] = typeof actual[key] === "function" ? jest.fn(actual[key]) : actual[key];
  });
  return spied;
});

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const jobTitlesService = require("@/services/job-titles/job-titles-service");
const usersService = require("@/services/users/users-service");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_JOB_TITLES } = require("@/services/mocks/fixtures/job-titles-fixtures");
const { resetJobTitles } = require("@/services/mocks/job-titles-store");
const { useUserPermissionsState } = require("@/hooks/useUserPermissions");
const FilterChips = require("@/components/ui/FilterChips").default;
const FilterPanel = require("@/components/ui/FilterPanel").default;
const SearchFilterBar = require("@/components/ui/SearchFilterBar").default;
const JobTitleCard = require("@/features/job-titles/components/JobTitleCard").default;
const JobTitlesScreen = require("../../../app/job-titles/index").default;

const TOTAL = MOCK_JOB_TITLES.length;
const ACTIVE_TOTAL = MOCK_JOB_TITLES.filter((item) => item.status === "active").length;

let renderer;

async function render(roles = ["admin"]) {
  mockSession.user = { roles };
  await act(async () => {
    renderer = create(React.createElement(JobTitlesScreen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function hasText(pattern) {
  return texts().some((value) => (pattern instanceof RegExp ? pattern.test(value) : value.includes(pattern)));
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
  await act(async () => {});
}

async function openFilters() {
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onFilterPress();
  });
  await act(async () => {});
}

async function chooseStatus(value) {
  await act(async () => {
    renderer.root.findByType(FilterPanel).props.onChange("status", value);
  });
  await act(async () => {});
}

function panel() {
  return renderer.root.findByType(FilterPanel).props;
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchFilterBar).props.onChangeText(value);
  });
  await act(async () => {});
}

function cardNames() {
  return renderer.root.findAllByType(JobTitleCard).map((card) => card.props.jobTitle.name);
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.clearAllMocks();
  resetJobTitles();
});

describe("lista de cargos (SPEC-007, história 1)", () => {
  it("abre com status=all, por nome, A–Z, página 1 com 10, sem código nem setor (cenário 1)", async () => {
    await render();

    expect(jobTitlesService.listJobTitles.mock.calls[0][0]).toEqual({
      page: 1,
      pageSize: 10,
      search: "",
      status: "all",
      sortBy: "name",
      sortOrder: "asc",
    });
    const names = cardNames();
    expect(names).toHaveLength(10);
    expect(names).toEqual(
      [...names].sort((a, b) => a.localeCompare(b, "pt-BR", { sensitivity: "base" })),
    );
    expect(hasText(/CAR-\d{4}/)).toBe(false);
    expect(hasText("Setor")).toBe(false);
  });

  it("\"Mostrar mais\" acrescenta sem repetir e atualiza \"Mostrando X de Y cargos\" (cenário 2)", async () => {
    await render();
    expect(texts()).toContain(`Mostrando 10 de ${TOTAL} cargos`);

    await press(`Mostrar mais ${TOTAL - 10}`);

    expect(texts()).toContain(`Mostrando ${TOTAL} de ${TOTAL} cargos`);
    expect(new Set(cardNames()).size).toBe(TOTAL);
    expect(jobTitlesService.listJobTitles).toHaveBeenLastCalledWith(
      expect.objectContaining({ page: 2, pageSize: 10, status: "all" }),
      expect.anything(),
    );
    // Na última página o botão some.
    expect(hasText("Mostrar mais")).toBe(false);
  });

  it("a falha da próxima página mantém os itens e mostra o aviso abaixo do botão (cenário 2; CARG 07.11)", async () => {
    await render();
    jobTitlesService.listJobTitles.mockRejectedValueOnce(
      new ApiRequestError("Erro.", { status: 500, code: "INTERNAL_SERVER_ERROR" }),
    );

    await press(`Mostrar mais ${TOTAL - 10}`);

    expect(cardNames()).toHaveLength(10);
    expect(texts()).toContain("Não foi possível carregar mais itens.");
    expect(hasText("Não foi possível carregar os cargos")).toBe(false);
    // O botão continua, e o aviso fica abaixo dele.
    const all = texts();
    expect(all.indexOf(`Mostrar mais ${TOTAL - 10}`)).toBeGreaterThan(-1);
    expect(all.indexOf("Não foi possível carregar mais itens.")).toBeGreaterThan(
      all.indexOf(`Mostrar mais ${TOTAL - 10}`),
    );
    await press("Tentar novamente");
    expect(cardNames()).toHaveLength(TOTAL);
    expect(hasText("Não foi possível carregar mais itens.")).toBe(false);
  });

  it("\"Ver N cargos\" muda a cada escolha e a lista só muda ao aplicar, com chip e Limpar filtros (cenário 3)", async () => {
    await render();
    // CARG 07.01: "Filtros" em pílula, sem preenchimento sem filtro aplicado.
    expect(renderer.root.findByType(SearchFilterBar).props.appearance).toBe("pill");
    expect(renderer.root.findByType(SearchFilterBar).props.filterActive).toBe(false);
    await openFilters();

    // CARG 07.04: folha que sobe do rodapé.
    expect(panel().presentation).toBe("sheet");
    expect(panel().fields.map((field) => field.label)).toEqual(["Situação"]);
    expect(panel().applyLabel).toBe(`Ver ${TOTAL} cargos`);
    await chooseStatus("inactive");
    expect(panel().applyLabel).toBe("Ver 1 cargo");
    await chooseStatus("active");
    expect(panel().applyLabel).toBe(`Ver ${ACTIVE_TOTAL} cargos`);
    // Antes de aplicar, a lista não muda.
    expect(texts()).toContain(`Mostrando 10 de ${TOTAL} cargos`);

    await act(async () => panel().onApply());
    await act(async () => {});

    expect(texts()).toContain("Ativas");
    // Estado "Filtrada": "Filtros (1)" com o filtro aplicado (spec, história 1).
    expect(renderer.root.findByType(SearchFilterBar).props.filterLabel).toBe("Filtros (1)");
    expect(renderer.root.findByType(SearchFilterBar).props.filterActive).toBe(true);
    // CARG 07.05: chip roxo cheio.
    expect(renderer.root.findByType(FilterChips).props.appearance).toBe("filled");
    expect(texts()).toContain(`Mostrando 10 de ${ACTIVE_TOTAL} cargos`);
    expect(jobTitlesService.listJobTitles).toHaveBeenLastCalledWith(
      expect.objectContaining({ status: "active", page: 1 }),
      expect.anything(),
    );

    // "Limpar filtros" do FilterChips.
    await act(async () => renderer.root.findByType(FilterChips).props.onClear());
    await act(async () => {});
    expect(hasText("Ativas")).toBe(false);
    expect(renderer.root.findByType(SearchFilterBar).props.filterLabel).toBe("Filtros");
    expect(jobTitlesService.listJobTitles).toHaveBeenLastCalledWith(
      expect.objectContaining({ status: "all" }),
      expect.anything(),
    );
  });

  it("fechar a folha sem \"Ver N cargos\" descarta a escolha (CARG 07.04)", async () => {
    await render();
    await openFilters();
    await chooseStatus("inactive");
    expect(panel().values).toEqual({ status: "inactive" });

    await act(async () => panel().onClose());
    await act(async () => {});
    expect(renderer.root.findAllByType(FilterPanel)).toHaveLength(0);
    expect(renderer.root.findByType(SearchFilterBar).props.filterLabel).toBe("Filtros");

    await openFilters();
    expect(panel().values).toEqual({ status: "all" });
  });

  it("\"Ver cargos\" quando a contagem falha", async () => {
    await render();
    jobTitlesService.listJobTitles.mockRejectedValueOnce(new Error("falha"));
    await openFilters();

    expect(panel().applyLabel).toBe("Ver cargos");
  });

  it("busca sem correspondência com Limpar busca, que limpa busca e filtro (cenário 4)", async () => {
    await render();
    await search("zzz");

    expect(texts()).toContain("Nenhum cargo encontrado");
    await press("Limpar busca");
    expect(cardNames()).toHaveLength(10);
    expect(jobTitlesService.listJobTitles).toHaveBeenLastCalledWith(
      expect.objectContaining({ search: "", status: "all" }),
      expect.anything(),
    );
  });

  it("erro com Tentar novamente, que pede a lista de novo (cenário 5)", async () => {
    jobTitlesService.listJobTitles.mockRejectedValueOnce(
      new ApiRequestError("Erro.", { status: 500, code: "INTERNAL_SERVER_ERROR" }),
    );
    await render();

    expect(texts()).toContain("Não foi possível carregar os cargos");
    const calls = jobTitlesService.listJobTitles.mock.calls.length;
    await press("Tentar novamente");
    expect(jobTitlesService.listJobTitles.mock.calls.length).toBeGreaterThan(calls);
    expect(cardNames()).toHaveLength(10);
  });

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
    "com cargos na tela, falha de rede (%s) mostra a faixa e mantém busca e cargos (CARG 07.13)",
    async (code) => {
      await render();
      const before = cardNames();
      jobTitlesService.listJobTitles.mockRejectedValueOnce(
        new ApiRequestError("Sem rede.", { status: 0, code }),
      );
      await search("recep");

      expect(texts()).toContain("Sem internet. Sua busca continua aqui.");
      expect(renderer.root.findByType(SearchFilterBar).props.value).toBe("recep");
      expect(cardNames()).toEqual(before);
      expect(button("Cadastrar cargo").props.disabled).toBe(true);

      await press("Tentar novamente");
      expect(cardNames()).toEqual(["Gerente de Recepção", "Recepcionista"]);
      expect(hasText("Sem internet. Sua busca continua aqui.")).toBe(false);
      expect(button("Cadastrar cargo").props.disabled).toBeFalsy();
    },
  );

  it.each(["NETWORK_ERROR", "REQUEST_TIMEOUT"])(
    "falha de rede (%s) na primeira carga mostra o erro de carregamento (CARG 07.10)",
    async (code) => {
      jobTitlesService.listJobTitles.mockRejectedValueOnce(
        new ApiRequestError("Sem rede.", { status: 0, code }),
      );
      await render();

      expect(texts()).toContain("Não foi possível carregar os cargos");
      expect(hasText("Sem internet. Sua busca continua aqui.")).toBe(false);
      await press("Tentar novamente");
      expect(cardNames()).toHaveLength(10);
    },
  );

  it("sem `structures.jobTitles.read`, o aviso com Voltar ao início, sem busca (cenário 6)", async () => {
    await render(["manager"]);

    expect(texts()).toContain("Você não tem acesso a esta área");
    expect(renderer.root.findAllByType(SearchFilterBar)).toHaveLength(0);
    await press("Voltar ao início");
    expect(router.replace).toHaveBeenCalledWith("/home");
  });

  // Os números vêm na própria lista de cargos (SPEC-011).
  it("abrir, buscar e filtrar não chamam o Serviço de Usuários", async () => {
    await render();
    await search("a");
    await openFilters();
    await chooseStatus("inactive");

    Object.values(usersService)
      .filter((value) => typeof value === "function" && value.mock)
      .forEach((fn) => expect(fn).not.toHaveBeenCalled());
  });

  it("Cadastrar cargo na barra fixa só com as permissões do formulário", async () => {
    await render();
    await press("Cadastrar cargo");
    expect(router.push).toHaveBeenCalledWith("/job-titles/new");

    act(() => renderer.unmount());
    // Quem só lê não vê a ação.
    const actual = jest.requireActual("@/hooks/useUserPermissions").useUserPermissionsState;
    useUserPermissionsState.mockImplementation(() => ({
      permissions: ["structures.jobTitles.read"],
      isLoaded: true,
      hasError: false,
      reload: jest.fn(),
    }));
    try {
      await render();
      expect(cardNames()).toHaveLength(10);
      expect(button("Cadastrar cargo")).toBeUndefined();
    } finally {
      useUserPermissionsState.mockImplementation(actual);
    }
  });

  it("no estado vazio, Cadastrar cargo fica dentro do cartão e na barra fixa (CARG 07.08; DEC-096 q1)", async () => {
    jobTitlesService.listJobTitles.mockResolvedValueOnce({
      items: [],
      pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 0 },
    });
    await render();

    expect(texts()).toContain("Nenhum cargo cadastrado ainda");
    expect(
      renderer.root.findAll((node) => node.props.label === "Cadastrar cargo" && node.props.onPress),
    ).toHaveLength(2);
  });

  it("sem resultados, a contagem continua, com zero (CARG 07.09; DEC-096 q2)", async () => {
    await render();
    jobTitlesService.listJobTitles.mockResolvedValueOnce({
      items: [],
      pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 0 },
    });
    await search("sommelier");

    expect(texts()).toContain("Nenhum cargo encontrado");
    expect(texts()).toContain("0 cargos");
  });

  // CARG 01 e seção 4.4 da especificação de UX/UI (TASK-DOC-056): "N cargos" e
  // o controle "Ordenar", com "Nome" e "Data" e a seta da direção (FR-001).
  function pressable(accessibilityLabel) {
    return renderer.root.findAll(
      (node) =>
        node.props.accessibilityLabel === accessibilityLabel &&
        typeof node.props.onPress === "function",
    )[0];
  }

  async function tap(accessibilityLabel) {
    await act(async () => {
      pressable(accessibilityLabel).props.onPress();
    });
    await act(async () => {});
  }

  function lastQuery() {
    const { calls } = jobTitlesService.listJobTitles.mock;
    return calls[calls.length - 1][0];
  }

  it("mostra \"N cargos\" e abre em Nome, crescente", async () => {
    await render();

    expect(texts()).toContain(`${TOTAL} cargos`);
    expect(texts()).toContain("Ordenar: Nome");
    expect(pressable("Ordem: Nome, de A a Z")).toBeDefined();
  });

  it("a seta inverte a ordem: Nome de Z a A", async () => {
    await render();
    const ascending = cardNames();

    await tap("Ordem: Nome, de A a Z");

    expect(lastQuery()).toEqual(expect.objectContaining({ sortBy: "name", sortOrder: "desc" }));
    expect(pressable("Ordem: Nome, de Z a A")).toBeDefined();
    expect(cardNames()[0]).not.toBe(ascending[0]);
  });

  it("ao trocar o critério, Data começa dos mais recentes e Nome, de A a Z (CARG 07.02; AJUSTE-034)", async () => {
    await render();

    await tap("Ordenar por nome");

    expect(lastQuery()).toEqual(
      expect.objectContaining({ sortBy: "createdAt", sortOrder: "desc", page: 1 }),
    );
    expect(texts()).toContain("Ordenar: Data");

    await tap("Ordenar por data");
    expect(lastQuery()).toEqual(expect.objectContaining({ sortBy: "name", sortOrder: "asc" }));
  });

  it("o card inteiro abre o detalhe do cargo (CARG 01)", async () => {
    await render();
    const [first] = renderer.root.findAllByType(JobTitleCard);

    await act(async () => {
      first.findByProps({ accessibilityRole: "button" }).props.onPress();
    });

    expect(router.push).toHaveBeenCalledWith(`/job-titles/${first.props.jobTitle.id}`);
  });
});
