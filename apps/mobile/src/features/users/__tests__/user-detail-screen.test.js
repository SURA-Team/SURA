// Detalhe do usuário sobre o mock de cliente (SPEC-015, cenários 3.1 a 3.7; USR
// 15.36 a 15.43).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null, params: {}, focus: null };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => {
      mockSession.focus = effect;
      useEffect(effect, [effect]);
    },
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
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const { router } = require("expo-router");
const UserDetails = require("@/features/users/components/UserDetails").default;
const { UserDetailSkeleton } = require("@/features/users/components/UserDetailStates");
const { formatPhone } = require("@/features/users/user-presentation");
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const UserDetailsScreen = require("../../../app/users/[id]/index").default;

const { PERMISSIONS } = permissionsService;
const ADMIN = { roles: ["admin"], userId: "user-quem-consulta" };
const INACTIVATE_EFFECT =
  "O acesso é bloqueado e o usuário sai das listas. O histórico é mantido e dá para reativar depois.";

let renderer;

/** Usuário do mock pelo nome, com os dados completos. */
async function findUser(search, status) {
  const { items } = await usersService.listUsers({ page: 1, search, filters: { status } }, ADMIN);
  return usersService.getUser(items[0].id, ADMIN);
}

async function render(id, { roles = ["admin"], userId = "user-quem-consulta" } = {}) {
  mockSession.user = { id: userId, roles };
  mockSession.params = { id };
  await act(async () => {
    renderer = create(React.createElement(UserDetailsScreen));
  });
  await act(async () => {});
}

/** `41999998888` → `(41) *****-8888` (ADR-055). */
const maskedMobile = (phone) => `(${phone.slice(0, 2)}) *****-${phone.slice(-4)}`;

function renderDetails(props) {
  act(() => {
    renderer = create(React.createElement(UserDetails, props));
  });
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

/** O valor da linha de "Dados do usuário", que vem logo depois do rótulo. */
function valueOf(label) {
  const all = texts();
  return all.includes(label) ? all[all.indexOf(label) + 1] : undefined;
}

/** O elemento tocável, pelo rótulo lido ou pelo texto. */
const pressables = (label) =>
  renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.accessibilityRole === "button" &&
      (node.props.accessibilityLabel === label ||
        node.findAllByType(Text).some((text) => text.props.children === label)),
  );

async function press(label) {
  await act(async () => {
    await pressables(label)[0].props.onPress();
  });
  await act(async () => {});
}

const failWith = (code, status) =>
  jest
    .spyOn(usersService, "getUser")
    .mockRejectedValueOnce(Object.assign(new Error(code), { code, status }));

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  resetUsersMock();
});

describe("usuário ativo (cenário 3.1, FR-013)", () => {
  it("mostra o resumo, os três grupos e \"Inativar usuário\" no fim", async () => {
    const user = await findUser("Adriana Almeida");
    await render(user.id);

    expect(texts()).toEqual([
      "Voltar",
      "Detalhes do usuário",
      "Veja os dados deste usuário.",
      "AA",
      "Adriana Almeida",
      "Ativo",
      "Assistente de RH",
      "Dados do usuário",
      "Contato, onde trabalha e dados pessoais.",
      "Onde trabalha",
      "Propriedade",
      user.officialLink.property.name,
      "Gestor",
      user.manager.name,
      "Setor",
      "Recursos Humanos",
      "Contato",
      "E-mail",
      "adriana.almeida@redeandrade.com.br",
      "Telefone",
      "(41) 99999-8888",
      "Dados pessoais",
      "CPF",
      "111.444.777-35",
      "Endereço",
      `${user.address.street}, ${user.address.number} — ${user.address.city}/${user.address.state}`,
      "Transferir usuário",
      "Mudar propriedade, setor ou cargo.",
      "Inativar usuário",
      INACTIVATE_EFFECT,
      "Inativar",
    ]);

    await press("Inativar");
    expect(router.push).toHaveBeenCalledWith(`/users/${user.id}/inactivate`);
  });

  it("sem gestor, a linha não aparece", async () => {
    const user = await findUser("Adriana Almeida");
    delete user.manager;
    jest.spyOn(usersService, "getUser").mockResolvedValue(user);
    await render(user.id);

    expect(texts()).toContain("Onde trabalha");
    expect(texts()).not.toContain("Gestor");
  });

  it("ao voltar da inativação, mostra o usuário inativo", async () => {
    const user = await findUser("Adriana Almeida");
    await render(user.id);
    await usersService.inactivateUser(user.id, { reason: "Fim do contrato." }, ADMIN);
    await act(async () => void mockSession.focus());

    expect(texts()).toContain("Usuário inativo");
    expect(valueOf("Motivo")).toBe("Fim do contrato.");
    expect(pressables("Inativar")).toHaveLength(0);
  });
});

