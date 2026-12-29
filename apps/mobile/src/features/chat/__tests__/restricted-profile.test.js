// Perfil restrito sobre o mock de cliente do Chat (SPEC-023, T046 e T063): a
// pessoa restrita na busca de colegas, com o aviso e sem criar conversa (CHAT
// 23.14 e 23.15); a conversa que ficou só leitura (CHAT 23.16); a autorização
// de continuação do lado da pessoa restrita (CHAT 23.17 e 23.18); e a escolha
// de participantes do grupo e do canal manual sem as pessoas restritas (CHAT
// 23.19; ADR-064).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = {};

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
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text, TextInput } = require("react-native");
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const { AuthorizeBanner } = require("@/features/chat/components/RequestParts");
const { GROUP_FAILURE, groupFailureOf } = require("@/features/chat/group-model");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const NewConversationScreen = require("../../../app/chat/new").default;
const RestrictedContactScreen = require("../../../app/chat/restricted").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const AddParticipantsScreen = require("../../../app/chat/[id]/add-participants").default;

const accountOf = (email) => {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);
  return Object.freeze({ id: account.id, roles: [...account.roles] });
};
const ADMIN = accountOf("admin@sura.test");
const HR = accountOf("rh@sura.test");
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const CAMILA_RESTRICTED = "user-11";
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

let renderer;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(Screen, user, params = {}) {
  mockSession.user = user;
  for (const key of Object.keys(mockParams)) delete mockParams[key];
  Object.assign(mockParams, params);
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await settle();
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

async function typeSearch(value) {
  await act(async () => {
    renderer.root.findByType(TextInput).props.onChangeText(value);
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 350));
  });
  await settle();
}

/**
 * Conversa que já existia entre a conta do RH (perfil restrito) e Carlos, sem
 * a autorização: o RH abriu, Carlos aceitou e escreveu antes.
 */
async function oldConversationWithHr() {
  const opened = await chatService.openDirectConversation({ userId: CARLOS.id }, contextOf(HR));
  await chatService.acceptConversationRequest(opened.id, contextOf(CARLOS));
  simulateIncomingMessage(opened.id, CARLOS.id, "Oi, consegue ver minhas férias?");
  return opened.id;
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

describe("busca de colegas (CHAT 23.14 e 23.15)", () => {
  it("a pessoa restrita aparece com o aviso e abre a orientação, sem criar conversa", async () => {
    const open = jest.spyOn(chatService, "openDirectConversation");
    await render(NewConversationScreen, CARLOS);
    await typeSearch("Camila");

    const [row] = renderer.root.findAllByType(ColleagueRow);
    expect(row.props.profile.id).toBe(CAMILA_RESTRICTED);
    expect(row.props.tag).toBe("Contato pela liderança");

    await act(async () => {
      await row.props.onPress(row.props.profile);
    });

    // Quem recusa é o servidor, e nada é criado.
    await expect(open.mock.results[0].value).rejects.toMatchObject({ code: "FORBIDDEN" });
    expect(router.push).toHaveBeenCalledWith(expect.stringMatching(/^\/chat\/restricted\?profile=/));
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("a conversa que já existe com a pessoa restrita abre, sem a orientação (AJUSTE-038)", async () => {
    const id = await oldConversationWithHr();
    await render(NewConversationScreen, CARLOS);
    await typeSearch("Recursos");

    const [row] = renderer.root.findAllByType(ColleagueRow);
    expect(row.props.profile.id).toBe(HR.id);
    expect(row.props.tag).toBe("Contato pela liderança");

    await act(async () => {
      await row.props.onPress(row.props.profile);
    });

    expect(router.replace.mock.calls).toEqual([[`/chat/${id}`]]);
    expect(router.push).not.toHaveBeenCalled();
  });

  it("com a permissão, a pessoa restrita aparece sem o aviso", async () => {
    await render(NewConversationScreen, ADMIN);
    await typeSearch("Camila");

    const [row] = renderer.root.findAllByType(ColleagueRow);
    expect(row.props.tag).toBeUndefined();
  });

  it("a orientação diz para falar com a liderança e não deixa escrever", async () => {
    const profile = { id: CAMILA_RESTRICTED, name: "Camila Barbosa", status: "active", jobTitle: { id: "j", name: "Analista de RH" } };
    await render(RestrictedContactScreen, CARLOS, { profile: JSON.stringify(profile) });

    expect(texts()).toContain("Para falar com Camila, fale com sua liderança");
    expect(texts()).toContain("Sua liderança leva o assunto até Camila.");
    expect(texts()).toContain("Você não pode iniciar conversa com esta pessoa.");
    expect(texts()).toContain("Analista de RH · Recebe mensagens pela liderança");
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);
  });
});

describe("conversas que já existiam (CHAT 23.16 a 23.18)", () => {
  it("do lado de quem não tem a permissão, fica só leitura (cenário 4.3)", async () => {
    const conversationId = await oldConversationWithHr();
    await render(ConversationScreen, CARLOS, { id: conversationId });

    expect(texts()).toContain("Recursos passou a receber mensagens só da liderança.");
    expect(texts()).toContain(
      "Esta conversa ficou só leitura. Você vê o histórico e volta a escrever se a Recursos autorizar.",
    );
    expect(renderer.root.findAllByType(TextInput)).toHaveLength(0);
  });

  it("a pessoa restrita autoriza, e o outro lado volta a escrever (cenário 4.4)", async () => {
    const conversationId = await oldConversationWithHr();
    await render(ConversationScreen, HR, { id: conversationId });

    const banner = renderer.root.findByType(AuthorizeBanner);
    expect(banner.props.message).toBe(
      "Carlos não pode mais escrever nesta conversa. Se você mandar uma mensagem, ele volta a poder escrever.",
    );
    expect(texts()).toContain("Agora você só recebe mensagens da liderança.");

    await act(async () => {
      banner.props.onPress();
    });
    await settle();

    expect(renderer.root.findAllByType(AuthorizeBanner)).toHaveLength(0);
    expect(texts()).toContain("Você autorizou Carlos a continuar esta conversa.");
    expect(texts()).toContain("Continuação autorizada. Carlos já pode escrever.");
    const asCarlos = await chatService.getConversation(conversationId, contextOf(CARLOS));
    expect(asCarlos.viewer.canPublish).toBe(true);
  });
});

describe("escolha de participantes do grupo e do canal manual (CHAT 23.19)", () => {
  it.each([
    ["grupo (cenário 4.1)", IDS.group],
    ["canal manual (cenário 4.7, ADR-064)", IDS.manualChannel],
  ])("pede a busca sem as pessoas restritas e explica por quê: %s", async (_label, id) => {
    const search = jest.spyOn(chatService, "searchChatDirectory");
    await render(AddParticipantsScreen, ADMIN, { id });

    expect(search).toHaveBeenCalledWith(
      expect.objectContaining({ excludeRestricted: true }),
      expect.anything(),
    );
    expect(texts()).toContain(
      "Algumas pessoas só podem ser adicionadas a grupos e canais por quem tem permissão da liderança.",
    );
  });

  it("a recusa do servidor por perfil restrito não fala em criar ou gerenciar canais", () => {
    const refusal = (requiredPermission) =>
      groupFailureOf({ status: 403, code: "FORBIDDEN", details: { requiredPermission } });

    expect(refusal("chat.restrictedProfiles.contact")).toBe(GROUP_FAILURE.RESTRICTED_PROFILE);
    expect(refusal("chat.channels.create")).toBe(GROUP_FAILURE.FORBIDDEN);
  });
});
