// Tela da reativação sobre o mock de cliente (SPEC-016, cenários 1.1 e 2.1 a
// 2.5; USR 16.04, 16.05 e 16.07 a 16.16).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null, back: null, focus: null, canGoBack: false };

jest.mock("expo-crypto", () => {
  let count = 0;
  return { randomUUID: jest.fn(() => `chave-${(count += 1)}`) };
});
jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    Stack: { Screen: () => null },
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      canGoBack: () => mockSession.canGoBack,
    },
    useLocalSearchParams: () => ({ id: mockSession.userId }),
    // Guarda o efeito de foco da tela, para simular a ida e a volta; os das
    // consultas, que não recarregam no foco, não têm limpeza.
    useFocusEffect: (effect) =>
      useEffect(() => {
        const focus = { effect, cleanup: effect() };
        if (focus.cleanup) mockSession.focus = focus;
        return () => focus.cleanup?.();
      }, [effect]),
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => (handler) => {
  mockSession.back = handler;
});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const { Stack, router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const Icon = require("@/components/ui/Icon").default;
const SelectField = require("@/components/ui/SelectField").default;
const LockedField = require("@/features/users/components/LockedField").default;
const ReactivationForm = require("@/features/users/components/ReactivationForm").default;
const { clearTaskNotice, currentTaskNotice } = require("@/features/tasks/task-notice");
const permissionsService = require("@/services/permissions/permissions-service");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const ReactivateUserScreen = require("../../../app/users/[id]/reactivate").default;

const NAME = "Fábio Siqueira";
const CONFIRM_TITLE = `Reativar ${NAME}?`;
const DISCARD_TITLE = "Descartar alterações?";
const NOTICE = `O acesso de ${NAME} foi reativado. A senha temporária foi enviada por e-mail.`;
const ADMIN = { roles: ["admin"], userId: "admin" };

let renderer;
let fabioId;
let property;
let sector;
let jobTitle;
let reactivateUser;

async function render() {
  await act(async () => {
    renderer = create(React.createElement(ReactivateUserScreen));
  });
  await act(async () => {});
}

const texts = () =>
  renderer.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));
const form = () => renderer.root.findByType(ReactivationForm).props;
const hasForm = () => renderer.root.findAllByType(ReactivationForm).length > 0;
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
const isGestureEnabled = () =>
  renderer.root.findByType(Stack.Screen).props.options.gestureEnabled;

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

async function change(field, value) {
  await act(async () => form().onChange(field, value));
}

async function fill() {
  await change("propertyId", property.id);
  await change("sectorId", sector.id);
  await change("jobTitleId", jobTitle.id);
}

async function confirm() {
  await press("Reativar usuário");
  await press("Sim, reativar");
}

/** Envio que só responde quando o teste mandar. */
function holdReactivation() {
  const held = {};
  reactivateUser.mockImplementationOnce(
    () =>
      new Promise((resolve, reject) => {
        held.resolve = resolve;
        held.reject = reject;
      }),
  );
  return held;
}

const apiError = (code, status, details) => Object.assign(new Error(code), { code, status, details });

beforeEach(async () => {
  mockSession.user = { id: "admin", roles: ["admin"] };
  mockSession.canGoBack = false;
  const { items } = await usersService.listUsers(
    { pageSize: 100, filters: { status: "inactive" } },
    ADMIN,
  );
  fabioId = items.find((user) => user.name === NAME).id;
  mockSession.userId = fabioId;

  const { properties } = await usersService.getReactivationOptions(ADMIN);
  property = properties.find((item) => item.id === "property-4");
  sector = property.sectors.find((item) => item.name === "Governança");
  jobTitle = sector.jobTitles.find((item) => item.id === "job-title-camareira");
  reactivateUser = jest.spyOn(usersService, "reactivateUser");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
  clearTaskNotice();
  resetUsersMock();
});

