// Solicitações sobre o mock de cliente do Chat (SPEC-023, T036 e T052): o
// contador e o cartão na lista principal (CHAT 23.01), as pastas Novas e
// Arquivadas com os estados vazio, preenchido e de erro (CHAT 23.02, 23.04,
// 23.11, 23.12 e 23.21), a busca e o filtro Sede ou Hotel com o vazio e
// "limpar" (CHAT 23.05 e 23.06), e a solicitação aberta: aceitar, arquivar e
// excluir com confirmação e o remetente inativo (CHAT 23.07 a 23.10 e 23.13).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Keyboard, ScrollView, Text, TextInput, View } = require("react-native");
const Button = require("@/components/ui/Button").default;
const {
  FilterPills,
  PillTabs,
  RequestRow,
  RequestSummaryCard,
} = require("@/features/chat/components/RequestParts");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;
const ConversationRequestsScreen = require("../../../app/chat/requests/index").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });

let renderer;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(Screen, user = ADMIN, params = {}) {
  mockSession.user = user;
  Object.assign(mockParams, { id: undefined, ...params });
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await settle();
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const rows = () => renderer.root.findAllByType(RequestRow);
const rowNames = () => rows().map((row) => row.props.request.sender.name);
const buttonWithLabel = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);
const folderTabs = () => renderer.root.findAllByType(PillTabs)[1];

async function press(handler, ...args) {
  await act(async () => {
    handler(...args);
  });
  await settle();
}

async function typeSearch(value) {
  await act(async () => {
    renderer.root.findByType(TextInput).props.onChangeText(value);
  });
  // A busca espera 300 ms depois da última tecla.
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 350));
  });
  await settle();
}

beforeEach(() => {
  resetChatMock();
  router.push.mockClear();
  router.replace.mockClear();
});

afterEach(() => {
  jest.restoreAllMocks();
  renderer?.unmount();
});

describe("lista principal (CHAT 23.01)", () => {
  it("mostra o contador na aba e o cartão com os remetentes, fora das conversas", async () => {
    await render(ConversationListScreen);

    const [tabs] = renderer.root.findAllByType(PillTabs);
    expect(tabs.props.tabs[1]).toMatchObject({ label: "Solicitações", count: 3 });
    const card = renderer.root.findByType(RequestSummaryCard);
    expect(card.props.count).toBe(3);
    expect(texts()).toContain("3 solicitações de conversa");
    expect(texts()).toContain("Marina Souza, Beatriz Rocha e mais 1");

    await press(card.props.onPress);
    expect(router.replace).toHaveBeenCalledWith("/chat/requests");
  });

  it("sem solicitações, não mostra o cartão nem o contador", async () => {
    await render(ConversationListScreen, CARLOS);

    expect(renderer.root.findAllByType(Text).some((node) => node.props.children === "3 solicitações de conversa")).toBe(false);
    const [tabs] = renderer.root.findAllByType(PillTabs);
    expect(tabs.props.tabs[1].count).toBe(0);
  });
});

