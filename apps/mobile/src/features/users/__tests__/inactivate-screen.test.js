// Tela da inativação sobre o mock de cliente (SPEC-015, história 4; USR 15.44 a
// 15.59). A escolha do novo principal numa propriedade e o bloqueio do último
// responsável em várias ficam em `user-inactivation.test.js`.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-quem-inativa", roles: ["admin"] }, params: {}, back: null };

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
jest.mock("@/hooks/useHardwareBack", () => (handler) => {
  mockSession.back = handler;
});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const { Stack, router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const Icon = require("@/components/ui/Icon").default;
const TextField = require("@/components/ui/TextField").default;
const NewPrimaryManagersField =
  require("@/features/users/components/NewPrimaryManagersField").default;
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const InactivateUserScreen = require("../../../app/users/[id]/inactivate").default;

const { PERMISSIONS } = permissionsService;
const ADMIN = { roles: ["admin"] };

const CONFIRM_TITLE = "Inativar Adriana Almeida?";
const DISCARD_TITLE = "Descartar alterações?";
const DONE_TITLE = "Usuário inativado";
const BLOCKED_TITLE = "Não é possível inativar";
const UNAVAILABLE_TITLE = "A inativação não foi concluída";
const FORBIDDEN_TITLE = "Sem permissão para esta ação";
const OFFLINE = "Sem internet. A inativação não foi enviada. O motivo continua aqui.";
const REASON = "Desligamento a pedido.";

let renderer;
let inactivateUser;
let userId;

async function render() {
  mockSession.params = { id: userId };
  await act(async () => {
    renderer = create(React.createElement(InactivateUserScreen));
  });
  await act(async () => {});
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const reasonField = () => renderer.root.findByType(TextField).props;
const hasForm = () => renderer.root.findAllByType(TextField).length > 0;

/** O elemento tocável do botão ou do link, pelo rótulo ou pelo texto. */
function pressable(label) {
  return renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      node.props.accessibilityRole &&
      (node.props.accessibilityLabel === label ||
        node.findAllByType(Text).some((text) => text.props.children === label)),
  )[0];
}

async function press(label) {
  await act(async () => {
    await pressable(label).props.onPress();
  });
  await act(async () => {});
}

const write = (reason = REASON) => act(async () => reasonField().onChangeText(reason));

/** Preenche o motivo, toca em "Inativar usuário" e confirma. */
async function submit() {
  await write();
  await press("Inativar usuário");
  await press("Sim, inativar usuário");
}

const openDialogs = () =>
  renderer.root
    .findAllByType(AppModal)
    .filter((node) => node.props.visible)
    .map((node) => node.props.title);

/** O ícone do pop-up aberto e o círculo atrás dele. */
function dialogIcon() {
  const dialog = renderer.root.findAllByType(AppModal).find((node) => node.props.visible);
  const circle = dialog.findByProps({ testID: "app-modal-icon-circle" });
  const { name, size, color } = circle.findByType(Icon).props;
  const { width, height, borderRadius, backgroundColor } = StyleSheet.flatten(circle.props.style);
  return { name, size, color, circle: { width, height, borderRadius, backgroundColor } };
}

/** Se o gesto de voltar do iOS está ligado. */
const isGestureEnabled = () =>
  renderer.root.findByType(Stack.Screen).props.options.gestureEnabled;

const failWith = (code, status, details) =>
  inactivateUser.mockRejectedValueOnce(Object.assign(new Error(code), { code, status, details }));

const statusOf = async (id) => (await usersService.getUser(id, ADMIN)).status;

const grant = (...codes) =>
  jest
    .spyOn(permissionsService, "getUserGrants")
    .mockResolvedValue(codes.map((code) => ({ code })));

beforeEach(async () => {
  const { items } = await usersService.listUsers({ search: "Adriana Almeida", pageSize: 50 }, ADMIN);
  userId = items.find((user) => user.name === "Adriana Almeida").id;
  inactivateUser = jest.spyOn(usersService, "inactivateUser");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  resetUsersMock();
});

describe("formulário (cenários 4.1 e 4.2)", () => {
  it("mostra o resumo, o motivo e a barra fixa", async () => {
    const { officialLink } = await usersService.getUser(userId, ADMIN);
    await render();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "AA",
        "Adriana Almeida",
        `${officialLink.jobTitle.name} • ${officialLink.sector.name} • Ativo`,
        "Motivo da inativação",
        "A inativação será registrada no histórico do usuário.",
      ]),
    );
    expect(reasonField()).toMatchObject({
      value: "",
      placeholder: "Escreva o motivo. Ele fica no histórico.",
    });
    expect(pressable("Cancelar").props.disabled).toBe(false);
    expect(pressable("Inativar usuário").props.disabled).toBe(false);
    expect(renderer.root.findAllByType(NewPrimaryManagersField)).toHaveLength(0);
  });

  it.each([
    ["vazio", ""],
    ["só com espaços", "   "],
  ])("motivo %s: indica o campo, sem pop-up e sem envio", async (_, reason) => {
    await render();
    await write(reason);
    await press("Inativar usuário");

    expect(reasonField().error).toBe("Informe o motivo da inativação.");
    expect(openDialogs()).toEqual([]);
    expect(inactivateUser).not.toHaveBeenCalled();
  });
});