describe("reativar um usuário inativo (cenário 1.1)", () => {
  it("passa pelo USR 16.04, 16.05, 16.07, 16.08 e 16.09, nessa ordem", async () => {
    await render();

    // USR 16.04.
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Reativar usuário",
        `Escolha onde ${NAME} vai trabalhar.`,
        "Etapa única",
        "cerca de 1 min",
        "Inativo",
        "Onde vai trabalhar",
        "Selecione a propriedade",
        "Selecione o setor",
        "Selecione o cargo",
        "Ao reativar, enviamos uma nova senha temporária para fabio.siqueira@redeandrade.com.br. A senha antiga não volta a valer.",
      ]),
    );

    // USR 16.05.
    await fill();
    expect(texts()).toEqual(expect.arrayContaining([property.name, "Governança", "Camareira"]));

    // USR 16.07: nada é enviado antes da confirmação.
    await press("Reativar usuário");
    expect(openDialogs()).toEqual([CONFIRM_TITLE]);
    // Ícone de 32 num círculo de 64.
    expect(dialogIcon()).toEqual({
      name: "refresh",
      size: 32,
      color: "#4A45C0",
      circle: { width: 64, height: 64, borderRadius: 32, backgroundColor: "#F1F0FF" },
    });
    expect(texts()).toContain(
      `O usuário volta a ter acesso como Camareira no setor Governança, na propriedade ${property.name}. Uma nova senha temporária será enviada por e-mail.`,
    );
    expect(reactivateUser).not.toHaveBeenCalled();

    // USR 16.08.
    const held = holdReactivation();
    await press("Sim, reativar");
    expect(openDialogs()).toEqual([]);
    expect(texts()).toContain("Reativando…");
    expect(form().disabled).toBe(true);
    expect(currentTaskNotice()).toBeNull();
    expect(router.replace).not.toHaveBeenCalled();

    // USR 16.09: só depois do 200, de volta ao detalhe.
    await act(async () => held.resolve({}));
    expect(currentTaskNotice()).toBe(NOTICE);
    expect(router.replace).toHaveBeenCalledTimes(1);
    expect(router.replace).toHaveBeenCalledWith(`/users/${fabioId}`);
  });

  it("envia o vínculo e a chave da confirmação, e o detalhe passa a mostrar só o vínculo novo", async () => {
    await render();
    await fill();
    await confirm();

    expect(reactivateUser).toHaveBeenCalledWith(
      fabioId,
      {
        officialLink: { propertyId: property.id, sectorId: sector.id, jobTitleId: jobTitle.id },
      },
      expect.stringMatching(/^chave-\d+$/),
      { roles: ["admin"], userId: "admin" },
    );
    const user = await usersService.getUser(fabioId, ADMIN);
    expect(user).toMatchObject({ status: "active", officialLink: { sector: { name: "Governança" } } });
    expect(user).not.toHaveProperty("inactivationReason");
  });

  it("sem \"users.personalData.read\", o aviso mostra o e-mail mascarado", async () => {
    mockSession.user = { id: "r", roles: ["reativador"] };
    await render();

    expect(texts()).toContain(
      "Ao reativar, enviamos uma nova senha temporária para f***@redeandrade.com.br. A senha antiga não volta a valer.",
    );
  });

  it("\"Reativando…\" bloqueia o segundo toque, a edição e a saída", async () => {
    await render();
    await fill();
    await press("Reativar usuário");
    const held = holdReactivation();
    const yes = pressable("Sim, reativar").props.onPress;
    await act(async () => {
      yes();
      yes();
    });

    await change("jobTitleId", "outro");
    await act(async () => mockSession.back());
    for (const label of ["Reativando…", "Cancelar"]) {
      expect(
        renderer.root.findAllByType(Button).find((node) => node.props.label === label).props.disabled,
      ).toBe(true);
    }
    expect(isGestureEnabled()).toBe(false);
    expect(openDialogs()).toEqual([]);
    expect(form().form.jobTitleId).toBe(jobTitle.id);
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () => held.resolve({}));
    expect(reactivateUser).toHaveBeenCalledTimes(1);
    expect(router.replace).toHaveBeenCalledTimes(1);
  });

  it("\"Revisar\" fecha a confirmação sem enviar e mantém o que foi escolhido", async () => {
    await render();
    await fill();
    await press("Reativar usuário");
    await press("Revisar");

    expect(openDialogs()).toEqual([]);
    expect(reactivateUser).not.toHaveBeenCalled();
    expect(form().form).toMatchObject({ jobTitleId: jobTitle.id, idempotencyKey: null });
  });

  it("com campo por preencher, não pede a confirmação (USR 16.10)", async () => {
    await render();
    await press("Reativar usuário");

    expect(openDialogs()).toEqual([]);
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Escolha onde a pessoa vai trabalhar para reativar.",
        "Escolha a propriedade.",
        "Escolha o setor.",
        "Escolha o cargo.",
      ]),
    );
  });
});

