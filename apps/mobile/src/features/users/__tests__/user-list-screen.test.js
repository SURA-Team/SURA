// Lista de usuários (SPEC-015, T029 e T031; história 1; USR 15.01 a 15.16).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-quem-consulta", roles: ["admin"] } };
const mockRefocus = new Set();

jest.mock("expo-router", () => {
  const { useEffect, useState } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    // Cada `mockRefocus` repete o efeito, como ao voltar de outra tela.
    useFocusEffect: (effect) => {
      const [focusCount, setFocusCount] = useState(0);
      useEffect(effect, [effect, focusCount]);
      useEffect(() => {
        const refocus = () => setFocusCount((current) => current + 1);
        mockRefocus.add(refocus);
        return () => mockRefocus.delete(refocus);
      }, []);
    },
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
jest.mock("@/hooks/useKeyboardAwareInput", () => (_ref, onFocus) => onFocus);
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { Text, TextInput } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const Icon = require("@/components/ui/Icon").default;
const InlineSelect = require("@/components/ui/InlineSelect").default;
const UserCard = require("@/features/users/components/UserCard").default;
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const UsersScreen = require("../../../app/users/index").default;

const { PERMISSIONS } = permissionsService;
const READ = PERMISSIONS.USERS_READ;
const INVITE = PERMISSIONS.USERS_INVITATIONS_CREATE;
const PERSONAL_DATA = PERMISSIONS.USERS_PERSONAL_DATA_READ;

const property = { id: "property-1", name: "Hotel Batel" };
const userOf = (number, changes = {}) => ({
  id: `u${number}`,
  name: `Pessoa ${number}`,
  email: `pessoa${number}@exemplo.com`,
  status: "active",
  officialLink: {
    property,
    sector: { id: "sector-1", name: "Recepção" },
    jobTitle: { id: "job-title-1", name: "Recepcionista" },
  },
  ...changes,
});

/** Responde como o servidor, página por página, sobre `users`. */
function serve(users) {
  return async ({ page, pageSize }) => ({
    items: users.slice((page - 1) * pageSize, page * pageSize),
    pagination: {
      page,
      pageSize,
      totalItems: users.length,
      totalPages: Math.max(1, Math.ceil(users.length / pageSize)),
    },
  });
}

const PEOPLE = Array.from({ length: 25 }, (_, index) => userOf(index + 1));

let renderer;
let listUsers;

const flush = () => act(async () => jest.advanceTimersByTimeAsync(300));

async function open({ permissions = [READ, INVITE, PERSONAL_DATA], list = serve(PEOPLE) } = {}) {
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(permissions.map((code) => ({ code })));
  listUsers = jest.spyOn(usersService, "listUsers").mockImplementation(list);
  await act(async () => {
    renderer = create(React.createElement(UsersScreen));
  });
  await flush();
}

const textOf = (node) => [].concat(node.props.children).join("");
const texts = () => renderer.root.findAllByType(Text).map(textOf);
const cards = () => renderer.root.findAllByType(UserCard).map((node) => node.props.user.id);

function pressables(label) {
  return renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      (node.props.accessibilityLabel === label ||
        (!node.props.accessibilityLabel || node.props.accessibilityLabel === label) &&
          node.findAll((child) => child.type === Text && textOf(child) === label).length > 0),
  );
}

async function press(label) {
  // Sem esperar o que o toque devolve: há testes em que a resposta não chega.
  await act(async () => {
    pressables(label).at(-1).props.onPress();
  });
  await flush();
}

const searchInput = () => renderer.root.findAllByType(TextInput)[0];
const type = (text) => act(async () => searchInput().props.onChangeText(text));
/** Parâmetros das consultas da lista, sem as contagens do painel. */
const queries = () =>
  listUsers.mock.calls.map(([params]) => params).filter((params) => params.pageSize === 10);
const lastQuery = () => queries().at(-1);

beforeEach(() => {
  jest.useFakeTimers();
  router.push.mockClear();
  router.replace.mockClear();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("abertura (cenário 1.1)", () => {
  it("mostra título, busca, Filtros, total, ordem, um card por usuário e a barra fixa", async () => {
    await open({
      list: serve([
        userOf(1, { name: "Marina Souza" }),
        userOf(2, { name: undefined, email: "joao.novo@exemplo.com", status: "invited" }),
      ]),
    });

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Usuários",
        "Veja, busque e gerencie os usuários da rede.",
        "Filtros",
        "2 usuários",
        "Ordenar: Nome",
        "MS",
        "Marina Souza",
        "Recepcionista · Recepção",
        "Ativo",
        "Hotel Batel",
        // Sem nome, o e-mail no lugar (FR-025).
        "JO",
        "joao.novo@exemplo.com",
        "Convite pendente",
        "Mostrando 2 de 2 usuários",
        "Convidar colaborador",
      ]),
    );
    expect(queries()).toEqual([
      { page: 1, pageSize: 10, search: "", filters: {}, sortBy: "name", sortOrder: "asc" },
    ]);

    await press("Convidar colaborador");
    expect(router.push).toHaveBeenCalledWith("/users/invite");
  });

  it("abre o detalhe pelo card", async () => {
    await open();
    await act(async () => renderer.root.findAllByType(UserCard)[2].props.onPress());

    expect(router.push).toHaveBeenCalledWith("/users/u3");
  });

  it("sem a permissão de convite, não mostra as ações de convite", async () => {
    await open({ permissions: [READ] });

    expect(cards()).toHaveLength(10);
    expect(texts()).not.toContain("Convidar colaborador");
    expect(texts()).not.toContain("Convites pendentes");
  });
});

