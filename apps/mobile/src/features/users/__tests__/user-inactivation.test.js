// Inativação de quem é responsável da propriedade (SPEC-013, história 5; T051 e
// T078), sobre o mock de cliente: o bloqueio pelo último responsável (PROP
// 13.26) e a escolha do novo principal depois do primeiro envio (PROP 13.24 e
// 13.25; research D12).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "account-admin", roles: ["admin"] }, params: {} };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    Stack: { Screen: () => null },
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
const { ApiRequestError } = require("@/services/http/errors");
const propertiesService = require("@/services/properties/properties-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const { getInactivationOutcome, INACTIVATION_OUTCOME } = require("../user-inactivation");
const InactivateUserScreen = require("../../../app/users/[id]/inactivate").default;
const NewPrimaryManagersField = require("../components/NewPrimaryManagersField").default;
const PropertyManagersList = require("@/features/properties/components/PropertyManagersList").default;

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

function reasonField() {
  return renderer.root.find((node) => node.type === TextField && node.props.label === "Motivo");
}

async function pressInactivate() {
  const button = renderer.root.find(
    (node) => node.props.label === "Inativar usuário" && typeof node.props.onPress === "function",
  );
  await act(async () => {
    button.props.onPress();
  });
}

/** "Inativar <nome>?", o título da confirmação (USR 15.47). */
function confirmationTitle() {
  return renderer.root.find(
    (node) => "visible" in node.props && /^Inativar .+\?$/.test(node.props.title),
  ).props.title;
}

async function confirm() {
  await act(async () => {
    await modal(confirmationTitle()).props.primaryAction.onPress();
  });
}

async function inactivateWithReason(reason = "Pedido de desligamento.") {
  await act(async () => {
    reasonField().props.onChangeText(reason);
  });
  await pressInactivate();
  await confirm();
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.props.children === "string")
    .map((node) => node.props.children);
}

// A escolha do novo principal usa a lista de responsáveis (PROP 13.24 e 13.27):
// o escolhido com o selo "Principal" e os demais com "Tornar principal".
function primaryFlags() {
  return renderer.root
    .findAllByType(NewPrimaryManagersField)
    .flatMap((field) => field.findAllByType(PropertyManagersList))
    .flatMap((list) => list.props.managers.map((manager) => manager.primary));
}