describe("inativado antes de concluir o autocadastro (cenário 1.5)", () => {
  beforeEach(async () => {
    const { items } = await usersService.listUsers({ search: "debora.campos@gmail.com" }, ADMIN);
    mockSession.userId = items[0].id;
    await usersService.inactivateUser(items[0].id, { reason: "Desligamento" }, ADMIN);
  });

  it("reativa com o aviso sem o nome, e o usuário volta com o cadastro pendente", async () => {
    await render();
    await fill();
    await confirm();

    expect(currentTaskNotice()).toBe(
      "O acesso do usuário foi reativado. A senha temporária foi enviada por e-mail.",
    );
    expect(await usersService.getUser(mockSession.userId, ADMIN)).toMatchObject({
      status: "registration_pending",
    });
  });

  it("se já foi reativado, não diz que está ativo", async () => {
    await render();
    await fill();
    reactivateUser.mockRejectedValueOnce(apiError("USER_INVALID_STATE", 409));
    await confirm();

    expect(openDialogs()).toEqual(["Ação indisponível"]);
    expect(texts()).toContain("Esta ação não está disponível para a situação atual do usuário.");
    expect(texts().filter((text) => /já está ativo/.test(text))).toEqual([]);

    await press("Voltar aos detalhes");
    expect(router.replace).toHaveBeenCalledWith(`/users/${mockSession.userId}`);
  });
});

describe("sair do formulário (cenário 1.1, USR 16.14)", () => {
  it("com algo escolhido, pede para descartar, também no voltar do Android e no gesto do iOS", async () => {
    await render();
    expect(isGestureEnabled()).toBe(true);
    await change("propertyId", property.id);
    expect(isGestureEnabled()).toBe(false);

    await act(async () => mockSession.back());
    expect(openDialogs()).toEqual([DISCARD_TITLE]);
    expect(texts()).toContain("O que você escolheu será perdido.");
    await press("Continuar editando");
    expect(openDialogs()).toEqual([]);
    expect(router.replace).not.toHaveBeenCalled();

    await press("Cancelar");
    await press("Sim, descartar");
    expect(router.replace).toHaveBeenCalledTimes(1);
    expect(router.replace).toHaveBeenCalledWith(`/users/${fabioId}`);
  });

  it("sem nada escolhido, sai direto", async () => {
    await render();
    await press("Cancelar");

    expect(openDialogs()).toEqual([]);
    expect(router.replace).toHaveBeenCalledWith(`/users/${fabioId}`);
  });
});

