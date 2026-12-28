// Tela do convite sobre o mock de cliente (SPEC-015, cenários 2.2 e 2.4 a 2.11;
// USR 15.19 e 15.21 a 15.35).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-quem-convida", roles: ["admin"] }, back: null };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    Stack: { Screen: () => null },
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
const InvitationForm = require("@/features/users/components/InvitationForm").default;
const LockedField = require("@/features/users/components/LockedField").default;
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const InviteUserScreen = require("../../../app/users/invite").default;

const { PERMISSIONS } = permissionsService;

const pad = (value) => String(value).padStart(2, "0");
const now = new Date();
// Hoje tem sempre o ano atual; a data do ano passado pede a confirmação.
const TODAY = `${pad(now.getDate())}/${pad(now.getMonth() + 1)}/${now.getFullYear()}`;
const LAST_YEAR = `14/10/${now.getFullYear() - 1}`;

const YEAR_TITLE = "Confirmar data de admissão";
const DISCARD_TITLE = "Descartar alterações?";
const FORBIDDEN_TITLE = "Sem permissão para esta ação";
const NOT_SENT = "O convite não foi enviado. O que você preencheu continua aqui.";

let renderer;
let inviteUser;
let property;
let sector;
let jobTitle;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(InviteUserScreen));
  });
  await act(async () => {});
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const form = () => renderer.root.findByType(InvitationForm).props;
const hasForm = () => renderer.root.findAllByType(InvitationForm).length > 0;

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
}

async function fill(changes = {}) {
  const values = {
    email: "Novo@Exemplo.com",
    propertyId: property.id,
    sectorId: sector.id,
    jobTitleId: jobTitle.id,
    admissionDate: TODAY,
    ...changes,
  };
  for (const [field, value] of Object.entries(values)) {
    await act(async () => form().onChange(field, value));
  }
}

/** Se o gesto de voltar do iOS está ligado. */
const isGestureEnabled = () =>
  renderer.root.findByType(Stack.Screen).props.options.gestureEnabled;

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

const expectedInput = () => ({
  email: "novo@exemplo.com",
  officialLink: { propertyId: property.id, sectorId: sector.id, jobTitleId: jobTitle.id },
  admissionDate: TODAY.split("/").reverse().join("-"),
});

const failWith = (code, status, details) =>
  inviteUser.mockRejectedValueOnce(Object.assign(new Error(code), { code, status, details }));

beforeEach(async () => {
  const options = await usersService.getInvitationOptions({ roles: ["admin"] });
  [property] = options.properties;
  [sector] = property.sectors;
  [jobTitle] = sector.jobTitles;
  inviteUser = jest.spyOn(usersService, "inviteUser");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  resetUsersMock();
});

describe("escopo do convite (cenário 2.2)", () => {
  function grantInvite(scope) {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.USERS_INVITATIONS_CREATE, scope }]);
  }
  const profile = () => ({
    id: "user-quem-convida",
    officialLink: { property, sector, jobTitle },
  });
  const lockedLabels = () =>
    renderer.root.findAllByType(LockedField).map((node) => node.props.label);

  it("trava pela concessão e pelo vínculo próprio quando as opções não trazem o escopo", async () => {
    grantInvite("sector");
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue(profile());
    await render();

    expect(lockedLabels()).toEqual(["Propriedade", "Setor"]);
    expect(form().values).toMatchObject({ propertyId: property.id, sectorId: sector.id });
  });

  it("sair sem mexer no que o escopo preencheu não pede confirmação", async () => {
    grantInvite("property");
    jest.spyOn(usersService, "getMyProfile").mockResolvedValue(profile());
    await render();
    expect(lockedLabels()).toEqual(["Propriedade"]);

    await press("Cancelar");
    expect(openDialogs()).toEqual([]);
    expect(router.replace).toHaveBeenCalledWith("/users");
  });

  it("sem conseguir ler o próprio vínculo, mostra o erro com nova tentativa, e não \"sem permissão\"", async () => {
    grantInvite("property");
    jest
      .spyOn(usersService, "getMyProfile")
      .mockRejectedValueOnce(new Error("indisponível"))
      .mockResolvedValue(profile());
    await render();
    expect(texts()).toContain("Não foi possível carregar o formulário");
    expect(openDialogs()).toEqual([]);

    await press("Tentar novamente");
    await act(async () => {});
    expect(hasForm()).toBe(true);
  });
});