describe("dados mascarados (cenários 3.2 e 3.7; FR-015 e FR-026)", () => {
  it("sem a permissão, mostra os valores como vieram, sem o endereço", async () => {
    const { id } = await findUser("Adriana Almeida");
    await render(id, { roles: ["manager"] });

    expect(valueOf("CPF")).toBe("***.444.777-**");
    expect(valueOf("E-mail")).toBe("a***@redeandrade.com.br");
    expect(valueOf("Telefone")).toBe("(41) *****-8888");
    expect(texts()).toContain("Onde trabalha e parte do contato e do CPF.");
    expect(texts()).not.toContain("Endereço");
  });

  it("no telefone fixo, também mostra o valor como veio", async () => {
    const { id } = await findUser("Bruno Tavares");
    await render(id, { roles: ["manager"] });

    expect(valueOf("Telefone")).toBe("(41) ****-4444");
  });

  it("a própria pessoa, sem a permissão, vê tudo", async () => {
    const { id } = await findUser("Adriana Almeida");
    await render(id, { roles: ["manager"], userId: id });

    expect(valueOf("CPF")).toBe("111.444.777-35");
    expect(valueOf("E-mail")).toBe("adriana.almeida@redeandrade.com.br");
    expect(valueOf("Telefone")).toBe("(41) 99999-8888");
    expect(texts()).toContain("Endereço");
    expect(texts()).toContain("Contato, onde trabalha e dados pessoais.");
  });
});

describe("usuário inativo (cenário 3.3; FR-016 e FR-022)", () => {
  it.each([
    ["admin", "bruno.mendes@redeandrade.com.br", (user) => formatPhone(user.phone)],
    ["manager", "b***@redeandrade.com.br", (user) => maskedMobile(user.phone)],
  ])(
    "para `%s`, mostra o aviso, o contato e o motivo, sem vínculo, CPF, endereço nem ações",
    async (role, email, phoneOf) => {
      const user = await findUser("Bruno Mendes", "inactive");
      await render(user.id, { roles: [role] });

      expect(texts()).toEqual([
        "Voltar",
        "Detalhes do usuário",
        "Veja os dados deste usuário.",
        "Usuário inativo",
        "O acesso deste usuário está bloqueado. Alguns dados ficam escondidos.",
        "BM",
        "Bruno Mendes",
        "Inativo",
        "Dados do usuário",
        "Contato e motivo da inativação.",
        "Contato",
        "E-mail",
        email,
        "Telefone",
        phoneOf(user),
        "Inativação",
        "Motivo",
        "Pedido de desligamento do colaborador.",
      ]);
    },
  );

  it("sem motivo na resposta, o grupo da inativação não aparece", async () => {
    const user = await findUser("Bruno Mendes", "inactive");
    delete user.inactivationReason;
    renderDetails({ user });

    expect(texts()).toContain("Contato");
    expect(texts()).not.toContain("Inativação");
  });

  it("\"Reativar usuário\" só aparece com `onReactivate` e no usuário inativo", async () => {
    const inactive = await findUser("Bruno Mendes", "inactive");
    const active = await findUser("Adriana Almeida");
    const onReactivate = jest.fn();

    renderDetails({ user: inactive, onReactivate });
    await press("Reativar usuário");
    expect(onReactivate).toHaveBeenCalledTimes(1);
    act(() => renderer.unmount());

    renderDetails({ user: active, onReactivate });
    expect(texts()).not.toContain("Reativar usuário");
  });
});

describe("não encontrado ou sem acesso (cenário 3.4)", () => {
  it.each([
    ["USER_NOT_FOUND", 404],
    ["FORBIDDEN", 403],
  ])("%s mostra a mesma tela, com a volta para a lista", async (code, status) => {
    failWith(code, status);
    await render("user-1");

    expect(texts()).toEqual([
      "Voltar",
      "Detalhes do usuário",
      "Veja os dados deste usuário.",
      "Usuário não encontrado",
      "Este usuário não existe ou você não tem acesso a ele.",
      "Voltar para usuários",
    ]);

    await press("Voltar para usuários");
    expect(router.replace).toHaveBeenCalledWith("/users");
  });
});