describe("resposta que chega fora de hora (cenário 1.1)", () => {
  it("com a tela já fechada, não navega nem mostra o aviso", async () => {
    mockSession.canGoBack = true;
    await render();
    await fill();
    const held = holdReactivation();
    await confirm();
    act(() => renderer.unmount());
    await act(async () => held.resolve({}));

    expect(router.back).not.toHaveBeenCalled();
    expect(currentTaskNotice()).toBeNull();
  });

  it("com outra tela por cima, espera a volta e sai uma vez só", async () => {
    mockSession.canGoBack = true;
    await render();
    await fill();
    const held = holdReactivation();
    await confirm();
    act(() => mockSession.focus.cleanup());
    await act(async () => held.resolve({}));
    expect(router.back).not.toHaveBeenCalled();

    await act(async () => {
      mockSession.focus.cleanup = mockSession.focus.effect();
    });
    expect(router.back).toHaveBeenCalledTimes(1);
    expect(currentTaskNotice()).toBe(NOTICE);
  });
});

describe("sessão renovada com a tela aberta (cenário 1.1)", () => {
  it("não recarrega nem apaga o que foi escolhido, e mantém a chave", async () => {
    const getUser = jest.spyOn(usersService, "getUser");
    const getOptions = jest.spyOn(usersService, "getReactivationOptions");
    await render();
    await fill();
    reactivateUser.mockRejectedValueOnce(apiError("SERVICE_UNAVAILABLE", 503));
    await confirm();
    const key = form().form.idempotencyKey;

    mockSession.user = { id: "admin", roles: ["admin"] };
    await act(async () => renderer.update(React.createElement(ReactivateUserScreen)));

    expect(getUser).toHaveBeenCalledTimes(1);
    expect(getOptions).toHaveBeenCalledTimes(1);
    expect(key).toBeTruthy();
    expect(form().form).toMatchObject({ jobTitleId: jobTitle.id, idempotencyKey: key });
  });
});

/** Recusa do servidor no próximo envio. */
const failWith = (code, status, details) =>
  reactivateUser.mockRejectedValueOnce(apiError(code, status, details));
const sentKeys = () => reactivateUser.mock.calls.map((call) => call[2]);
const getFabio = () => usersService.getUser(fabioId, ADMIN);

/** Nada aparece como concluído, e o que foi escolhido continua na tela. */
function expectNotReactivated() {
  expect(currentTaskNotice()).toBeNull();
  expect(router.replace).not.toHaveBeenCalled();
  expect(form().disabled).toBe(false);
  expect(form().form).toMatchObject({
    propertyId: property.id,
    sectorId: sector.id,
    jobTitleId: jobTitle.id,
  });
}

describe("usuário que não está inativo (cenário 2.1, USR 16.12)", () => {
  it("avisa que já está ativo e volta ao detalhe, sem pedir para descartar", async () => {
    await render();
    await fill();
    failWith("USER_INVALID_STATE", 409);
    await confirm();

    expect(openDialogs()).toEqual(["Este usuário já está ativo"]);
    expect(texts()).toContain(`O acesso de ${NAME} já está ativo. Nada foi alterado.`);
    expect(pressable("Tentar novamente")).toBeUndefined();
    expectNotReactivated();

    await press("Voltar aos detalhes");
    expect(openDialogs()).toEqual([]);
    expect(router.replace).toHaveBeenCalledTimes(1);
    expect(router.replace).toHaveBeenCalledWith(`/users/${fabioId}`);
  });
});