describe("validação (cenário 2.4)", () => {
  it("com erro, mostra junto ao campo e não envia", async () => {
    await render();
    await fill({ email: "joao.pereira@", admissionDate: "14/10/1998" });
    await press("Enviar convite");

    expect(texts()).toContain("Informe um e-mail válido.");
    expect(texts()).toContain("Use uma data entre 01/01/2000 e hoje.");
    expect(inviteUser).not.toHaveBeenCalled();
  });

  it("leva a recusa do servidor ao campo, com o nome da propriedade", async () => {
    await render();
    await fill();
    failWith("VALIDATION_ERROR", 400, { field: "sectorId" });
    await press("Enviar convite");

    expect(texts()).toContain(
      `Este setor não está ativo na propriedade ${property.name}. Escolha outro.`,
    );
    expect(form().values).toMatchObject({ sectorId: sector.id, jobTitleId: jobTitle.id });
  });
});

describe("ano da admissão diferente do atual (cenário 2.5)", () => {
  it("\"Confirmar e enviar\" envia uma vez", async () => {
    await render();
    await fill({ admissionDate: LAST_YEAR });
    await press("Enviar convite");

    expect(openDialogs()).toEqual([YEAR_TITLE]);
    // USR 15.31: ícone de 32 num círculo de 64.
    expect(dialogIcon()).toEqual({
      name: "calendar",
      size: 32,
      color: "#B26A00",
      circle: { width: 64, height: 64, borderRadius: 32, backgroundColor: "#FFF3D6" },
    });
    expect(texts()).toContain(
      `O colaborador novo@exemplo.com será convidado com admissão em ${LAST_YEAR}, um ano diferente do atual. Confira antes de enviar.`,
    );
    expect(inviteUser).not.toHaveBeenCalled();

    await press("Confirmar e enviar");
    expect(inviteUser).toHaveBeenCalledTimes(1);
    expect(texts()).toContain("Convite enviado!");
  });

  it("\"Revisar data\" fecha o aviso sem enviar e mantém os dados", async () => {
    await render();
    await fill({ admissionDate: LAST_YEAR });
    await press("Enviar convite");
    await press("Revisar data");

    expect(openDialogs()).toEqual([]);
    expect(inviteUser).not.toHaveBeenCalled();
    expect(form().values.admissionDate).toBe(LAST_YEAR);
  });
});

describe("e-mail já usado (cenário 2.6)", () => {
  it.each([
    ["USER_EMAIL_ALREADY_IN_USE", "Este e-mail já tem uma conta no SURA."],
    ["USER_INVITATION_ALREADY_PENDING", "Já existe um convite pendente para este e-mail."],
    ["USER_EMAIL_BELONGS_TO_INACTIVE_USER", "Este e-mail pertence a um usuário inativo."],
  ])("%s mantém os dados e mostra a mensagem", async (code, message) => {
    await render();
    await fill();
    const filled = form().values;
    failWith(code, 409);
    await press("Enviar convite");

    expect(texts()).toContain(message);
    expect(form().values).toEqual(filled);
    expect(texts()).not.toContain("Convite enviado!");
    expect(texts()).not.toContain("Reativar usuário");
  });

  it("\"Ver convites pendentes\" abre a lista", async () => {
    await render();
    await fill();
    failWith("USER_INVITATION_ALREADY_PENDING", 409);
    await press("Enviar convite");
    await press("Ver convites pendentes");

    expect(router.push).toHaveBeenCalledWith("/users/invitations");
  });
});

