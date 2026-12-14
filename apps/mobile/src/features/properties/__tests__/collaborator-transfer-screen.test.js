// Confirmação, envio, conclusão e volta à lista (SPEC-018, T016 e T035; cenários
// 1.4, 1.5, 1.6 e 3.3; PROP 18.18 a 18.20 e 18.24), sobre os mocks de propriedades e de usuários.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: { id: "user-1", roles: ["admin"] }, params: { id: "property-4" } };
// O que a tela pediu à navegação na última renderização.
const mockNavigation = { preventsRemove: false, gestureEnabled: undefined, hardwareBack: null };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    Stack: {
      Screen: ({ options }) => {
        mockNavigation.gestureEnabled = options.gestureEnabled;
        return null;
      },
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockSession.params,
    usePreventRemove: (prevents) => {
      mockNavigation.preventsRemove = prevents;
    },
  };
});
jest.mock("expo-image", () => ({ Image: "ExpoImage" }));
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/components/layout/KeyboardAwareScrollView", () => {
  const { View } = require("react-native");
  return ({ children }) => require("react").createElement(View, null, children);
});
jest.mock("@/hooks/useHardwareBack", () => (handler) => {
  mockNavigation.hardwareBack = handler;
});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const AppModal = require("@/components/ui/AppModal").default;
const Button = require("@/components/ui/Button").default;
const { ApiRequestError } = require("@/services/http/errors");
const propertiesService = require("@/services/properties/properties-service");
const usersService = require("@/services/users/users-service");
const { resetPropertiesMock } = require("@/services/properties/properties-service.mock");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const CollaboratorsScreen = require("../../../app/properties/[id]/collaborators").default;

const ORIGIN = "property-4";
const DESTINATION = { id: "property-5", name: "Rede Andrade Belém" };
const CARLOS = { id: "user-2", row: "Carlos Menezes, Recepcionista · Recepção" };
const FERNANDA = { id: "user-3", row: "Fernanda Lima, Governanta · Governança" };

let renderer;

/** Deixa as consultas do mock, que esperam um `setTimeout` de 0, responderem. */
async function settle() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 20));
  });
}

async function render() {
  await act(async () => {
    renderer = create(React.createElement(CollaboratorsScreen));
  });
  await settle();
}

function texts() {
  return renderer.root
    .findAll((node) => typeof node.type === "string" && typeof node.props.children === "string")
    .map((node) => node.props.children);
}

function row(label) {
  return renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  )[0];
}

function button(prefix) {
  return renderer.root.findAll(
    (node) => node.type === Button && String(node.props.label).startsWith(prefix),
  )[0];
}

async function press(node) {
  await act(async () => {
    await node.props.onPress();
  });
  await settle();
}

function modal() {
  return renderer.root.findByType(AppModal).props;
}

/** Marca as pessoas, escolhe o destino e abre a confirmação. */
async function openConfirmation(...people) {
  await render();
  for (const { row: label } of people) await press(row(label));
  await press(button("Transferir"));
  await press(row(DESTINATION.name));
  await press(button("Transferir"));
}

/** `transferUser` que espera `answer`, uma chamada por vez. */
function holdTransfers() {
  const calls = [];
  jest.spyOn(usersService, "transferUser").mockImplementation(
    (id, input) => new Promise((resolve, reject) => calls.push({ id, input, resolve, reject })),
  );

  return {
    calls,
    async answer(index, error) {
      await act(async () => {
        if (error) calls[index].reject(error);
        else calls[index].resolve({ user: { id: calls[index].id }, warnings: [] });
      });
    },
  };
}

async function confirm() {
  await act(async () => {
    modal().primaryAction.onPress();
  });
}

beforeEach(() => {
  resetUsersMock();
  resetPropertiesMock();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.clearAllMocks();
});

describe("confirmação (cenário 1.4, FR-005)", () => {
  it("diz quem vai e para onde, e nada é enviado antes de confirmar", async () => {
    const transfer = jest.spyOn(usersService, "transferUser");
    await openConfirmation(CARLOS, FERNANDA);

    expect(modal()).toMatchObject({
      visible: true,
      title: "Transferir 2 colaboradores?",
      description:
        "Carlos Menezes e Fernanda Lima vão para Rede Andrade Belém agora, com o mesmo cargo e setor. Ninguém no destino precisa aprovar.",
    });
    expect(transfer).not.toHaveBeenCalled();

    // "Cancelar" e o voltar do Android fecham o pop-up, e o destino continua.
    await act(async () => modal().onRequestClose());
    expect(modal().visible).toBe(false);
    expect(texts()).toContain("Destino: Rede Andrade Belém");
    expect(transfer).not.toHaveBeenCalled();
  });

  it("com uma pessoa, os textos ficam no singular", async () => {
    await openConfirmation(CARLOS);

    expect(modal().title).toBe("Transferir 1 colaborador?");
    expect(modal().description).toMatch(/^Carlos Menezes vai para Rede Andrade Belém agora/);
  });
});