describe("vínculo recusado (cenário 2.2, USR 16.11)", () => {
  it.each([
    ["propertyId", () => "Escolha a propriedade."],
    ["sectorId", () => `Este setor não está ativo na propriedade ${property.name}. Escolha outro.`],
    ["jobTitleId", () => "Este cargo não faz parte do setor Governança. Escolha outro."],
  ])("`%s`: a mensagem vai ao campo, sem pop-up nem aviso geral", async (field, message) => {
    await render();
    await fill();
    failWith("VALIDATION_ERROR", 400, { field });
    await confirm();

    expect(Object.keys(form().errors)).toEqual([field]);
    expect(texts()).toContain(message());
    expect(texts()).not.toContain("Escolha onde a pessoa vai trabalhar para reativar.");
    expect(openDialogs()).toEqual([]);
    expectNotReactivated();
  });

  it("cargo sem perfil: o texto do convite no campo Cargo, e o usuário continua inativo (DEC-108 q2)", async () => {
    await render();
    await fill();
    await change("jobTitleId", "job-title-sem-perfil");
    await confirm();

    expect(Object.keys(form().errors)).toEqual(["jobTitleId"]);
    expect(texts()).toContain(
      "Este cargo ainda não tem perfil e não pode receber convites. Escolha outro cargo ou vincule perfis a ele em Vínculos → Cargos.",
    );
    expect(openDialogs()).toEqual([]);
    expect(await getFabio()).toMatchObject({ status: "inactive" });

    await press("Vincular perfis ao cargo");
    expect(router.push).toHaveBeenCalledWith("/links/job-titles/job-title-sem-perfil");

    await change("jobTitleId", jobTitle.id);
    expect(form().errors).toEqual({});
    expect(pressable("Vincular perfis ao cargo")).toBeUndefined();
  });

  it("cargo sem perfil: sem poder gravar os perfis do cargo, não há o link", async () => {
    mockSession.user = { id: "r", roles: ["reativador"] };
    await render();
    await fill();
    failWith("JOB_TITLE_WITHOUT_ROLES", 409);
    await confirm();

    expect(Object.keys(form().errors)).toEqual(["jobTitleId"]);
    expect(pressable("Vincular perfis ao cargo")).toBeUndefined();
  });
});

describe("sem permissão (cenário 2.3, USR 16.15)", () => {
  const TITLE = "Ação não disponível";
  const DESCRIPTION =
    "Você não tem permissão para reativar usuários. Fale com o administrador do SURA.";

  it("recusa no envio: mostra o pop-up, recarrega as permissões e sai, sem o nome técnico", async () => {
    const getGrants = jest.spyOn(permissionsService, "getUserGrants");
    await render();
    await fill();
    expect(getGrants).toHaveBeenCalledTimes(1);
    getGrants.mockResolvedValue([{ code: "users.users.read" }]);
    failWith("FORBIDDEN", 403, { requiredPermission: "users.users.reactivate" });
    await confirm();

    expect(getGrants).toHaveBeenCalledTimes(2);
    expect(openDialogs()).toEqual([TITLE]);
    expect(texts()).toContain(DESCRIPTION);
    expect(texts().join(" ")).not.toContain("users.users");
    expect(hasForm()).toBe(false);
    expect(currentTaskNotice()).toBeNull();

    await press("Entendi");
    expect(router.replace).toHaveBeenCalledTimes(1);
    expect(router.replace).toHaveBeenCalledWith(`/users/${fabioId}`);
  });

  it("com a permissão ainda valendo, \"Entendi\" volta ao formulário preenchido", async () => {
    await render();
    await fill();
    failWith("FORBIDDEN", 403);
    await confirm();
    await press("Entendi");

    expect(openDialogs()).toEqual([]);
    expectNotReactivated();
  });

  it("quem abre a tela sem a permissão vê o mesmo pop-up e sai", async () => {
    const getOptions = jest.spyOn(usersService, "getReactivationOptions");
    mockSession.user = { id: "l", roles: ["leitor"] };
    await render();

    expect(openDialogs()).toEqual([TITLE]);
    expect(texts()).toContain(DESCRIPTION);
    expect(hasForm()).toBe(false);
    expect(pressable("Reativar usuário")).toBeUndefined();
    expect(getOptions).not.toHaveBeenCalled();

    await press("Entendi");
    expect(router.replace).toHaveBeenCalledWith(`/users/${fabioId}`);
  });
});

