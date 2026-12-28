// Convites pendentes sobre o mock de cliente (TASK-USER-025, USR 08 revisado):
// barra fixa "Convidar colaborador" e tons dos avisos depois de reenviar e
// cancelar.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const ADMIN = Object.freeze({
  id: "11111111-1111-4111-8111-111111111111",
  roles: ["admin"],
});
const mockSession = { user: ADMIN };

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
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("react-native-safe-area-context", () => ({
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text } = require("react-native");
const Button = require("@/components/ui/Button").default;
const UsersScreenFrame =
  require("@/features/users/components/UsersScreenFrame").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const { ALERT_TONES } = require("@/components/ui/InlineAlert");
const InvitationCard =
  require("@/features/users/components/InvitationCard").default;
const {
  MOCK_ALREADY_ACCEPTED_EMAIL,
} = require("@/services/mocks/fixtures/users-fixtures");
const usersService = require("@/services/users/users-service");
const { resetUsersMock } = require("@/services/users/users-service.mock");
const InvitationsScreen = require("../../../app/users/invitations").default;

let renderer;

async function render(user = ADMIN) {
  mockSession.user = user;
  await act(async () => {
    renderer = create(React.createElement(InvitationsScreen));
  });
}

function cardOf(email) {
  const cards = renderer.root.findAllByType(InvitationCard);
  return (
    cards.find((node) => node.props.invitation.email === email) ?? cards[0]
  ).props;
}

async function resendFirst() {
  const card = cardOf();
  await act(async () => {
    await card.onResend(card.invitation);
  });
}

async function cancel(email) {
  const card = cardOf(email);
  await act(async () => {
    card.onCancel(card.invitation);
  });
  const modal = renderer.root.find(
    (node) =>
      node.props.title === "Cancelar este convite?" && "visible" in node.props,
  );
  await act(async () => {
    await modal.props.primaryAction.onPress();
  });
}

function notice() {
  return renderer.root.findByType(InlineAlert).props;
}

function inviteBar() {
  const { footer } = renderer.root.findByType(UsersScreenFrame).props;
  if (!footer) return null;
  expect(footer.type).toBe(Button);
  return footer.props;
}

afterEach(() => {
  jest.restoreAllMocks();
  router.push.mockClear();
  act(() => renderer?.unmount());
  renderer = null;
  resetUsersMock();
});

describe("avisos depois das ações", () => {
  it("reenviar mostra aviso de sucesso", async () => {
    await render();
    await resendFirst();

    expect(notice()).toMatchObject({
      tone: ALERT_TONES.SUCCESS,
      title: "Convite reenviado",
    });
  });

  it("cancelar mostra aviso informativo", async () => {
    await render();
    await cancel();

    expect(notice()).toMatchObject({
      tone: ALERT_TONES.INFO,
      title: "Convite cancelado",
    });
  });

  it("ação indisponível para a situação mostra aviso de erro", async () => {
    // O convidado deste cenário aceita o convite no meio da operação.
    await render();
    expect(cardOf(MOCK_ALREADY_ACCEPTED_EMAIL).invitation.email).toBe(
      MOCK_ALREADY_ACCEPTED_EMAIL,
    );
    await cancel(MOCK_ALREADY_ACCEPTED_EMAIL);

    expect(notice()).toMatchObject({
      tone: ALERT_TONES.DANGER,
      title: "Esta ação não está disponível para a situação atual do usuário.",
    });
  });
});

// SPEC-020, US3 cenário 4: a ação apareceu, mas o servidor recusou (permissão
// retirada ou convite fora do alcance, pesquisa D8).
describe("recusa do servidor", () => {
  // A tela guarda a função da fachada; o espião fica na implementação do mock.
  const usersMock = require("@/services/users/users-service.mock");

  function forbidden() {
    return Object.assign(new Error("Sem permissão."), { status: 403, code: "FORBIDDEN" });
  }

  it("o 403 do reenvio mostra \"Sem permissão para esta ação\"", async () => {
    jest.spyOn(usersMock, "resendInvitation").mockRejectedValue(forbidden());
    await render();
    await resendFirst();

    expect(notice()).toMatchObject({
      tone: ALERT_TONES.DANGER,
      title: "Sem permissão para esta ação",
    });
  });

  it("o 403 do cancelamento mostra \"Sem permissão para esta ação\"", async () => {
    jest.spyOn(usersMock, "cancelInvitation").mockRejectedValue(forbidden());
    await render();
    await cancel();

    expect(notice()).toMatchObject({
      tone: ALERT_TONES.DANGER,
      title: "Sem permissão para esta ação",
    });
  });
});

describe("barra fixa Convidar colaborador", () => {
  it("fica fixa abaixo da lista e abre o convite", async () => {
    await render();

    expect(inviteBar()).toMatchObject({
      label: "Convidar colaborador",
      iconLeft: "user-plus",
      disabled: false,
    });
    act(() => inviteBar().onPress());
    expect(router.push).toHaveBeenCalledWith("/users/invite");
  });

  it("aparece desabilitada enquanto a lista carrega", async () => {
    // Segura a página da lista; o resumo segue para o mock.
    const original = usersService.listInvitations;
    let releasePage;
    jest
      .spyOn(usersService, "listInvitations")
      .mockImplementation((query, context) =>
        query.pageSize === 1
          ? original(query, context)
          : new Promise((resolve) => {
              releasePage = () => resolve(original(query, context));
            }),
      );
    await render();

    expect(inviteBar().disabled).toBe(true);

    await act(async () => {
      releasePage();
    });
    expect(inviteBar().disabled).toBe(false);
  });

  it("some no estado vazio, que tem o próprio botão", async () => {
    await render({ id: "conta-sem-convites", roles: ["admin"] });

    expect(
      renderer.root
        .findAllByType(Text)
        .some((node) => node.props.children === "Nenhum convite pendente"),
    ).toBe(true);
    expect(inviteBar()).toBeNull();
  });

  it("some sem permissão", async () => {
    await render({ id: "conta-colaborador", roles: ["employee"] });

    expect(inviteBar()).toBeNull();
  });

  it('mostra "Voltar" no topo', async () => {
    await render();

    expect(
      renderer.root
        .findAllByType(Text)
        .some((node) => node.props.children === "Voltar"),
    ).toBe(true);
  });
});
