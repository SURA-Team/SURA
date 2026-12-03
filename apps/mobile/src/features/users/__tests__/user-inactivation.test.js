// Inativação de quem é responsável da propriedade (SPEC-013, história 5; T051),
// sobre o mock de cliente: a tela mostra a mensagem dos dois 409. O passo de
// escolha do novo principal espera o frame da UX/UI (plan.md, Pendências); até
// lá, a tela só traduz a recusa, e a verificação manual vai na descrição do PR.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "account-admin", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      canGoBack: () => false,
    },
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
const TextField = require("@/components/ui/TextField").default;
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const { getInactivationOutcome, INACTIVATION_OUTCOME } = require("../user-inactivation");
const InactivateUserScreen = require("../../../app/users/[id]/inactivate").default;

let renderer;

async function userIdOf(name) {
  const { items } = await usersService.listUsers({ search: name, pageSize: 50 }, { roles: ["admin"] });
  return items.find((user) => user.name === name).id;
}

async function render(id) {
  mockSession.params = { id };
  await act(async () => {
    renderer = create(React.createElement(InactivateUserScreen));
  });
}

function modal(title) {
  return renderer.root.find((node) => node.props.title === title && "visible" in node.props);
}

function visibleModal() {
  return renderer.root.findAll(
    (node) => "visible" in node.props && node.props.visible === true && typeof node.props.title === "string",
  )[0];
}

async function inactivateWithReason(reason = "Pedido de desligamento.") {
  const field = renderer.root.find((node) => node.type === TextField && node.props.label === "Motivo");
  await act(async () => {
    field.props.onChangeText(reason);
  });
  const button = renderer.root.find(
    (node) => node.props.label === "Inativar usuário" && typeof node.props.onPress === "function",
  );
  await act(async () => {
    button.props.onPress();
  });
  await act(async () => {
    await modal("Antes de confirmar").props.primaryAction.onPress();
  });
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  resetUsersMock();
  resetPropertiesMock();
  jest.restoreAllMocks();
});

describe("inativação de responsável da propriedade (SPEC-013)", () => {
  it("a última responsável não é inativada, e a tela diz por quê (cenário 5.1)", async () => {
    const id = await userIdOf("Ana Prado");
    await render(id);
    await inactivateWithReason();

    const dialog = visibleModal();
    expect(dialog.props.title).toBe("Não é possível inativar");
    expect(dialog.props.description).toBe(
      "Ana Prado é a última pessoa responsável ativa pela propriedade Sede Curitiba. Defina outro responsável antes de inativar.",
    );
    expect((await usersService.getUser(id, { roles: ["admin"] })).status).toBe("active");
  });

  it("a principal com outros responsáveis vê a mensagem do 409, e nada muda (cenário 5.6)", async () => {
    const id = await userIdOf("Carla Meneses");
    await render(id);
    await inactivateWithReason();

    const dialog = visibleModal();
    expect(dialog.props.title).toBe("Não é possível inativar");
    expect(dialog.props.description).toBe(
      "Carla Meneses é a pessoa responsável principal pela propriedade Rede Andrade Belém, que tem outros responsáveis. Defina o novo responsável principal da propriedade antes de inativar.",
    );
    expect(modal("Inativado com sucesso").props.visible).toBe(false);
    expect((await usersService.getUser(id, { roles: ["admin"] })).status).toBe("active");
  });

  it("um responsável adicional é inativado normalmente (cenário 5.1)", async () => {
    const id = await userIdOf("Eduarda Nogueira");
    await render(id);
    await inactivateWithReason();

    expect(modal("Inativado com sucesso").props.visible).toBe(true);
  });
});

describe("getInactivationOutcome (SPEC-013)", () => {
  const user = { name: "Carla Meneses" };
  const primaryError = (properties) => ({
    status: 409,
    code: "USER_IS_PRIMARY_PROPERTY_MANAGER",
    details: { properties },
  });

  it("cita as propriedades de `details.properties`", () => {
    const outcome = getInactivationOutcome(
      primaryError([
        { propertyId: "p1", propertyName: "Hotel A", remainingManagers: [{ id: "u2", name: "Bia" }] },
        { propertyId: "p2", propertyName: "Hotel B", remainingManagers: [{ id: "u3" }] },
      ]),
      user,
    );

    expect(outcome.type).toBe(INACTIVATION_OUTCOME.DIALOG);
    expect(outcome.dialog).toEqual(
      expect.objectContaining({
        title: "Não é possível inativar",
        action: "stay",
        description:
          "Carla Meneses é a pessoa responsável principal pelas propriedades Hotel A e Hotel B, que têm outros responsáveis. Defina o novo responsável principal de cada uma antes de inativar.",
      }),
    );
  });

  it("sem o nome da propriedade, a mensagem continua", () => {
    expect(getInactivationOutcome(primaryError([{ propertyId: "p1" }]), user).dialog.description).toBe(
      "Carla Meneses é a pessoa responsável principal pela propriedade, que tem outros responsáveis. Defina o novo responsável principal da propriedade antes de inativar.",
    );
  });
});
