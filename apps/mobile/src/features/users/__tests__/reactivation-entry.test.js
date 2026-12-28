// Pontos de entrada da reativação sobre o mock de cliente (SPEC-016, cenários
// 3.1 a 3.3; USR 15.30 e 15.38).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    Stack: { Screen: () => null },
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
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
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const { router } = require("expo-router");
const InvitationForm = require("@/features/users/components/InvitationForm").default;
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const InviteUserScreen = require("../../../app/users/invite").default;
const UserDetailsScreen = require("../../../app/users/[id]/index").default;

const { PERMISSIONS } = permissionsService;
const ADMIN = { roles: ["admin"], userId: "admin" };
const FABIO_EMAIL = "fabio.siqueira@redeandrade.com.br";
const GIL_EMAIL = "gil.moraes@redeandrade.com.br";
const REACTIVATE = "Reativar usuário";
const NOTICE = "Este e-mail pertence a um usuário inativo.";

let renderer;

async function render(screen) {
  await act(async () => {
    renderer = create(React.createElement(screen));
  });
  await act(async () => {});
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

const buttons = (label) =>
  renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.accessibilityRole === "button" &&
      (node.props.accessibilityLabel === label ||
        node.findAllByType(Text).some((text) => text.props.children === label)),
  );
const hasReactivate = () => buttons(REACTIVATE).length > 0;

async function press(label) {
  await act(async () => {
    await buttons(label)[0].props.onPress();
  });
  await act(async () => {});
}

async function findId(search, status) {
  const { items } = await usersService.listUsers({ search, filters: { status } }, ADMIN);
  return items[0].id;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  resetUsersMock();
});

describe("convite para o e-mail de um usuário inativo (cenário 3.1, USR 15.30)", () => {
  const form = () => renderer.root.findByType(InvitationForm).props;

  /**
   * Abre o convite como `role`, que também pode convidar: as pessoas da tabela
   * de casos não têm essa permissão. A busca continua sendo a do mock.
   */
  async function renderInvite(role) {
    const options = await usersService.getInvitationOptions(ADMIN);
    const grants = await permissionsService.getUserGrants({ roles: [role] });
    jest.spyOn(usersService, "getInvitationOptions").mockResolvedValue(options);
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([...grants, { code: PERMISSIONS.USERS_INVITATIONS_CREATE }]);
    jest
      .spyOn(usersService, "inviteUser")
      .mockImplementation((input) => inviteAsAdmin(input));
    mockSession.user = { id: role, roles: [role] };
    await render(InviteUserScreen);

    const [property] = options.properties;
    const [sector] = property.sectors;
    const now = new Date();
    const today = [now.getDate(), now.getMonth() + 1, now.getFullYear()]
      .map((part) => String(part).padStart(2, "0"))
      .join("/");
    await change("propertyId", property.id);
    await change("sectorId", sector.id);
    await change("jobTitleId", sector.jobTitles[0].id);
    await change("admissionDate", today);
  }

  const { inviteUser } = usersService;
  const inviteAsAdmin = (input) => inviteUser(input, ADMIN);

  async function change(field, value) {
    await act(async () => form().onChange(field, value));
  }

  async function invite(email) {
    await change("email", email);
    await press("Enviar convite");
  }

  /** Busca que só responde quando o teste mandar, com o resultado do mock. */
  function holdLookup() {
    const { listUsers } = usersService;
    const held = {};
    jest.spyOn(usersService, "listUsers").mockImplementationOnce(async (...args) => {
      const result = await listUsers(...args);
      await new Promise((resolve) => {
        held.resolve = resolve;
      });
      return result;
    });
    return held;
  }

  it("`reativador-completo`: o botão aparece depois da busca e abre o detalhe", async () => {
    const fabioId = await findId("Fábio Siqueira", "inactive");
    await renderInvite("reativador-completo");
    const held = holdLookup();
    await invite("Fabio.Siqueira@RedeAndrade.com.br");

    // Durante a busca, só o aviso, com a tela livre.
    expect(texts()).toContain(NOTICE);
    expect(texts()).toContain(
      "Para devolver o acesso, reative o usuário em vez de convidar de novo.",
    );
    expect(hasReactivate()).toBe(false);
    expect(form().disabled).toBe(false);

    await act(async () => held.resolve());
    expect(hasReactivate()).toBe(true);
    await press(REACTIVATE);
    expect(router.push).toHaveBeenCalledWith(`/users/${fabioId}`);
  });

  it.each(["reativador", "leitor"])("`%s` vê só o aviso", async (role) => {
    await renderInvite(role);
    await invite(FABIO_EMAIL);

    expect(texts()).toContain(NOTICE);
    expect(hasReactivate()).toBe(false);
  });

  it("com a falha da busca, só o aviso", async () => {
    await renderInvite("reativador-completo");
    jest.spyOn(usersService, "listUsers").mockRejectedValue(new Error("indisponível"));
    await invite(FABIO_EMAIL);

    expect(texts()).toContain(NOTICE);
    expect(hasReactivate()).toBe(false);
  });

  it("a busca de um e-mail não põe o botão no aviso de outro", async () => {
    const gilId = await findId("Gil Moraes", "inactive");
    await renderInvite("reativador-completo");
    const first = holdLookup();
    await invite(FABIO_EMAIL);
    const second = holdLookup();
    await invite(GIL_EMAIL);

    await act(async () => first.resolve());
    expect(texts()).toContain(NOTICE);
    expect(hasReactivate()).toBe(false);

    await act(async () => second.resolve());
    await press(REACTIVATE);
    expect(router.push).toHaveBeenCalledTimes(1);
    expect(router.push).toHaveBeenCalledWith(`/users/${gilId}`);
  });

  it("outra recusa do e-mail não procura ninguém", async () => {
    await renderInvite("reativador-completo");
    const listUsers = jest.spyOn(usersService, "listUsers");
    await invite("carlos.menezes@redeandrade.com.br");

    expect(texts()).toContain("Este e-mail já tem uma conta no SURA.");
    expect(listUsers).not.toHaveBeenCalled();
    expect(hasReactivate()).toBe(false);
  });
});