describe("\"Mostrar mais\" (cenário 1.2)", () => {
  it("acrescenta os próximos 10 e atualiza a contagem até o fim", async () => {
    await open();
    expect(cards()).toHaveLength(10);
    expect(texts()).toContain("Mostrando 10 de 25 usuários");

    await press("Mostrar mais 10");
    expect(cards()).toHaveLength(20);
    expect(texts()).toContain("Mostrando 20 de 25 usuários");

    await press("Mostrar mais 5");
    expect(cards()).toEqual(PEOPLE.map((user) => user.id));
    expect(texts().some((text) => text.startsWith("Mostrar mais"))).toBe(false);
    expect(queries().map((query) => query.page)).toEqual([1, 2, 3]);
  });

  it("enquanto carrega, o botão mostra \"Carregando…\" sem toque, e os cards ficam", async () => {
    await open();
    listUsers.mockImplementation(() => new Promise(() => {}));
    await press("Mostrar mais 10");

    expect(cards()).toHaveLength(10);
    const button = renderer.root.findAll(
      (node) => typeof node.type === "string" && node.props.accessibilityLabel === "Carregando…",
    )[0];
    expect(button.props.accessibilityState).toEqual({ busy: true, disabled: true });
  });

  it("a falha mantém os cards e repete só aquela página (USR 15.14)", async () => {
    await open();
    listUsers.mockRejectedValueOnce(new Error("indisponível"));
    await press("Mostrar mais 10");

    expect(cards()).toHaveLength(10);
    expect(texts()).toEqual(
      expect.arrayContaining(["Não foi possível carregar mais itens.", "Mostrar mais 10"]),
    );

    await press("Tentar novamente");
    expect(cards()).toHaveLength(20);
    expect(texts()).not.toContain("Não foi possível carregar mais itens.");
    expect(queries().map((query) => query.page)).toEqual([1, 2, 2]);
  });

  it("ao voltar à tela, recarrega as páginas abertas sem tirar a lista", async () => {
    await open();
    await press("Mostrar mais 10");
    listUsers.mockClear().mockImplementation(serve(PEOPLE.slice(1)));

    act(() => mockRefocus.forEach((refocus) => refocus()));
    expect(cards()).toHaveLength(20);
    await flush();

    expect(queries().map((query) => query.page)).toEqual([1, 2]);
    expect(cards()[0]).toBe("u2");
    expect(cards()).toHaveLength(20);
    expect(texts()).toContain("24 usuários");
  });
});

