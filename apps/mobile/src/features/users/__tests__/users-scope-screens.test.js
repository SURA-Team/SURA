// Usuários com permissões restritas por escopo e com falha das permissões
// (SPEC-020, US3 cenários 2, 3 e 5; FR-022): a falha é erro com nova
// tentativa, e não "sem acesso"; "Transferir usuário" só aparece com o usuário
// no alcance do vínculo de quem transfere.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-quem-consulta", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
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
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const UsersScreen = require("../../../app/users/index").default;
const UserDetailsScreen = require("../../../app/users/[id]/index").default;

const { PERMISSIONS } = permissionsService;

let renderer;

async function render(Screen, params = {}) {
  mockSession.params = params;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await act(async () => {});
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function hasAction(label) {
  return (
    renderer.root.findAll(
      (node) =>
        (node.props.label === label && typeof node.props.onPress === "function") ||
        node.props.action?.label === label,
    ).length > 0
  );
}

/** Dois usuários ativos do mock, em propriedades diferentes. */
async function activeUsersInTwoProperties() {
  const { items } = await usersService.listUsers(
    { page: 1, filters: { status: "active" } },
    { roles: ["admin"], userId: "user-quem-consulta" },
  );
  const first = items.find((user) => user.officialLink?.property);
  const second = items.find(
    (user) =>
      user.officialLink?.property && user.officialLink.property.id !== first.officialLink.property.id,
  );

  return [first, second];
}

function ownLinkIn(user) {
  jest.spyOn(usersService, "getMyProfile").mockResolvedValue({
    id: "user-quem-consulta",
    officialLink: {
      property: user.officialLink.property,
      sector: user.officialLink.sector,
      jobTitle: user.officialLink.jobTitle,
    },
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  resetUsersMock();
});

describe("lista de usuários", () => {
  it("na falha das permissões, mostra o erro com \"Tentar novamente\", e não \"sem acesso\"", async () => {
    const grants = jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(new Error("indisponível"))
      .mockResolvedValueOnce([{ code: PERMISSIONS.USERS_READ }]);

    await render(UsersScreen);

    expect(texts()).toContain("Não foi possível carregar os usuários");
    expect(texts()).not.toContain("Você não tem acesso a esta área");

    const retry = renderer.root.findAll(
      (node) => node.props.action?.label === "Tentar novamente",
    )[0];
    await act(async () => {
      retry.props.action.onPress();
    });
    await act(async () => {});

    expect(grants).toHaveBeenCalledTimes(2);
    expect(texts()).not.toContain("Não foi possível carregar os usuários");
  });

  it("com escopo e sem conseguir ler o próprio vínculo, mostra o erro", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.USERS_READ, scope: "property" }]);
    jest.spyOn(usersService, "getMyProfile").mockRejectedValue(new Error("indisponível"));

    await render(UsersScreen);

    expect(texts()).toContain("Não foi possível carregar os usuários");
  });

  it("\"Convidar colaborador\" aparece com o convite só com escopo, sem alvo", async () => {
    const [own] = await activeUsersInTwoProperties();
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([
      { code: PERMISSIONS.USERS_READ },
      { code: PERMISSIONS.USERS_INVITATIONS_CREATE, scope: "property" },
    ]);
    ownLinkIn(own);

    await render(UsersScreen);

    expect(hasAction("Convidar colaborador")).toBe(true);
  });
});

describe("detalhe do usuário", () => {
  function grantScopedTransfer() {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([
      { code: PERMISSIONS.USERS_READ },
      { code: PERMISSIONS.ROLES_READ },
      { code: PERMISSIONS.USERS_TRANSFER, scope: "property" },
    ]);
  }

  it("\"Transferir usuário\" só aparece com o usuário na propriedade de quem transfere", async () => {
    const [own, other] = await activeUsersInTwoProperties();
    grantScopedTransfer();
    ownLinkIn(own);

    await render(UserDetailsScreen, { id: own.id });
    expect(hasAction("Transferir usuário")).toBe(true);
    act(() => renderer.unmount());

    await render(UserDetailsScreen, { id: other.id });
    expect(hasAction("Transferir usuário")).toBe(false);
  });

  it("sem escopo, \"Transferir usuário\" aparece em qualquer propriedade", async () => {
    const [, other] = await activeUsersInTwoProperties();
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([
      { code: PERMISSIONS.USERS_READ },
      { code: PERMISSIONS.ROLES_READ },
      { code: PERMISSIONS.USERS_TRANSFER },
    ]);

    await render(UserDetailsScreen, { id: other.id });

    expect(hasAction("Transferir usuário")).toBe(true);
  });
});

describe("lista de usuários aberta pela propriedade (SPEC-005, história 3, cenário 5)", () => {
  it("com `propertyId` na rota, já filtra pela propriedade e mostra o chip", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.USERS_READ }]);
    const list = jest.spyOn(usersService, "listUsers");
    const { properties } = await usersService.getUserFilterOptions();
    const property = properties[0];

    await render(UsersScreen, { propertyId: property.id });
    await act(async () => {});

    expect(list).toHaveBeenCalledWith(
      expect.objectContaining({ filters: { propertyId: property.id } }),
      expect.anything(),
    );
    expect(texts()).toContain(property.name);
  });
});

describe("lista de usuários aberta pelo cargo (SPEC-007, história 4, cenário 2)", () => {
  it("com `jobTitleId` na rota, já filtra pelo cargo e mostra o chip", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.USERS_READ }]);
    const list = jest.spyOn(usersService, "listUsers");
    const { jobTitles } = await usersService.getUserFilterOptions();
    const jobTitle = jobTitles[0];

    await render(UsersScreen, { jobTitleId: jobTitle.id });
    await act(async () => {});

    expect(list).toHaveBeenCalledWith(
      expect.objectContaining({ filters: { jobTitleId: jobTitle.id } }),
      expect.anything(),
    );
    // O chip mostra só o nome, como o da propriedade acima (SPEC-015).
    expect(texts()).toContain(jobTitle.name);
  });
});

describe("lista de usuários aberta pelo setor (SPEC-006, história 3, cenário 5)", () => {
  it("com `sectorId` na rota, já filtra pelo setor e mostra o chip", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.USERS_READ }]);
    const list = jest.spyOn(usersService, "listUsers");
    const { sectors } = await usersService.getUserFilterOptions();
    const sector = sectors[0];

    await render(UsersScreen, { sectorId: sector.id });
    await act(async () => {});

    expect(list).toHaveBeenCalledWith(
      expect.objectContaining({ filters: { sectorId: sector.id } }),
      expect.anything(),
    );
    // O chip mostra só o nome, como o da propriedade (SPEC-015).
    expect(texts()).toContain(sector.name);
  });
});