describe("envio", () => {
  it("envia uma pessoa por vez, na ordem da escolha, e mostra o andamento (PROP 18.19)", async () => {
    const { calls, answer } = holdTransfers();
    await openConfirmation(FERNANDA, CARLOS);
    await confirm();

    expect(calls.map(({ id }) => id)).toEqual([FERNANDA.id]);
    expect(calls[0].input).toEqual({
      propertyId: DESTINATION.id,
      sectorId: "sector-governanca",
      jobTitleId: "job-title-governanta",
      expectedLink: {
        propertyId: ORIGIN,
        sectorId: "sector-governanca",
        jobTitleId: "job-title-governanta",
      },
    });
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Transferindo colaboradores",
        "Transferindo 0 de 2…",
        "0%",
        "Não feche esta tela. Os colaboradores são transferidos um por vez.",
      ]),
    );

    await answer(0);
    expect(calls.map(({ id }) => id)).toEqual([FERNANDA.id, CARLOS.id]);
    expect(texts()).toEqual(expect.arrayContaining(["Transferindo 1 de 2…", "50%"]));
  });

  it("o toque duplo em confirmar faz uma transferência por pessoa", async () => {
    const { calls, answer } = holdTransfers();
    await openConfirmation(CARLOS, FERNANDA);
    const { onPress } = modal().primaryAction;

    // Os dois toques chegam com o mesmo pop-up, antes da nova renderização.
    await act(async () => {
      onPress();
      onPress();
    });
    await answer(0);
    await act(async () => onPress());
    await answer(1);
    // Nem um toque atrasado, depois da conclusão, envia de novo.
    await act(async () => onPress());

    expect(calls.map(({ id }) => id)).toEqual([CARLOS.id, FERNANDA.id]);
    expect(texts()).toContain("Colaboradores transferidos");
  });

  it("nada tira a pessoa da tela durante o envio", async () => {
    const { answer } = holdTransfers();
    await openConfirmation(CARLOS);
    expect(mockNavigation.preventsRemove).toBe(false);
    await confirm();

    // Remoção da rota (menu e gesto), gesto do iOS e voltar do Android.
    expect(mockNavigation.preventsRemove).toBe(true);
    expect(mockNavigation.gestureEnabled).toBe(false);
    await act(async () => {
      expect(mockNavigation.hardwareBack()).toBe(true);
    });
    expect(texts()).toContain("Transferindo colaboradores");
    expect(router.back).not.toHaveBeenCalled();
    expect(router.replace).not.toHaveBeenCalled();
    // E a tela não oferece a volta.
    expect(row("Voltar")).toBeUndefined();
    expect(button("Cancelar")).toBeUndefined();

    await answer(0);
    expect(mockNavigation.preventsRemove).toBe(false);
  });

  it("desmontada no meio, não atualiza estado nem começa a próxima transferência", async () => {
    const consoleError = jest.spyOn(console, "error").mockImplementation(() => {});
    const { calls, answer } = holdTransfers();
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();

    act(() => renderer.unmount());
    renderer = null;
    await answer(0);

    expect(calls.map(({ id }) => id)).toEqual([CARLOS.id]);
    expect(consoleError).not.toHaveBeenCalled();
  });
});

describe("conclusão (cenários 1.5 e 1.6)", () => {
  it("com todos transferidos, mostra o PROP 18.20 e volta para a propriedade", async () => {
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();
    await settle();

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Colaboradores transferidos",
        "Os 2 colaboradores agora estão em Rede Andrade Belém. Onde trabalhavam antes fica no histórico.",
        "TRANSFERIDOS (2)",
        "Carlos Menezes",
        "Agora em Rede Andrade Belém",
      ]),
    );

    await press(button("Voltar para a propriedade"));
    expect(router.replace).toHaveBeenCalledWith(`/properties/${ORIGIN}`);
  });

  it("de volta à lista, os transferidos não aparecem nem continuam marcados", async () => {
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();
    await settle();

    await act(async () => {
      mockNavigation.hardwareBack();
    });
    // Enquanto a lista recarrega, a antiga não aparece.
    expect(texts()).not.toContain("Carlos Menezes");
    await settle();

    expect(texts()).toContain("0 de 3 selecionados");
    expect(texts()).toContain("Otávio Prates");
    expect(texts()).not.toContain("Carlos Menezes");
    expect(texts()).not.toContain("Fernanda Lima");
  });
});