describe("envio (cenários 2.7 e 2.9)", () => {
  it("bloqueia a tela durante o envio e só mostra o resumo depois da resposta", async () => {
    let finish;
    inviteUser.mockImplementationOnce(
      () =>
        new Promise((resolve) => {
          finish = resolve;
        }),
    );
    await render();
    await fill();
    const send = pressable("Enviar convite").props.onPress;
    // Dois toques antes de a tela redesenhar.
    await act(async () => {
      send();
      send();
    });

    expect(inviteUser).toHaveBeenCalledTimes(1);
    expect(inviteUser).toHaveBeenCalledWith(expectedInput(), expect.anything());
    expect(pressable("Enviando convite…").props.disabled).toBe(true);
    expect(pressable("Cancelar").props.disabled).toBe(true);
    expect(form().disabled).toBe(true);
    expect(isGestureEnabled()).toBe(false);
    expect(texts()).not.toContain("Convite enviado!");

    // Nem a edição nem o voltar do aparelho valem durante o envio.
    await act(async () => {
      form().onChange("email", "outro@exemplo.com");
      mockSession.back();
    });
    expect(form().values.email).toBe("Novo@Exemplo.com");
    expect(openDialogs()).toEqual([]);
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () =>
      finish({
        email: "novo@exemplo.com",
        admissionDate: "2026-10-14",
        officialLink: { property, sector, jobTitle },
      }),
    );
    expect(hasForm()).toBe(false);
    expect(isGestureEnabled()).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Convite enviado!",
        "Enviamos o e-mail para novo@exemplo.com: o convite e a senha temporária de primeiro acesso. Quando ele concluir o cadastro, o acesso será liberado.",
        property.name,
        sector.name,
        jobTitle.name,
        "14/10/2026",
      ]),
    );
    expect(texts()).not.toContain("Convidar colaborador");
  });

  it("\"Convidar outro colaborador\" reabre o formulário vazio", async () => {
    await render();
    await fill();
    await press("Enviar convite");
    await press("Convidar outro colaborador");

    expect(form().values).toEqual({
      email: "",
      propertyId: "",
      sectorId: "",
      jobTitleId: "",
      admissionDate: "",
    });
  });

  it("\"Voltar para usuários\" volta à lista", async () => {
    await render();
    await fill();
    await press("Enviar convite");
    await press("Voltar para usuários");

    expect(router.replace).toHaveBeenCalledWith("/users");
  });
});

describe("falha no envio (cenário 2.8)", () => {
  it("indisponível: mantém os dados, e \"Tentar novamente\" repete sem pedir a confirmação de novo", async () => {
    await render();
    await fill({ admissionDate: LAST_YEAR });
    failWith("SERVICE_UNAVAILABLE", 503);
    await press("Enviar convite");
    await press("Confirmar e enviar");

    expect(texts()).toContain("Não foi possível enviar o convite");
    expect(texts()).toContain(NOT_SENT);
    expect(texts()).not.toContain("Convite enviado!");
    expect(form().values.email).toBe("Novo@Exemplo.com");
    expect(pressable("Enviar convite").props.disabled).toBe(false);

    await press("Tentar novamente");
    expect(openDialogs()).toEqual([]);
    expect(inviteUser).toHaveBeenCalledTimes(2);
    expect(inviteUser.mock.calls[1][0]).toEqual(inviteUser.mock.calls[0][0]);
    expect(texts()).toContain("Convite enviado!");
  });

  it("sem internet: mostra a faixa, desabilita \"Enviar convite\" e repete pela faixa", async () => {
    await render();
    await fill();
    failWith("NETWORK_ERROR", 0);
    await press("Enviar convite");

    expect(texts()).toContain(`Sem internet. ${NOT_SENT}`);
    expect(texts()).not.toContain("Não foi possível enviar o convite");
    expect(pressable("Enviar convite").props.disabled).toBe(true);
    expect(pressable("Cancelar").props.disabled).toBe(false);

    await press("Tentar novamente");
    expect(inviteUser).toHaveBeenCalledTimes(2);
    expect(inviteUser.mock.calls[1][0]).toEqual(expectedInput());
    expect(texts()).toContain("Convite enviado!");
  });

  it("com os dados editados depois da falha, \"Tentar novamente\" valida e confirma de novo", async () => {
    await render();
    await fill();
    failWith("SERVICE_UNAVAILABLE", 503);
    await press("Enviar convite");

    await act(async () => form().onChange("admissionDate", LAST_YEAR));
    await press("Tentar novamente");
    expect(openDialogs()).toEqual([YEAR_TITLE]);
    expect(inviteUser).toHaveBeenCalledTimes(1);
  });
});