describe("filtros (cenários 1.3, 1.4 e 1.5)", () => {
  const select = (label) =>
    renderer.root.findAllByType(InlineSelect).find((node) => node.props.label === label);
  const dates = () => renderer.root.findAllByType(TextInput).slice(1);

  beforeEach(() => {
    jest.spyOn(usersService, "getUserFilterOptions").mockResolvedValue({
      properties: [property],
      sectors: [{ id: "sector-1", name: "Recepção" }],
      jobTitles: [{ id: "job-title-1", name: "Recepcionista" }],
    });
  });

  it("aplica os filtros juntos, mostra os chips e retira um por vez", async () => {
    // O período do ano atual sai sem o ano no chip.
    const currentYear = jest.spyOn(Date.prototype, "getFullYear").mockReturnValue(2026);
    await open();
    await press("Filtros");
    expect(listUsers).toHaveBeenLastCalledWith(
      { page: 1, pageSize: 1, search: "", filters: {} },
      expect.anything(),
    );

    await press("Convite pendente");
    await act(async () => select("Propriedade").props.onChange("property-1"));
    await act(async () => dates()[0].props.onChangeText("01112026"));
    await act(async () => dates()[1].props.onChangeText("30112026"));
    // A lista só muda ao aplicar.
    expect(queries()).toHaveLength(1);
    await flush();
    await press("Ver 25 usuários");

    expect(lastQuery()).toMatchObject({
      page: 1,
      filters: {
        status: "pendingInvitation",
        propertyId: "property-1",
        createdFrom: "2026-11-01",
        createdTo: "2026-11-30",
      },
    });
    expect(texts()).not.toContain("Filtrar usuários");
    expect(texts()).toEqual(
      expect.arrayContaining(["Filtros (3)", "Convite pendente", "01/11 a 30/11"]),
    );

    await press("Retirar 01/11 a 30/11");
    expect(lastQuery().filters).toEqual({ status: "pendingInvitation", propertyId: "property-1" });
    expect(texts()).toContain("Filtros (2)");
    currentYear.mockRestore();

    await press("Limpar filtros");
    expect(lastQuery().filters).toEqual({});
    expect(texts()).toContain("Filtros");
  });

  it("pede as opções de novo ao reabrir o painel quando elas falharam (USR 19.03)", async () => {
    usersService.getUserFilterOptions.mockRejectedValueOnce(
      Object.assign(new Error("indisponível"), { status: 503, code: "SERVICE_UNAVAILABLE" }),
    );
    await open();
    await press("Filtros");
    expect(usersService.getUserFilterOptions).toHaveBeenCalledTimes(1);
    expect(texts()).toContain(
      "Não foi possível carregar propriedades, setores e cargos. Os filtros de situação e data continuam funcionando.",
    );

    await press("Filtros");
    expect(usersService.getUserFilterOptions).toHaveBeenCalledTimes(2);
    expect(select("Setor").props.options).toContainEqual(
      expect.objectContaining({ label: "Recepção" }),
    );

    // Com tudo respondido, reabrir não pede de novo.
    await press("Filtros");
    expect(usersService.getUserFilterOptions).toHaveBeenCalledTimes(2);
  });

  it("com o período invertido, mostra o erro e não filtra", async () => {
    await open();
    await press("Filtros");
    await act(async () => dates()[0].props.onChangeText("20112026"));
    await act(async () => dates()[1].props.onChangeText("12112026"));
    await flush();
    await press("Ver 25 usuários");

    expect(texts()).toEqual(
      expect.arrayContaining(["Filtrar usuários", "A data inicial não pode ser depois da final"]),
    );
    expect(queries()).toHaveLength(1);
  });

  it("\"Inativo\" traz só os inativos, com o nome e a situação", async () => {
    await open();
    await press("Filtros");
    await press("Inativo");
    listUsers.mockImplementation(
      serve([userOf(1, { name: "João Pereira", status: "inactive", officialLink: undefined })]),
    );
    await press("Ver 25 usuários");

    expect(lastQuery().filters).toEqual({ status: "inactive" });
    expect(renderer.root.findByType(UserCard).findAllByType(Text).map(textOf)).toEqual([
      "JP",
      "João Pereira",
      "Inativo",
    ]);
    expect(texts()).toContain("1 usuário");
  });
});