describe("confirmação e envio (cenários 4.3 a 4.5)", () => {
  it("pede a confirmação antes de enviar, e \"Manter ativo\" não envia", async () => {
    await render();
    await write();
    await press("Inativar usuário");

    expect(openDialogs()).toEqual([CONFIRM_TITLE]);
    // USR 15.47: ícone de 32 num círculo de 64.
    expect(dialogIcon()).toEqual({
      name: "warning-phosphor",
      size: 32,
      color: "#B26A00",
      circle: { width: 64, height: 64, borderRadius: 32, backgroundColor: "#FFF3D6" },
    });
    expect(texts()).toContain(
      "O acesso será bloqueado e o usuário sairá das listas. O histórico é mantido e dá para reativar depois.",
    );

    await press("Manter ativo");
    expect(openDialogs()).toEqual([]);
    expect(inactivateUser).not.toHaveBeenCalled();
    expect(reasonField().value).toBe(REASON);
  });

  it("bloqueia a tela durante o envio e só conclui depois da resposta", async () => {
    let finish;
    inactivateUser.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    await render();
    await write();
    await press("Inativar usuário");
    const confirm = renderer.root
      .findAllByType(AppModal)
      .find((node) => node.props.title === CONFIRM_TITLE).props.primaryAction.onPress;
    // Dois toques antes de a tela redesenhar.
    await act(async () => {
      confirm();
      confirm();
    });

    expect(inactivateUser).toHaveBeenCalledTimes(1);
    expect(inactivateUser).toHaveBeenCalledWith(userId, { reason: REASON }, expect.anything());
    expect(pressable("Inativando…").props.disabled).toBe(true);
    expect(pressable("Cancelar").props.disabled).toBe(true);
    expect(reasonField().editable).toBe(false);
    expect(isGestureEnabled()).toBe(false);
    expect(openDialogs()).toEqual([]);

    // O voltar do aparelho não vale durante o envio.
    await act(async () => void mockSession.back());
    expect(openDialogs()).toEqual([]);
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () => finish({ id: userId, name: "Adriana Almeida", status: "inactive" }));
    expect(openDialogs()).toEqual([DONE_TITLE]);
    expect(isGestureEnabled()).toBe(true);
    expect(texts()).toContain(
      "O acesso de Adriana Almeida foi bloqueado. O histórico continua disponível e dá para reativar quando quiser.",
    );
  });

  it("\"Voltar para usuários\" volta à lista, e não ao detalhe", async () => {
    await render();
    await submit();

    expect(await statusOf(userId)).toBe("inactive");
    await press("Voltar para usuários");
    expect(router.dismissTo).toHaveBeenCalledWith("/users");
    expect(router.replace).not.toHaveBeenCalled();
  });
});

