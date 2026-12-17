// Nenhum texto de falta de permissão mostra o nome técnico da permissão
// (SPEC-015, T060; SC-005 e FR-024): o que a lista, o convite e a inativação
// mostram a quem não tem a permissão e a quem o servidor recusa com 403.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-quem-consulta", roles: ["admin"] } };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  const mockParams = { id: "user-1" };
  return {
    Stack: { Screen: () => null },
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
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
const { describeLockedFields, getInvitationErrorFeedback } = require("../invitation-form-model");
const { FORBIDDEN_DIALOG, getInactivationOutcome } = require("../user-inactivation");
const InactivateUserScreen = require("../../../app/users/[id]/inactivate").default;
const InviteUserScreen = require("../../../app/users/invite").default;
const UsersScreen = require("../../../app/users/index").default;

const TECHNICAL_NAME = /\b(users|structures)\./i;
// Uma recusa que cita a permissão, como a do mock de cliente.
const FORBIDDEN = Object.assign(new Error("Falta users.users.read."), {
  code: "FORBIDDEN",
  status: 403,
  details: { permission: "users.users.read" },
});

let renderer;

async function open(Screen) {
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  // A lista espera a pausa da digitação antes de consultar.
  await act(async () => new Promise((resolve) => setTimeout(resolve, 400)));
}

/** Tudo que a tela escreve ou entrega ao leitor de tela. */
function shownTexts() {
  return renderer.root
    .findAll(() => true)
    .flatMap(({ props }) => [props.children, props.accessibilityLabel, props.accessibilityHint])
    .flat()
    .filter((value) => typeof value === "string");
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

describe("modelos", () => {
  it.each([
    ["inativação sem a permissão", () => FORBIDDEN_DIALOG],
    ["inativação recusada, sem a permissão", () => getInactivationOutcome(FORBIDDEN, {})],
    [
      "inativação recusada, com a permissão",
      () => getInactivationOutcome(FORBIDDEN, {}, { canInactivate: true }),
    ],
    ["convite recusado", () => getInvitationErrorFeedback(FORBIDDEN)],
    ["convite com a propriedade travada", () => describeLockedFields({ propertyId: "p1" })],
    [
      "convite com a propriedade e o setor travados",
      () => describeLockedFields({ propertyId: "p1", sectorId: "s1" }),
    ],
  ])("%s", (_, read) => {
    expect(JSON.stringify(read())).not.toMatch(TECHNICAL_NAME);
  });
});

describe("telas", () => {
  it.each([
    ["lista", UsersScreen, "Você não tem acesso a esta área"],
    ["convite", InviteUserScreen, "Sem permissão para esta ação"],
    ["inativação", InactivateUserScreen, "Sem permissão para esta ação"],
  ])("%s sem a permissão", async (_, Screen, title) => {
    jest.spyOn(permissionsService, "getUserGrants").mockResolvedValue([]);
    await open(Screen);

    expect(shownTexts()).toContain(title);
    expect(shownTexts().filter((text) => TECHNICAL_NAME.test(text))).toEqual([]);
  });

  it("lista recusada pelo servidor", async () => {
    jest.spyOn(usersService, "listUsers").mockRejectedValue(FORBIDDEN);
    await open(UsersScreen);

    expect(shownTexts()).toContain("Você não tem acesso a esta área");
    expect(shownTexts().filter((text) => TECHNICAL_NAME.test(text))).toEqual([]);
  });
});
