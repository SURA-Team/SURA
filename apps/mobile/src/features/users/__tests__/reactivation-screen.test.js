// Tela da reativação sobre o mock de cliente (SPEC-016, cenário 1.1; USR 16.04,
// 16.05, 16.07, 16.08, 16.09 e 16.14).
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
const { Text } = require("react-native");
const { Stack, router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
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

describe("envio recusado", () => {
  it("cenário 2.4: libera o formulário e repete com a mesma chave até uma edição", async () => {
    await render();
    await fill();
    reactivateUser
      .mockRejectedValueOnce(apiError("SERVICE_UNAVAILABLE", 503))
      .mockRejectedValueOnce(apiError("SERVICE_UNAVAILABLE", 503));
    await confirm();
    expect(form().disabled).toBe(false);
    expect(currentTaskNotice()).toBeNull();
    await confirm();

    const governess = sector.jobTitles.find((item) => item.name === "Governanta");
    await change("jobTitleId", governess.id);
    await confirm();

    const keys = reactivateUser.mock.calls.map((call) => call[2]);
    expect(keys[1]).toBe(keys[0]);
    expect(keys[2]).not.toBe(keys[0]);
  });

  it("cenário 2.2: o cargo sem perfil aparece no campo Cargo", async () => {
    await render();
    await fill();
    await change("jobTitleId", "job-title-sem-perfil");
    await confirm();

    expect(Object.keys(form().errors)).toEqual(["jobTitleId"]);
    expect(pressable("Vincular perfis ao cargo")).toBeTruthy();
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("usuário que não existe mais mostra o estado de não encontrado", async () => {
    await render();
    await fill();
    reactivateUser.mockRejectedValueOnce(apiError("USER_NOT_FOUND", 404));
    await confirm();

    expect(hasForm()).toBe(false);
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

    await press("Tentar novamente");
    await act(async () => {});
    expect(hasForm()).toBe(true);
  });

  it("sem \"users.users.reactivate\", não oferece o envio nem consulta as opções", async () => {
    const getOptions = jest.spyOn(usersService, "getReactivationOptions");
    mockSession.user = { id: "l", roles: ["leitor"] };
    await render();

    expect(hasForm()).toBe(false);
    expect(pressable("Reativar usuário")).toBeUndefined();
    expect(getOptions).not.toHaveBeenCalled();
  });
});