describe("recusas com \"Entendi\" (cenários 4.6 e 4.12)", () => {
  it.each([
    [
      "USER_IS_LAST_PROPERTY_MANAGER",
      { properties: [{ propertyId: "p1", propertyName: "Sede Curitiba" }] },
      "Adriana Almeida é a última pessoa responsável ativa pela propriedade Sede Curitiba. Defina outro responsável antes de inativar.",
    ],
    ["USER_ADMIN_MINIMUM", undefined, "Não é possível inativar o único administrador."],
  ])("%s bloqueia, e nada muda", async (code, details, message) => {
    await render();
    failWith(code, 409, details);
    await submit();

    expect(openDialogs()).toEqual([BLOCKED_TITLE]);
    expect(texts()).toContain(message);

    await press("Entendi");
    expect(openDialogs()).toEqual([]);
    expect(reasonField().value).toBe(REASON);
    expect(await statusOf(userId)).toBe("active");
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("trava de cargo: diz o motivo e recarrega as permissões", async () => {
    const getUserGrants = grant(PERMISSIONS.USERS_INACTIVATE);
    await render();
    const loads = getUserGrants.mock.calls.length;
    failWith("FORBIDDEN", 403);
    await submit();

    expect(openDialogs()).toEqual([BLOCKED_TITLE]);
    expect(texts()).toContain("Você só pode inativar quem tem cargo abaixo do seu.");
    expect(getUserGrants.mock.calls.length).toBe(loads + 1);

    await press("Entendi");
    expect(openDialogs()).toEqual([]);
    expect(reasonField().value).toBe(REASON);
    expect(pressable("Inativar usuário").props.disabled).toBe(false);
  });

  it("se a permissão foi retirada com a tela aberta, o aviso seguinte é o de falta de permissão", async () => {
    const getUserGrants = grant(PERMISSIONS.USERS_INACTIVATE);
    await render();
    getUserGrants.mockResolvedValue([]);
    failWith("FORBIDDEN", 403);
    await submit();
    expect(openDialogs()).toEqual([BLOCKED_TITLE]);

    await press("Entendi");
    expect(openDialogs()).toEqual([FORBIDDEN_TITLE]);
    await press("Entendi");
    expect(router.replace).toHaveBeenCalledWith(`/users/${userId}`);
  });
});

describe("inativação não concluída (cenário 4.7)", () => {
  it("indisponível: \"Tentar novamente\" repete sem pedir a confirmação de novo", async () => {
    await render();
    failWith("SERVICE_UNAVAILABLE", 503);
    await submit();

    expect(openDialogs()).toEqual([UNAVAILABLE_TITLE]);
    expect(texts()).toContain(
      "O sistema não respondeu. O acesso de Adriana Almeida continua ativo. Você pode tentar novamente sem problema.",
    );
    expect(texts()).not.toContain(OFFLINE);

    await press("Tentar novamente");
    expect(inactivateUser).toHaveBeenCalledTimes(2);
    expect(inactivateUser.mock.calls[1][1]).toEqual({ reason: REASON });
    expect(openDialogs()).toEqual([DONE_TITLE]);
  });

  it("indisponível de novo na repetição: o aviso volta e continua respondendo", async () => {
    await render();
    failWith("SERVICE_UNAVAILABLE", 503);
    failWith("SERVICE_UNAVAILABLE", 503);
    await submit();
    await press("Tentar novamente");
    expect(openDialogs()).toEqual([UNAVAILABLE_TITLE]);

    await press("Fechar");
    expect(openDialogs()).toEqual([]);
    expect(reasonField().value).toBe(REASON);
    expect(await statusOf(userId)).toBe("active");
  });

  it("sem internet: mostra a faixa e repete por ela, sem pedir a confirmação de novo", async () => {
    await render();
    failWith("NETWORK_ERROR", 0);
    await submit();

    expect(openDialogs()).toEqual([]);
    expect(texts()).toContain(OFFLINE);
    expect(reasonField().value).toBe(REASON);
    // No USR 15.55, o botão da barra continua ligado.
    expect(pressable("Inativar usuário").props.disabled).toBe(false);

    await press("Tentar novamente");
    expect(inactivateUser).toHaveBeenCalledTimes(2);
    expect(openDialogs()).toEqual([DONE_TITLE]);
    expect(texts()).not.toContain(OFFLINE);
  });

  it("com o motivo editado depois da falha, \"Tentar novamente\" valida e confirma de novo", async () => {
    await render();
    failWith("NETWORK_ERROR", 0);
    await submit();

    await write("");
    await press("Tentar novamente");
    expect(reasonField().error).toBe("Informe o motivo da inativação.");

    await write("Outro motivo.");
    await press("Tentar novamente");
    expect(openDialogs()).toEqual([CONFIRM_TITLE]);
    expect(inactivateUser).toHaveBeenCalledTimes(1);
  });
});

describe("usuário já inativo (cenário 4.8)", () => {
  it("inativado por outra pessoa com a tela aberta: avisa e volta aos detalhes", async () => {
    await render();
    await usersService.inactivateUser(userId, { reason: "Outra pessoa" }, ADMIN);
    await submit();

    expect(openDialogs()).toEqual(["Este usuário já está inativo"]);
    expect(texts()).toContain(
      "O acesso de Adriana Almeida já está bloqueado. Nenhuma ação é necessária.",
    );
    expect((await usersService.getUser(userId, ADMIN)).inactivationReason).toBe("Outra pessoa");

    await press("Voltar aos detalhes");
    expect(router.replace).toHaveBeenCalledWith(`/users/${userId}`);
  });
});

describe("sair com alterações (cenário 4.9)", () => {
  it.each([
    ["\"Cancelar\"", () => press("Cancelar")],
    ["\"Voltar\"", () => press("Voltar")],
    ["o voltar do aparelho", () => act(async () => void mockSession.back())],
  ])("%s pede a confirmação do USR 15.53", async (_, leave) => {
    await render();
    await write();
    await leave();

    expect(openDialogs()).toEqual([DISCARD_TITLE]);
    expect(texts()).toContain("O motivo que você escreveu será perdido.");
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("\"Continuar editando\" mantém o motivo, e \"Sim, descartar\" volta ao detalhe", async () => {
    await render();
    await write();
    await press("Cancelar");
    await press("Continuar editando");
    expect(openDialogs()).toEqual([]);
    expect(reasonField().value).toBe(REASON);

    await press("Cancelar");
    await press("Sim, descartar");
    expect(router.replace).toHaveBeenCalledWith(`/users/${userId}`);
  });

  it("sem alterações, sai direto", async () => {
    await render();
    await press("Cancelar");

    expect(openDialogs()).toEqual([]);
    expect(router.replace).toHaveBeenCalledWith(`/users/${userId}`);
  });

  // O gesto sai sem passar pelo pop-up (research D17).
  it("com o motivo preenchido, desliga o gesto de voltar; sem ele, religa", async () => {
    await render();
    expect(isGestureEnabled()).toBe(true);

    await write();
    expect(isGestureEnabled()).toBe(false);

    await write("");
    expect(isGestureEnabled()).toBe(true);
  });
});

describe("novo principal em várias propriedades (cenário 4.11)", () => {
  const PROPERTIES = [
    {
      propertyId: "p1",
      propertyName: "Sede Curitiba",
      remainingManagers: [
        { id: "u1", name: "Fernanda Rocha" },
        { id: "u2", name: "Paula Ribeiro" },
      ],
    },
    {
      propertyId: "p2",
      propertyName: "Hotel Batel",
      remainingManagers: [{ id: "u3", name: "Carlos Pereira" }],
    },
  ];
  const required = (name) =>
    `Escolha o novo principal da propriedade ${name} para inativar Adriana Almeida.`;

  it("um bloco por propriedade, escolha obrigatória em cada uma e reenvio com `primaryManagers`", async () => {
    await render();
    failWith("USER_IS_PRIMARY_PROPERTY_MANAGER", 409, { properties: PROPERTIES });
    await submit();

    expect(openDialogs()).toEqual([]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Novo principal da propriedade Sede Curitiba",
        required("Sede Curitiba"),
        "Novo principal da propriedade Hotel Batel",
        required("Hotel Batel"),
      ]),
    );

    await press("Tornar Paula Ribeiro principal");
    expect(texts()).not.toContain(required("Sede Curitiba"));
    await press("Inativar usuário");
    expect(openDialogs()).toEqual([]);
    expect(texts()).toContain(required("Hotel Batel"));
    expect(inactivateUser).toHaveBeenCalledTimes(1);

    await press("Tornar Carlos Pereira principal");
    inactivateUser.mockResolvedValueOnce({
      id: userId,
      name: "Adriana Almeida",
      status: "inactive",
    });
    await press("Inativar usuário");
    await press("Sim, inativar usuário");
    expect(inactivateUser.mock.calls[1][1]).toEqual({
      reason: REASON,
      primaryManagers: [
        { propertyId: "p1", userId: "u2" },
        { propertyId: "p2", userId: "u3" },
      ],
    });
    expect(openDialogs()).toEqual([DONE_TITLE]);
  });

  it("só com a escolha, sem o motivo, sair também pede para descartar (cenário 4.9)", async () => {
    await render();
    failWith("USER_IS_PRIMARY_PROPERTY_MANAGER", 409, { properties: PROPERTIES });
    await submit();
    await press("Tornar Paula Ribeiro principal");
    await write("");
    expect(isGestureEnabled()).toBe(false);

    await press("Cancelar");
    expect(openDialogs()).toEqual([DISCARD_TITLE]);
  });
});

describe("sem permissão (cenário 4.10, FR-024)", () => {
  it("mostra o aviso sem o nome técnico, e \"Entendi\" volta ao detalhe", async () => {
    grant(PERMISSIONS.USERS_READ);
    await render();

    expect(openDialogs()).toEqual([FORBIDDEN_TITLE]);
    expect(texts()).toContain(
      "Você não tem permissão para inativar usuários. Fale com o administrador do SURA.",
    );
    expect(pressable("Inativar usuário").props.disabled).toBe(true);

    await press("Entendi");
    expect(router.replace).toHaveBeenCalledWith(`/users/${userId}`);
  });
});

describe("carregamento", () => {
  it("falha ao carregar o usuário: nova tentativa, e não \"não encontrado\"", async () => {
    jest
      .spyOn(usersService, "getUser")
      .mockRejectedValueOnce(
        Object.assign(new Error("sem conexão"), { code: "NETWORK_ERROR", status: 0 }),
      );
    await render();
    expect(texts()).toContain("Não foi possível carregar o usuário");
    expect(hasForm()).toBe(false);

    await press("Tentar novamente");
    expect(hasForm()).toBe(true);
  });

  it("falha ao consultar as permissões: nova tentativa, e não \"sem permissão\"", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(new Error("indisponível"));
    await render();
    expect(openDialogs()).toEqual([]);
    expect(hasForm()).toBe(false);

    await press("Tentar novamente");
    expect(hasForm()).toBe(true);
  });

  it("usuário que deixou de existir no envio: mostra que não foi encontrado", async () => {
    await render();
    failWith("USER_NOT_FOUND", 404);
    await submit();

    expect(openDialogs()).toEqual([]);
    expect(texts()).toContain("Usuário não encontrado ou sem acesso");
    expect(hasForm()).toBe(false);
  });
});