async function choosePrimary(name) {
  const action = renderer.root.find(
    (node) =>
      node.props.accessibilityLabel === `Tornar ${name} principal` &&
      typeof node.props.onPress === "function",
  );
  await act(async () => {
    action.props.onPress();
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
    // Os nomes vêm de `details.properties` (research D11): todas as propriedades
    // em que ela é a única responsável.
    expect(dialog.props.description).toBe(
      "Ana Prado é a última pessoa responsável ativa pelas propriedades Sede Curitiba, Rede Andrade Palmas e Rede Andrade Cuiabá. Defina outro responsável por cada uma antes de inativar.",
    );
    expect((await usersService.getUser(id, { roles: ["admin"] })).status).toBe("active");
  });

  it("a principal com outros responsáveis vê o bloco do novo principal, sem ninguém escolhido, e nada muda (cenário 5.6; PROP 13.25)", async () => {
    const id = await userIdOf("Carla Meneses");
    await render(id);
    await inactivateWithReason("Desligamento a pedido.");

    expect(visibleModal()).toBeUndefined();
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Novo principal da propriedade Rede Andrade Belém",
        "Carla Meneses é a principal da propriedade Rede Andrade Belém. Escolha quem passa a ser o principal entre os responsáveis que ficam.",
        "Eduarda Nogueira",
        "Coordenador de Operações · Rede Andrade Santos",
        "Tornar principal",
        "Escolha o novo principal da propriedade Rede Andrade Belém para inativar Carla Meneses.",
      ]),
    );
    expect(primaryFlags()).toEqual([false]);
    // O motivo já preenchido fica (research D12).
    expect(reasonField().props.value).toBe("Desligamento a pedido.");
    expect((await usersService.getUser(id, { roles: ["admin"] })).status).toBe("active");
  });

  it("sem escolher o novo principal, não pede confirmação de novo", async () => {
    const id = await userIdOf("Carla Meneses");
    await render(id);
    await inactivateWithReason();

    await pressInactivate();

    expect(modal(confirmationTitle()).props.visible).toBe(false);
    expect(texts()).toContain("Escolha o novo principal da propriedade Rede Andrade Belém para inativar Carla Meneses.");
  });

  it("escolhido o novo principal, o reenvio leva `primaryManagers` e conclui (cenário 5.5; PROP 13.24)", async () => {
    const id = await userIdOf("Carla Meneses");
    await render(id);
    await inactivateWithReason();
    const spy = jest.spyOn(usersService, "inactivateUser");

    await choosePrimary("Eduarda Nogueira");
    expect(primaryFlags()).toEqual([true]);
    expect(texts()).toContain("Principal");
    expect(texts()).not.toContain("Escolha o novo principal da propriedade Rede Andrade Belém para inativar Carla Meneses.");
    await pressInactivate();
    await confirm();

    expect(spy.mock.calls[0][1]).toEqual({
      reason: "Pedido de desligamento.",
      primaryManagers: [{ propertyId: "property-5", userId: "manager-eduarda-nogueira" }],
    });
    expect(modal("Usuário inativado").props.visible).toBe(true);
    const { property } = await propertiesService.getProperty("property-5");
    expect(property.managers.map((manager) => [manager.name, manager.primary])).toEqual([
      ["Eduarda Nogueira", true],
    ]);
  });

  it("se quem foi escolhido não fica mais, limpa a escolha e avisa (cenário 5.8)", async () => {
    const id = await userIdOf("Carla Meneses");
    await render(id);
    await inactivateWithReason();
    await choosePrimary("Eduarda Nogueira");
    jest.spyOn(usersService, "inactivateUser").mockRejectedValueOnce(
      new ApiRequestError("Inválido.", {
        status: 400,
        code: "VALIDATION_ERROR",
        details: { field: "primaryManagers" },
      }),
    );

    await pressInactivate();
    await confirm();

    expect(visibleModal().props.title).toBe("A lista de responsáveis mudou");
    expect(renderer.root.findAllByType(NewPrimaryManagersField)).toHaveLength(0);
    expect((await usersService.getUser(id, { roles: ["admin"] })).status).toBe("active");
  });

  it("um responsável adicional é inativado normalmente (cenário 5.1)", async () => {
    const id = await userIdOf("Eduarda Nogueira");
    await render(id);
    await inactivateWithReason();

    expect(modal("Usuário inativado").props.visible).toBe(true);
  });
});