describe("serviço indisponível (cenário 2.4, USR 16.13)", () => {
  const TITLE = "Não foi possível concluir agora";

  it("\"Tentar novamente\" repete o mesmo envio, com a mesma chave e sem nova confirmação", async () => {
    await render();
    await fill();
    failWith("SERVICE_UNAVAILABLE", 503);
    await confirm();

    expect(openDialogs()).toEqual([TITLE]);
    expect(texts()).toContain(
      `A reativação não foi concluída e o acesso de ${NAME} continua inativo. Você pode tentar novamente sem problema.`,
    );
    expectNotReactivated();
    expect(await getFabio()).toMatchObject({ status: "inactive" });

    await press("Tentar novamente");
    expect(openDialogs()).toEqual([]);
    expect(reactivateUser).toHaveBeenCalledTimes(2);
    expect(reactivateUser.mock.calls[1]).toEqual(reactivateUser.mock.calls[0]);
    expect(currentTaskNotice()).toBe(NOTICE);
    expect(await getFabio()).toMatchObject({ status: "active" });
  });

  it("o toque duplo em \"Tentar novamente\" envia uma vez só", async () => {
    await render();
    await fill();
    failWith("SERVICE_UNAVAILABLE", 503);
    await confirm();

    const held = holdReactivation();
    const retry = pressable("Tentar novamente").props.onPress;
    await act(async () => {
      retry();
      retry();
    });
    expect(openDialogs()).toEqual([]);
    expect(texts()).toContain("Reativando…");
    expect(reactivateUser).toHaveBeenCalledTimes(2);

    await act(async () => held.resolve({}));
    expect(reactivateUser).toHaveBeenCalledTimes(2);
    expect(router.replace).toHaveBeenCalledTimes(1);
  });

  it("\"Fechar\" mantém a chave até uma edição", async () => {
    await render();
    await fill();
    failWith("SERVICE_UNAVAILABLE", 503);
    failWith("SERVICE_UNAVAILABLE", 503);
    await confirm();
    await press("Fechar");
    expect(openDialogs()).toEqual([]);
    expectNotReactivated();
    await confirm();
    await press("Fechar");

    const governess = sector.jobTitles.find((item) => item.name === "Governanta");
    await change("jobTitleId", governess.id);
    await confirm();

    const keys = sentKeys();
    expect(keys[1]).toBe(keys[0]);
    expect(keys[2]).not.toBe(keys[0]);
  });

  it("só depois de `IDEMPOTENCY_KEY_REUSED` a repetição usa uma chave nova", async () => {
    await render();
    await fill();
    failWith("IDEMPOTENCY_KEY_REUSED", 409);
    failWith("SERVICE_UNAVAILABLE", 503);
    await confirm();
    expect(openDialogs()).toEqual([TITLE]);
    await press("Tentar novamente");
    await press("Tentar novamente");

    const keys = sentKeys();
    expect(keys).toHaveLength(3);
    expect(keys[1]).not.toBe(keys[0]);
    expect(keys[2]).toBe(keys[1]);
    expect(reactivateUser.mock.calls[1][1]).toEqual(reactivateUser.mock.calls[0][1]);
  });

  it("com outra tela por cima, o pop-up espera a volta", async () => {
    await render();
    await fill();
    const held = holdReactivation();
    await confirm();
    act(() => mockSession.focus.cleanup());
    await act(async () => held.reject(apiError("SERVICE_UNAVAILABLE", 503)));
    expect(openDialogs()).toEqual([]);

    await act(async () => {
      mockSession.focus.cleanup = mockSession.focus.effect();
    });
    expect(openDialogs()).toEqual([TITLE]);
  });
});