describe("Solicitações (CHAT 23.02 a 23.06, 23.11, 23.12 e 23.21)", () => {
  it("Novas: preenchida, com cargo, propriedade, trecho e o remetente inativo", async () => {
    await render(ConversationRequestsScreen);

    expect(rowNames()).toEqual(["Marina Souza", "Beatriz Rocha", "Bruno Mendes"]);
    expect(texts()).toContain("Conversas novas chegam aqui primeiro. Aceite para movê-las para Conversas.");
    expect(texts()).toContain("Bruno Mendes (inativo)");
    expect(texts().some((text) => typeof text === "string" && text.startsWith("“Olá! Preciso tirar"))).toBe(
      true,
    );

    await press(rows()[0].props.onPress, rows()[0].props.request);
    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.requestHeadquarters}`);
  });

  it("Arquivadas: o aviso de sem notificação e a solicitação arquivada", async () => {
    await render(ConversationRequestsScreen);

    await press(folderTabs().props.onChange, "archived");

    expect(rowNames()).toEqual(["Larissa Gomes"]);
    expect(texts()).toContain(
      "Mensagens de quem está aqui não geram aviso. Você ainda pode aceitar ou excluir.",
    );
  });

  it("pastas vazias (CHAT 23.04 e 23.12)", async () => {
    await render(ConversationRequestsScreen, CARLOS);

    expect(texts()).toContain("Nenhuma solicitação");
    await press(folderTabs().props.onChange, "archived");
    expect(texts()).toContain("Nenhuma solicitação arquivada");
    // Sem nada na pasta, não há busca nem filtro.
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);
  });

  it("filtro Hotel com a contagem e busca pelo nome (cenários 3.1 e 3.2)", async () => {
    await render(ConversationRequestsScreen);

    await press(renderer.root.findByType(FilterPills).props.onChange, "hotel");
    expect(rowNames()).toEqual(["Beatriz Rocha"]);
    expect(texts()).toContain("1 solicitação de pessoas de hotéis");

    await press(renderer.root.findByType(FilterPills).props.onChange, null);
    await typeSearch("marína");
    expect(rowNames()).toEqual(["Marina Souza"]);
  });

  it("busca e filtro sem resultado: o vazio com limpar (cenário 3.3)", async () => {
    await render(ConversationRequestsScreen);

    await press(renderer.root.findByType(FilterPills).props.onChange, "headquarters");
    await typeSearch("Bea");

    expect(texts()).toContain("Nenhuma solicitação encontrada");
    expect(texts()).toContain("Não há solicitações de “Bea” vindas da Sede.");
    await press(buttonWithLabel("Limpar busca e filtro").props.onPress);
    expect(rowNames()).toHaveLength(3);
  });

  it("com o teclado aberto, a tela rola até o botão de limpar aparecer (cenário 3.3)", async () => {
    const isVisible = jest.spyOn(Keyboard, "isVisible").mockReturnValue(false);
    await render(ConversationRequestsScreen);
    const scrollTo = jest.spyOn(renderer.root.findByType(ScrollView).instance, "scrollTo");
    const tools = renderer.root
      .findAllByType(View)
      .find((node) => node.props.onLayout && node.findAllByType(FilterPills).length > 0);
    await act(async () => {
      tools.props.onLayout({ nativeEvent: { layout: { y: 300 } } });
    });

    // Sem o teclado, o cartão já aparece: nada rola.
    await press(renderer.root.findByType(FilterPills).props.onChange, "headquarters");
    await typeSearch("Bea");
    expect(texts()).toContain("Nenhuma solicitação encontrada");
    expect(scrollTo).not.toHaveBeenCalled();

    isVisible.mockReturnValue(true);
    await typeSearch("Beat");
    await settle();
    expect(scrollTo).toHaveBeenCalledWith({ y: 288, animated: true });
  });

  it("erro ao carregar, com tentar de novo (CHAT 23.21)", async () => {
    jest
      .spyOn(chatService, "listConversationRequests")
      .mockRejectedValueOnce(new ApiRequestError("falha", { status: 500, code: "INTERNAL_ERROR" }));

    await render(ConversationRequestsScreen);

    expect(texts()).toContain("Não foi possível carregar as solicitações");
    expect(texts()).toContain("Confira sua internet e tente novamente.");
    await press(buttonWithLabel("Tentar novamente").props.onPress);
    expect(rowNames()).toHaveLength(3);
  });
});

describe("solicitação aberta (CHAT 23.07 a 23.10 e 23.13)", () => {
  // A tela também tem os pop-ups das mensagens salvas (SPEC-034); vale o aberto.
  const modal = () => renderer.root.findAllByType("AppModal").find((node) => node.props.visible).props;

  async function confirmModal() {
    await act(async () => {
      await modal().primaryAction.onPress();
    });
    await settle();
  }

  it("mostra aceitar, arquivar e excluir no lugar do campo de escrever", async () => {
    await render(ConversationScreen, ADMIN, { id: IDS.requestHeadquarters });

    expect(texts()).toContain(
      "Marina ainda não conversou com você. Ao aceitar, a conversa vai para Conversas e ele passa a ver quando você leu.",
    );
    expect(buttonWithLabel("Aceitar")).toBeTruthy();
    expect(buttonWithLabel("Arquivar")).toBeTruthy();
    expect(buttonWithLabel("Excluir")).toBeTruthy();
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);
  });

  it("aceitar leva a conversa para Conversas e libera o campo (cenário 1.2)", async () => {
    await render(ConversationScreen, ADMIN, { id: IDS.requestHeadquarters });

    await press(buttonWithLabel("Aceitar").props.onPress);

    expect(texts()).toContain("Conversa aceita e movida para Conversas.");
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(1);
    const { items } = await chatService.listConversations({ limit: 100 }, { roles: ADMIN.roles, userId: ADMIN.id });
    expect(items.map((item) => item.id)).toContain(IDS.requestHeadquarters);
  });

  it("excluir pede confirmação e volta para Solicitações (cenário 1.3)", async () => {
    await render(ConversationScreen, ADMIN, { id: IDS.requestHotel });

    await press(buttonWithLabel("Excluir").props.onPress);
    expect(modal()).toMatchObject({
      visible: true,
      title: "Excluir a solicitação de Beatriz Rocha?",
      description:
        "A conversa sai da sua caixa e Beatriz não é avisado. Se ele escrever de novo, ela volta para Solicitações.",
    });
    expect(modal().primaryAction.label).toBe("Sim, excluir");
    await confirmModal();

    expect(router.replace).toHaveBeenCalledWith("/chat/requests");
    const { items } = await chatService.listConversationRequests({}, { roles: ADMIN.roles, userId: ADMIN.id });
    expect(items.map((item) => item.conversationId)).not.toContain(IDS.requestHotel);
  });

  it("arquivar pede confirmação (cenário 1.5)", async () => {
    await render(ConversationScreen, ADMIN, { id: IDS.requestHotel });

    await press(buttonWithLabel("Arquivar").props.onPress);
    expect(modal().title).toBe("Arquivar a solicitação de Beatriz Rocha?");
    await confirmModal();

    const { items } = await chatService.listConversationRequests(
      { folder: "archived" },
      { roles: ADMIN.roles, userId: ADMIN.id },
    );
    expect(items.map((item) => item.conversationId)).toContain(IDS.requestHotel);
  });

  it("em Arquivadas, só aceitar e excluir", async () => {
    await render(ConversationScreen, ADMIN, { id: IDS.requestArchived });

    expect(buttonWithLabel("Aceitar")).toBeTruthy();
    expect(buttonWithLabel("Arquivar")).toBeUndefined();
    expect(buttonWithLabel("Excluir")).toBeTruthy();
  });

  it("remetente inativo: sem aceitar nem responder, só excluir", async () => {
    await render(ConversationScreen, ADMIN, { id: IDS.requestInactive });

    expect(texts()).toContain("Não é possível aceitar nem responder a um colaborador inativado.");
    expect(texts()).toContain("Bruno Mendes foi inativado. Não é possível responder.");
    expect(buttonWithLabel("Aceitar")).toBeUndefined();
    expect(buttonWithLabel("Excluir solicitação")).toBeTruthy();
  });
});