describe("ordem", () => {
  it("a seta aponta para cima na ordem crescente e para baixo na decrescente (AJUSTE-034)", async () => {
    const arrows = () =>
      renderer.root
        .findAllByType(Icon)
        .map((node) => node.props.name)
        .filter((name) => /^(chevron-(up|down)|sort-|arrow-)/.test(name));
    await open();
    expect(arrows()).toEqual(["arrow-up"]);

    await press("Ordem: Nome, de A a Z");
    expect(arrows()).toEqual(["arrow-down"]);

    await press("Ordenar por nome");
    expect(arrows()).toEqual(["arrow-down"]);

    await press("Ordem: Data, mais recentes primeiro");
    expect(arrows()).toEqual(["arrow-up"]);
  });

  it("troca o critério e a direção, sempre da primeira página", async () => {
    await open();
    await press("Mostrar mais 10");

    await press("Ordem: Nome, de A a Z");
    expect(lastQuery()).toMatchObject({ page: 1, sortBy: "name", sortOrder: "desc" });
    expect(cards()).toHaveLength(10);

    await press("Ordenar por nome");
    expect(lastQuery()).toMatchObject({ page: 1, sortBy: "createdAt", sortOrder: "desc" });
    expect(texts()).toContain("Ordenar: Data");
  });
});

describe("estados (cenário 1.7)", () => {
  const PERMISSION_CODE = /users\.|permiss/i;

  it("carregando: esqueleto, com a busca e o convite à vista", async () => {
    await open({ list: () => new Promise(() => {}) });

    expect(texts()).toEqual(
      expect.arrayContaining(["Carregando usuários…", "Filtros", "Convidar colaborador"]),
    );
    expect(searchInput()).toBeTruthy();
    expect(cards()).toEqual([]);
  });

  it("vazio: convida a partir do bloco; sem a permissão, só a mensagem", async () => {
    await open({ list: serve([]) });
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum usuário cadastrado ainda",
        "Convide o primeiro colaborador para começar.",
      ]),
    );
    // No bloco e na barra fixa.
    expect(texts().filter((text) => text === "Convidar colaborador")).toHaveLength(2);
    act(() => renderer.unmount());

    await open({ list: serve([]), permissions: [READ] });
    expect(texts()).toContain("Nenhum usuário cadastrado ainda");
    expect(texts()).not.toContain("Convidar colaborador");
  });

  it("nenhum resultado: \"Limpar busca\" volta à lista inteira", async () => {
    await open({
      list: async (params) => serve(params.search ? [] : PEOPLE)(params),
    });
    await type("Henrique");
    await flush();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum usuário encontrado",
        'Não encontramos usuários com "Henrique" nesses filtros.',
      ]),
    );

    await press("Limpar busca");
    expect(searchInput().props.value).toBe("");
    expect(cards()).toHaveLength(10);
  });

  it.each([
    [
      "a falha do sistema",
      { status: 503, code: "SERVICE_UNAVAILABLE" },
      "Não foi possível carregar os usuários",
      "Confira sua internet e tente novamente.",
    ],
    [
      "a falta de conexão",
      { status: 0, code: "NETWORK_ERROR" },
      "Sem internet",
      "Não foi possível carregar os usuários. Confira sua internet.",
    ],
  ])("%s mostra a mensagem e \"Tentar novamente\"", async (_name, error, title, description) => {
    await open({ list: async () => Promise.reject(Object.assign(new Error("x"), error)) });
    expect(texts()).toEqual(expect.arrayContaining([title, description, "Filtros"]));

    listUsers.mockImplementation(serve(PEOPLE));
    await press("Tentar novamente");
    expect(cards()).toHaveLength(10);
    expect(texts()).not.toContain(title);
  });

  it.each([
    ["sem a permissão", { permissions: [INVITE] }],
    [
      "com a recusa do servidor",
      {
        list: async () =>
          Promise.reject(Object.assign(new Error("x"), { status: 403, code: "FORBIDDEN" })),
      },
    ],
  ])("%s, só o título e o bloco, sem o nome da permissão", async (_name, options) => {
    await open(options);

    expect(texts()).toEqual([
      "Usuários",
      "Veja, busque e gerencie os usuários da rede.",
      "Você não tem acesso a esta área",
      "Peça acesso a um administrador para ver os usuários.",
      "Voltar ao início",
    ]);
    expect(texts().some((text) => PERMISSION_CODE.test(text))).toBe(false);

    await press("Voltar ao início");
    expect(router.replace).toHaveBeenCalledWith("/home");
  });
});