// O conteúdo de cada resultado está em `collaborator-transfer-result.test.js`.
describe("volta à lista depois do resultado", () => {
  function refusal(status, code) {
    return new ApiRequestError("Recusado", { status, code });
  }

  async function goBack() {
    await act(async () => {
      mockNavigation.hardwareBack();
    });
    await settle();
  }

  it("parcial: ficam na lista só os que não foram, com o aviso (cenário 3.3; PROP 18.24)", async () => {
    const transferUser = usersService.transferUser;
    jest
      .spyOn(usersService, "transferUser")
      .mockImplementation((id, ...args) =>
        id === FERNANDA.id
          ? Promise.reject(refusal(403, "FORBIDDEN"))
          : transferUser(id, ...args),
      );
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();
    await settle();
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Parte da transferência não foi feita",
        "1 colaborador foi transferido. Quem não foi continua em Rede Andrade Manaus.",
      ]),
    );

    await goBack();

    expect(texts()).not.toContain("Carlos Menezes");
    expect(texts()).toContain("1 colaborador transferido.");
    // Quem foi recusado continua na lista e marcado; a contagem já é a nova.
    expect(row(FERNANDA.row).props.accessibilityState).toEqual({ checked: true });
    expect(texts()).toContain("1 de 4 selecionado");
    expect(button("Transferir").props.label).toBe("Transferir (1)");
  });

  it("sem conexão na volta, a lista antiga não mostra quem já foi transferido", async () => {
    await openConfirmation(CARLOS, FERNANDA);
    const { answer } = holdTransfers();
    await confirm();
    await answer(0);
    await answer(1, refusal(0, "NETWORK_ERROR"));
    jest
      .spyOn(propertiesService, "listPropertyLinkedUsers")
      .mockRejectedValue(refusal(0, "NETWORK_ERROR"));

    await goBack();

    expect(texts()).not.toContain("Carlos Menezes");
    expect(texts().some((text) => / de 5 /.test(text))).toBe(false);
  });

  it("a mesma seleção pode ser enviada de novo, depois da volta", async () => {
    const { calls, answer } = holdTransfers();
    await openConfirmation(CARLOS);
    await confirm();
    await answer(0, refusal(403, "FORBIDDEN"));
    await goBack();
    // Ninguém foi transferido: sem aviso.
    expect(texts().some((text) => /transferidos?\.$/.test(text))).toBe(false);

    await press(button("Transferir"));
    await press(row(DESTINATION.name));
    await press(button("Transferir"));
    await confirm();
    expect(calls.map(({ id }) => id)).toEqual([CARLOS.id, CARLOS.id]);
  });

  it("desistir de \"Escolher outro destino\" volta à lista recarregada", async () => {
    const { answer } = holdTransfers();
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();
    await answer(0, refusal(400, "VALIDATION_ERROR"));
    await answer(1, refusal(400, "VALIDATION_ERROR"));

    await press(button("Escolher outro destino"));
    expect(texts()).toContain(
      "Escolha a propriedade que vai receber Carlos Menezes e Fernanda Lima.",
    );
    const list = jest.spyOn(propertiesService, "listPropertyLinkedUsers");
    await press(button("Cancelar"));

    expect(list).toHaveBeenCalledTimes(1);
    expect(row(CARLOS.row).props.accessibilityState).toEqual({ checked: true });
    expect(row(FERNANDA.row).props.accessibilityState).toEqual({ checked: true });
  });

  it("se alguém mudou, \"Escolher outro destino\" passa antes pela lista recarregada", async () => {
    const { answer } = holdTransfers();
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();
    await answer(0, refusal(409, "USER_LINK_CHANGED"));
    await answer(1, refusal(400, "VALIDATION_ERROR"));
    const list = jest.spyOn(propertiesService, "listPropertyLinkedUsers");

    await press(button("Escolher outro destino"));
    await settle();

    expect(list).toHaveBeenCalledTimes(1);
    // Carlos mudou: precisa ser conferido e marcado de novo.
    expect(row(CARLOS.row).props.accessibilityState).toEqual({ checked: false });
    expect(row(FERNANDA.row).props.accessibilityState).toEqual({ checked: true });
  });

  it("destino sem o setor: ninguém vai, e a lista continua igual (cenário 5.2)", async () => {
    await render();
    await press(row(CARLOS.row));
    await press(button("Transferir"));
    // Uma sede não tem Recepção. Pela ordem do nome, elas ficam no fim da lista.
    while (button("Mostrar mais")) await press(button("Mostrar mais"));
    await press(row("Sede Curitiba"));
    await press(button("Transferir"));
    await confirm();
    await settle();
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Nenhum colaborador foi transferido",
        "A propriedade de destino não tem o setor deste colaborador.",
      ]),
    );

    await goBack();
    expect(texts()).toContain("1 de 5 selecionado");
    expect(row(CARLOS.row)).toBeDefined();
  });

  it("a nova tentativa também prende a pessoa na tela até terminar", async () => {
    const { calls, answer } = holdTransfers();
    await openConfirmation(CARLOS, FERNANDA);
    await confirm();
    await answer(0);
    await answer(1, refusal(0, "NETWORK_ERROR"));
    expect(mockNavigation.preventsRemove).toBe(false);

    await act(async () => {
      button("Tentar novamente").props.onPress();
    });
    expect(mockNavigation.preventsRemove).toBe(true);
    expect(texts()).toContain("Transferindo 1 de 2…");
    expect(calls.map(({ id }) => id)).toEqual([CARLOS.id, FERNANDA.id, FERNANDA.id]);

    await answer(2);
    expect(texts()).toContain("Colaboradores transferidos");
    expect(mockNavigation.preventsRemove).toBe(false);
  });
});