describe("getInactivationOutcome (SPEC-013)", () => {
  const user = { name: "Carla Meneses" };
  const primaryError = (properties) => ({
    status: 409,
    code: "USER_IS_PRIMARY_PROPERTY_MANAGER",
    details: { properties },
  });

  it("com os responsáveis que ficam, devolve um bloco por propriedade (research D12)", () => {
    const outcome = getInactivationOutcome(
      primaryError([
        {
          propertyId: "p1",
          propertyName: "Hotel A",
          remainingManagers: [{ id: "u2", name: "Bia", jobTitleName: "Gerente", linkPropertyName: "Hotel A" }],
        },
        { propertyId: "p2", propertyName: "Hotel B", remainingManagers: [{ id: "u3" }] },
      ]),
      user,
    );

    expect(outcome).toEqual({
      type: INACTIVATION_OUTCOME.PRIMARY_CHOICE,
      blocks: [
        {
          propertyId: "p1",
          propertyName: "Hotel A",
          remainingManagers: [{ id: "u2", name: "Bia", jobTitleName: "Gerente", linkPropertyName: "Hotel A" }],
        },
        { propertyId: "p2", propertyName: "Hotel B", remainingManagers: [{ id: "u3" }] },
      ],
    });
  });

  it("sem os responsáveis que ficam, cita as propriedades na mensagem", () => {
    const outcome = getInactivationOutcome(
      primaryError([
        { propertyId: "p1", propertyName: "Hotel A" },
        { propertyId: "p2", propertyName: "Hotel B" },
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

// Cenários 4.6 a 4.8, 4.10 e 4.12; USR 15.50 a 15.52, 15.54, 15.55, 15.58 e 15.59.
describe("getInactivationOutcome: um resultado por código do contrato (SPEC-015)", () => {
  const user = { name: "Marina Souza" };

  it.each([
    [
      "USER_IS_LAST_PROPERTY_MANAGER",
      { details: { properties: [{ propertyId: "p1", propertyName: "Sede Curitiba" }] } },
      "Não é possível inativar",
      "Marina Souza é a última pessoa responsável ativa pela propriedade Sede Curitiba. Defina outro responsável antes de inativar.",
      "stay",
      "Entendi",
    ],
    [
      "USER_ALREADY_INACTIVE",
      {},
      "Este usuário já está inativo",
      "O acesso de Marina Souza já está bloqueado. Nenhuma ação é necessária.",
      "details",
      "Voltar aos detalhes",
    ],
    [
      "USER_ADMIN_MINIMUM",
      {},
      "Não é possível inativar",
      "Não é possível inativar o único administrador.",
      "stay",
      "Entendi",
    ],
    [
      "SERVICE_UNAVAILABLE",
      {},
      "A inativação não foi concluída",
      "O sistema não respondeu. O acesso de Marina Souza continua ativo. Você pode tentar novamente sem problema.",
      "retry",
      "Tentar novamente",
    ],
  ])("%s", (code, extra, title, description, action, actionLabel) => {
    const outcome = getInactivationOutcome({ code, ...extra }, user);

    expect(outcome.type).toBe(INACTIVATION_OUTCOME.DIALOG);
    expect(outcome.dialog).toMatchObject({ title, description, action, actionLabel });
  });

  it("FORBIDDEN com a permissão é a trava de cargo (cenário 4.12; research D10)", () => {
    const outcome = getInactivationOutcome({ code: "FORBIDDEN" }, user, { canInactivate: true });

    expect(outcome.dialog).toMatchObject({
      title: "Não é possível inativar",
      description: "Você só pode inativar quem tem cargo abaixo do seu.",
      action: "stay",
      actionLabel: "Entendi",
    });
  });

  it("FORBIDDEN sem a permissão é o aviso do USR 15.54 (cenário 4.10)", () => {
    expect(getInactivationOutcome({ code: "FORBIDDEN" }, user).dialog).toMatchObject({
      title: "Sem permissão para esta ação",
      description:
        "Você não tem permissão para inativar usuários. Fale com o administrador do SURA.",
      action: "details",
    });
  });

  it.each([{ code: "NETWORK_ERROR" }, { code: "REQUEST_TIMEOUT" }, { status: 0 }])(
    "sem conexão não se confunde com a indisponibilidade: %j (cenário 4.7)",
    (error) => {
      expect(getInactivationOutcome(error, user)).toEqual({ type: INACTIVATION_OUTCOME.OFFLINE });
    },
  );

  it("USER_NOT_FOUND não diz que o acesso continua ativo", () => {
    expect(getInactivationOutcome({ code: "USER_NOT_FOUND", status: 404 }, user)).toEqual({
      type: INACTIVATION_OUTCOME.NOT_FOUND,
    });
  });

  it("sem o nome, o texto continua", () => {
    expect(getInactivationOutcome({ code: "SERVICE_UNAVAILABLE" }, {}).dialog.description).toContain(
      "O acesso do usuário continua ativo.",
    );
  });
});

describe("getInactivationOutcome: último responsável e escolha recusada (SPEC-013)", () => {
  it("usa o nome da propriedade de `details.properties` (research D11; PROP 13.26)", () => {
    const outcome = getInactivationOutcome(
      {
        status: 409,
        code: "USER_IS_LAST_PROPERTY_MANAGER",
        details: {
          propertyIds: ["p9"],
          properties: [{ propertyId: "p9", propertyName: "Hotel Batel" }],
        },
      },
      { name: "Gabriel Assunção" },
      { propertyNames: ["Outro nome"] },
    );

    expect(outcome.dialog.description).toBe(
      "Gabriel Assunção é a última pessoa responsável ativa pela propriedade Hotel Batel. Defina outro responsável antes de inativar.",
    );
  });

  it("400 em `primaryManagers` limpa a escolha, e não o motivo", () => {
    const outcome = getInactivationOutcome(
      { status: 400, code: "VALIDATION_ERROR", details: { field: "primaryManagers" } },
      { name: "Carla" },
    );

    expect(outcome.type).toBe(INACTIVATION_OUTCOME.PRIMARY_RESET);
    expect(outcome.dialog.title).toBe("A lista de responsáveis mudou");
  });
});