describe("respostas fora de ordem", () => {
  /** Guarda as respostas para o teste entregá-las na ordem que quiser. */
  function deferList() {
    const pending = [];
    listUsers.mockImplementation(
      (params) => new Promise((resolve) => pending.push({ params, resolve })),
    );
    const answer = (index, user) =>
      act(async () =>
        pending[index].resolve(await serve([user])({ page: 1, pageSize: 10 })),
      );
    return { pending, answer };
  }

  it("descarta a da busca anterior", async () => {
    await open();
    const { pending, answer } = deferList();

    await type("ana");
    await flush();
    await type("bia");
    await flush();
    expect(pending.map(({ params }) => params.search)).toEqual(["ana", "bia"]);

    await answer(1, userOf(2));
    await answer(0, userOf(1));
    expect(cards()).toEqual(["u2"]);
  });

  it("descarta a da ordem e a da página pedidas antes da troca", async () => {
    await open();
    const { pending, answer } = deferList();

    await press("Mostrar mais 10");
    await press("Ordem: Nome, de A a Z");
    expect(pending.map(({ params }) => [params.page, params.sortOrder])).toEqual([
      [2, "asc"],
      [1, "desc"],
    ]);

    await answer(0, userOf(99));
    expect(cards()).toEqual([]);
    await answer(1, userOf(2));
    expect(cards()).toEqual(["u2"]);
  });

  it("descarta a do filtro anterior", async () => {
    await open();
    const { pending, answer } = deferList();

    await press("Filtros");
    await press("Ativo");
    await press("Ver usuários");
    await press("Retirar Ativo");
    const [filtered, unfiltered] = pending
      .map(({ params }, index) => [params, index])
      .filter(([params]) => params.pageSize === 10)
      .map(([, index]) => index);

    await answer(unfiltered, userOf(2));
    await answer(filtered, userOf(1));
    expect(cards()).toEqual(["u2"]);
  });
});

// Cenário 1.8 e DEC-105 q2 e q3.
describe("busca e convites pendentes", () => {
  it("com a permissão de dados pessoais, busca por nome ou e-mail", async () => {
    await open();
    expect(searchInput().props.placeholder).toBe("Buscar por nome ou e-mail");

    await type(" marina ");
    expect(queries()).toHaveLength(1);
    await flush();
    expect(lastQuery()).toMatchObject({ page: 1, search: "marina" });
  });

  it("sem ela, oferece só o nome, e o e-mail não encontra ninguém", async () => {
    mockSession.user = { id: "user-quem-consulta", roles: ["manager"] };
    await open({ permissions: [READ] });
    listUsers.mockRestore();
    expect(searchInput().props.placeholder).toBe("Buscar por nome");

    await type("carlos.menezes@");
    await flush();
    expect(texts()).toContain("Nenhum usuário encontrado");

    await type("carlos menezes");
    await flush();
    expect(texts()).toContain("Carlos Menezes");
    mockSession.user = { id: "user-quem-consulta", roles: ["admin"] };
  });

  it("\"Convites pendentes\" abre a lista de convites de quem pode convidar", async () => {
    await open();
    await press("Convites pendentes");

    expect(router.push).toHaveBeenCalledWith("/users/invitations");
  });
});