// FR-012 e DEC-105 q1: o convite não tem rascunho, então sair apaga tudo.
describe("sair com alterações (cenário 2.10)", () => {
  it.each([
    ["\"Cancelar\"", () => press("Cancelar")],
    ["\"Voltar\"", () => press("Voltar")],
    ["o voltar do aparelho", () => act(async () => void mockSession.back())],
  ])("%s pede a confirmação do USR 15.21", async (_, leave) => {
    await render();
    await act(async () => form().onChange("email", "novo"));
    await leave();

    expect(openDialogs()).toEqual([DISCARD_TITLE]);
    expect(texts()).toContain(
      "Você fez alterações que ainda não foram salvas no convite. Se sair agora, elas serão perdidas.",
    );
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("\"Continuar editando\" mantém os dados, e \"Sim, descartar\" sai", async () => {
    await render();
    await act(async () => form().onChange("email", "novo"));
    await press("Cancelar");
    await press("Continuar editando");
    expect(openDialogs()).toEqual([]);
    expect(form().values.email).toBe("novo");
    expect(router.replace).not.toHaveBeenCalled();

    await press("Cancelar");
    await press("Sim, descartar");
    expect(router.replace).toHaveBeenCalledWith("/users");
  });

  // O gesto sai sem passar pelo pop-up (research D17).
  it("com alterações, desliga o gesto de voltar; sem alterações, religa", async () => {
    await render();
    expect(isGestureEnabled()).toBe(true);

    await act(async () => form().onChange("email", "novo"));
    expect(isGestureEnabled()).toBe(false);

    await act(async () => form().onChange("email", ""));
    expect(isGestureEnabled()).toBe(true);
  });

  it("sem alterações, sai direto", async () => {
    await render();
    await press("Cancelar");

    expect(openDialogs()).toEqual([]);
    expect(router.replace).toHaveBeenCalledWith("/users");
  });
});

describe("sem permissão (cenário 2.11, FR-024)", () => {
  const MESSAGE =
    "Você não tem permissão para convidar colaboradores. Fale com o administrador do SURA.";

  it("sem a permissão de convite, só o aviso aparece, e \"Entendi\" volta à lista", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.USERS_READ }]);
    await render();

    expect(hasForm()).toBe(false);
    expect(openDialogs()).toEqual([FORBIDDEN_TITLE]);
    expect(texts()).toContain(MESSAGE);
    expect(JSON.stringify(texts())).not.toContain("users.");

    await press("Entendi");
    expect(router.replace).toHaveBeenCalledWith("/users");
  });

  it("com a recusa do servidor, mantém o formulário e os dados", async () => {
    await render();
    await fill();
    failWith("FORBIDDEN", 403);
    await press("Enviar convite");

    expect(openDialogs()).toEqual([FORBIDDEN_TITLE]);
    expect(texts()).toContain(MESSAGE);
    expect(JSON.stringify(texts())).not.toContain("users.");

    await press("Entendi");
    expect(openDialogs()).toEqual([]);
    expect(form().values.email).toBe("Novo@Exemplo.com");
    expect(router.replace).not.toHaveBeenCalled();
  });
});