describe("detalhe do usuário (USR 15.38)", () => {
  async function renderDetails(id, role) {
    mockSession.user = { id: role, roles: [role] };
    mockSession.params = { id };
    await render(UserDetailsScreen);
  }

  it("cenário 3.2: no inativo, `reativador` vê \"Reativar usuário\" no fim, que abre o formulário", async () => {
    const id = await findId("Fábio Siqueira", "inactive");
    await renderDetails(id, "reativador");

    expect(texts().slice(-3)).toEqual([
      REACTIVATE,
      "O usuário volta a ter acesso e recebe por e-mail uma senha temporária. Ele não volta para o lugar nem para as responsabilidades de antes.",
      REACTIVATE,
    ]);
    await press(REACTIVATE);
    expect(router.push).toHaveBeenCalledWith(`/users/${id}/reactivate`);
  });

  it("cenário 1.5: reativado sem o autocadastro concluído aparece com o cadastro pendente", async () => {
    const id = await findId("debora.campos@gmail.com", "registration_pending");
    const { officialLink } = await usersService.getUser(id, ADMIN);
    await usersService.inactivateUser(id, { reason: "Desligamento" }, ADMIN);
    await usersService.reactivateUser(
      id,
      {
        officialLink: {
          propertyId: officialLink.property.id,
          sectorId: officialLink.sector.id,
          jobTitleId: officialLink.jobTitle.id,
        },
      },
      "k1",
      ADMIN,
    );
    await renderDetails(id, "admin");

    expect(texts()).toEqual(
      expect.arrayContaining(["debora.campos@gmail.com", "Cadastro pendente"]),
    );
    expect(texts()).not.toContain(REACTIVATE);
  });

  it("cenário 3.2: no inativo, `leitor` não vê a ação", async () => {
    await renderDetails(await findId("Fábio Siqueira", "inactive"), "leitor");

    expect(texts()).toContain("Usuário inativo");
    expect(texts()).not.toContain(REACTIVATE);
  });

  it("cenários 3.2 e 3.3: no ativo, nunca há \"Reativar usuário\" nem \"Editar\"; \"Transferir\" e \"Inativar\" continuam", async () => {
    await renderDetails(await findId("Adriana Almeida", "active"), "admin");

    expect(texts()).not.toContain(REACTIVATE);
    expect(texts().filter((text) => /editar/i.test(text))).toEqual([]);
    expect(texts()).toEqual(expect.arrayContaining(["Transferir usuário", "Inativar usuário"]));
  });

  it("cenário 3.3: no inativo, não há \"Editar\", \"Transferir\" nem \"Inativar\"", async () => {
    await renderDetails(await findId("Fábio Siqueira", "inactive"), "admin");

    expect(texts()).toContain(REACTIVATE);
    expect(texts().filter((text) => /editar|transferir|inativar/i.test(text))).toEqual([]);
  });
});