describe("sem conexão (cenário 2.4, USR 16.16)", () => {
  const MESSAGE = "Você precisa de internet para reativar. Nada foi enviado.";
  const isSendDisabled = () =>
    renderer.root.findAllByType(Button).find((node) => node.props.label === "Reativar usuário")
      .props.disabled;

  it("mostra a faixa, bloqueia \"Reativar usuário\" e não registra nada", async () => {
    await render();
    await fill();
    failWith("NETWORK_ERROR", 0);
    await confirm();

    expect(texts()).toContain(MESSAGE);
    expect(openDialogs()).toEqual([]);
    expect(isSendDisabled()).toBe(true);
    expectNotReactivated();
    expect(await getFabio()).toMatchObject({ status: "inactive" });
  });

  it("sem edição, \"Tentar novamente\" repete com a mesma chave, uma vez por toque duplo", async () => {
    await render();
    await fill();
    failWith("NETWORK_ERROR", 0);
    await confirm();

    const held = holdReactivation();
    const retry = pressable("Tentar novamente").props.onPress;
    await act(async () => {
      retry();
      retry();
    });
    expect(texts()).not.toContain(MESSAGE);
    expect(openDialogs()).toEqual([]);
    expect(reactivateUser).toHaveBeenCalledTimes(2);
    expect(reactivateUser.mock.calls[1]).toEqual(reactivateUser.mock.calls[0]);

    await act(async () => held.resolve({}));
    expect(currentTaskNotice()).toBe(NOTICE);
  });

  it("com edição, é um envio novo: confere os campos e pede a confirmação", async () => {
    await render();
    await fill();
    failWith("NETWORK_ERROR", 0);
    await confirm();

    await change("sectorId", "");
    await press("Tentar novamente");
    expect(texts()).toEqual(expect.arrayContaining(["Escolha o setor.", "Escolha o cargo."]));
    expect(openDialogs()).toEqual([]);

    await change("sectorId", sector.id);
    await change("jobTitleId", jobTitle.id);
    await press("Tentar novamente");
    expect(openDialogs()).toEqual([CONFIRM_TITLE]);
    expect(reactivateUser).toHaveBeenCalledTimes(1);

    await press("Sim, reativar");
    expect(reactivateUser).toHaveBeenCalledTimes(2);
    expect(sentKeys()[1]).not.toBe(sentKeys()[0]);
  });
});

describe("sem escopo (cenário 2.5, FR-015)", () => {
  it("propriedade, setor e cargo ficam livres, com a estrutura inteira nas opções", async () => {
    mockSession.user = { id: "r", roles: ["reativador"] };
    const { properties } = await usersService.getReactivationOptions(ADMIN);
    await render();

    const fields = renderer.root.findAllByType(SelectField);
    expect(fields.map((field) => field.props.label)).toEqual(["Propriedade", "Setor", "Cargo"]);
    expect(renderer.root.findAllByType(LockedField)).toHaveLength(0);
    expect(fields[0].props.options.map((option) => option.value)).toEqual(
      properties.map((item) => item.id),
    );

    await fill();
    await confirm();
    expect(currentTaskNotice()).toBe(NOTICE);
  });
});

describe("usuário que não existe mais (USR 15.42)", () => {
  it("mostra o estado de não encontrado, no lugar do formulário", async () => {
    await render();
    await fill();
    failWith("USER_NOT_FOUND", 404);
    await confirm();

    expect(hasForm()).toBe(false);
    expect(openDialogs()).toEqual([]);
    expect(texts()).toContain("Usuário não encontrado");
  });
});

describe("carregamento", () => {
  it("a falha das opções mostra o erro com nova tentativa", async () => {
    jest
      .spyOn(usersService, "getReactivationOptions")
      .mockRejectedValueOnce(apiError("SERVICE_UNAVAILABLE", 503));
    await render();
    expect(hasForm()).toBe(false);
    expect(texts()).toContain("Não foi possível carregar o formulário");

    await press("Tentar novamente");
    await act(async () => {});
    expect(hasForm()).toBe(true);
  });

  it("a falha das permissões também, sem parecer falta de acesso", async () => {
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockRejectedValueOnce(apiError("SERVICE_UNAVAILABLE", 503));
    await render();
    expect(texts()).toContain("Não foi possível carregar o usuário");
    expect(openDialogs()).toEqual([]);

    await press("Tentar novamente");
    await act(async () => {});
    expect(hasForm()).toBe(true);
  });
});