describe("carregamento e falha (cenário 3.5, FR-017)", () => {
  it("enquanto carrega, mostra os blocos em esqueleto", async () => {
    jest.spyOn(usersService, "getUser").mockReturnValue(new Promise(() => {}));
    await render("user-1");

    expect(renderer.root.findAllByType(UserDetailSkeleton)).toHaveLength(1);
    expect(texts()).toContain("Carregando o usuário…");
  });

  it.each([
    [
      "SERVICE_UNAVAILABLE",
      503,
      "Não foi possível carregar o usuário",
      "Confira sua internet e tente novamente.",
    ],
    [
      "NETWORK_ERROR",
      0,
      "Sem internet",
      "Não foi possível carregar o usuário. Confira sua internet.",
    ],
  ])("%s: mostra a mensagem, e \"Tentar novamente\" carrega", async (code, status, title, description) => {
    failWith(code, status);
    await render("user-1");

    expect(texts()).toContain(title);
    expect(texts()).toContain(description);

    await press("Tentar novamente");
    expect(texts()).not.toContain(title);
    expect(texts()).toContain("Marina Souza");
  });

  it("a falha das permissões é erro com nova tentativa, e não falta de acesso", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(Object.assign(new Error("Fora do ar."), { status: 503 }));
    await render("user-1");
    expect(pressables("Tentar novamente").length).toBeGreaterThan(0);
    expect(pressables("Inativar")).toHaveLength(0);

    await press("Tentar novamente");
    expect(texts()).toContain("Marina Souza");
    expect(pressables("Inativar").length).toBeGreaterThan(0);
  });
});

describe("ações (cenário 3.6, FR-014)", () => {
  const allGrants = [
    { code: PERMISSIONS.USERS_READ },
    { code: PERMISSIONS.ROLES_READ },
    { code: PERMISSIONS.USERS_TRANSFER },
    { code: PERMISSIONS.USERS_INACTIVATE },
  ];
  const grant = (grants) =>
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue(grants);

  it("nunca oferece a edição, e \"Transferir usuário\" abre a transferência", async () => {
    const { id } = await findUser("Adriana Almeida");
    grant(allGrants);
    await render(id);

    expect(texts().filter((text) => /editar/i.test(text))).toEqual([]);
    await press("Transferir usuário");
    expect(router.push).toHaveBeenCalledWith(`/users/${id}/transfer`);
  });

  it("só com a consulta, não mostra nenhuma ação (USR 15.39)", async () => {
    const { id } = await findUser("Adriana Almeida");
    grant([{ code: PERMISSIONS.USERS_READ }]);
    await render(id);

    expect(texts()).toContain("Dados do usuário");
    expect(texts()).not.toContain("Transferir usuário");
    expect(texts()).not.toContain("Inativar usuário");
  });

  it("no bloqueado, só transfere; no convidado, nenhuma das duas", async () => {
    const blocked = await findUser("Elisa Duarte");
    const invited = await findUser("helena.martins");
    grant(allGrants);

    await render(blocked.id);
    expect(texts()).toContain("Transferir usuário");
    expect(texts()).not.toContain("Inativar usuário");
    act(() => renderer.unmount());

    await render(invited.id);
    expect(texts()).toContain("helena.martins@gmail.com");
    expect(texts()).not.toContain("Transferir usuário");
    expect(texts()).not.toContain("Inativar usuário");
  });

  it("com escopo, só transfere quem está na própria propriedade", async () => {
    const own = await findUser("Adriana Almeida");
    const other = await findUser("Elisa Duarte");
    grant([
      { code: PERMISSIONS.USERS_READ },
      { code: PERMISSIONS.ROLES_READ },
      { code: PERMISSIONS.USERS_TRANSFER, scope: "property" },
    ]);
    jest
      .spyOn(usersService, "getMyProfile")
      .mockResolvedValue({ id: "user-quem-consulta", officialLink: own.officialLink });

    await render(own.id);
    expect(texts()).toContain("Transferir usuário");
    act(() => renderer.unmount());

    await render(other.id);
    expect(texts()).not.toContain("Transferir usuário");
  });
});
