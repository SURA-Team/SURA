// Quem escreve na conversa, do lado do aplicativo (SPEC-024, T051; história 2):
// o campo de escrever não aparece com `viewer.canPublish` falso ou `readOnly`
// (CHAT 24.08); a recusa 404 de quem acabou de ser removido mostra o aviso e
// tira o campo (caso de borda); a recusa 403 ou 409 diz que a pessoa não pode
// escrever na conversa (T055); e a recusa 401 segue o fluxo de sessão do
// ADR-005 (caso de borda da sessão expirada). A regra vale no servidor
// (constituição, princípio VIII): o aplicativo só mostra o resultado.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
const mockToken = { value: "access-1" };
let mockUuid = 0;

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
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
jest.mock("@/services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => mockToken.value),
}));
jest.mock("@/services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));
jest.mock("expo-crypto", () => ({
  randomUUID: jest.fn(() => {
    mockUuid += 1;
    return `00000000-0000-4000-8000-${String(mockUuid).padStart(12, "0")}`;
  }),
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const {
  setAuthenticationRecoveryHandler,
  setSessionEndedHandler,
} = require("@/services/http/client");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const accountOf = (email) => {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);
  return Object.freeze({ id: account.id, roles: [...account.roles] });
};
const ADMIN = accountOf("admin@sura.test");
const HR = accountOf("rh@sura.test");
const MANAGER = accountOf("gestor@sura.test");
const SECTOR_MANAGER = accountOf("gestor-setor@sura.test");
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const contextOf = (user) => ({ roles: user.roles, userId: user.id });

let renderer;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(user, conversationId) {
  mockSession.user = user;
  mockParams.id = conversationId;
  await act(async () => {
    renderer = create(React.createElement(ConversationScreen));
  });
  await settle();
}

const fields = () => renderer.root.findAllByType(TextInput);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const bubbles = () => renderer.root.findAllByType(MessageBubble);
const lastBubble = () => bubbles()[bubbles().length - 1].props;

async function typeAndSend(text) {
  await act(async () => {
    fields()[0].props.onChangeText(text);
  });
  await act(async () => {
    renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.onPress();
  });
  await settle();
}

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("campo de escrever por viewer.canPublish e readOnly (CHAT 24.08)", () => {
  beforeEach(() => {
    resetChatMock();
  });

  it.each([
    ["canal geral sem a permissão de publicar", CARLOS, IDS.general],
    ["canal manual sem liberação", SECTOR_MANAGER, IDS.manualChannel],
    ["conversa 1 pra 1 só leitura", ADMIN, IDS.directInactive],
  ])("não aparece no %s, e as mensagens sim", async (_label, user, conversationId) => {
    await render(user, conversationId);

    expect(fields()).toHaveLength(0);
    expect(renderer.root.findAllByProps({ accessibilityLabel: "Enviar mensagem" })).toHaveLength(0);
    expect(renderer.root.findAllByProps({ accessibilityLabel: "Mensagens da conversa" }).length).toBeGreaterThan(0);
  });

  it("aparece para quem publica", async () => {
    await render(HR, IDS.manualChannel);

    expect(fields()).toHaveLength(1);
  });
});

describe("recusas do servidor (T055)", () => {
  beforeEach(() => {
    resetChatMock();
  });

  it("(caso de borda) 404 de quem acabou de ser removido mostra o aviso e tira o campo", async () => {
    await render(ADMIN, IDS.otherOwnerGroup);
    expect(fields()).toHaveLength(1);

    // O dono remove o colaborador com a conversa aberta.
    await chatService.removeConversationParticipant(IDS.otherOwnerGroup, ADMIN.id, contextOf(MANAGER));
    await typeAndSend("Ainda estou aqui?");

    expect(texts()).toContain("Você não participa mais deste grupo.");
    expect(fields()).toHaveLength(0);
    // O texto não some: fica como não enviado, sem "tentar de novo".
    expect(lastBubble()).toMatchObject({
      status: "failed",
      canRetry: false,
      message: { body: "Ainda estou aqui?" },
    });
    expect(texts()).not.toContain("Tentar de novo");
  });

  it("409 de quem perdeu a liberação para publicar diz que não pode escrever e tira o campo", async () => {
    await render(HR, IDS.manualChannel);
    await chatService.updateConversationParticipant(
      IDS.manualChannel,
      HR.id,
      { canPublish: false },
      contextOf(ADMIN),
    );

    await typeAndSend("Aviso importante");

    expect(fields()).toHaveLength(0);
    expect(texts()).toContain("Quem gerencia o canal libera quem publica. Você pode ler as mensagens.");
    expect(lastBubble()).toMatchObject({ status: "failed", canRetry: false });
  });

  it("403 sem a permissão diz que não pode escrever, mesmo antes de a conversa recarregar", async () => {
    await render(ADMIN, IDS.general);
    jest.spyOn(chatService, "getConversation");
    jest.spyOn(chatService, "sendMessage").mockRejectedValueOnce(
      new ApiRequestError("Você não tem permissão para esta ação.", {
        status: 403,
        code: "FORBIDDEN",
        details: { requiredPermission: "chat.generalChannel.publish" },
      }),
    );

    await typeAndSend("Comunicado");

    expect(fields()).toHaveLength(0);
    // A permissão não mudou no mock: o aviso neutro fica no lugar do campo.
    expect(texts()).toContain("Você não pode escrever nesta conversa.");
    expect(chatService.getConversation).toHaveBeenCalled();
  });
});

describe("sessão expirada (ADR-005)", () => {
  const CONVERSATION = {
    id: "conv-1",
    type: "direct",
    counterpart: { id: "user-2", name: "Carlos Menezes", status: "active" },
    readOnly: false,
    lastActivityAt: "2026-12-04T12:00:00Z",
    viewer: { role: "member", canPublish: true, canManageParticipants: false, canLeave: false },
    createdAt: "2026-12-01T12:00:00Z",
    participantsCount: 2,
    lastSeq: 0,
    hasUnread: false,
  };
  let sends;
  let sendStatuses;

  function serve() {
    global.fetch = jest.fn(async (url, init = {}) => {
      const path = url.replace("https://api.sura.test/api/v1", "");
      const method = init.method ?? "GET";
      let status = 200;
      let body;

      if (method === "GET" && path === "/chat/conversations/conv-1") {
        body = { success: true, data: CONVERSATION };
      } else if (method === "GET" && path.startsWith("/chat/conversations/conv-1/messages")) {
        body = { success: true, data: { items: [], hasMore: false } };
      } else if (method === "POST" && path === "/chat/conversations/conv-1/messages") {
        const input = JSON.parse(init.body);
        sends.push({ token: init.headers.Authorization, input });
        status = sendStatuses.shift() ?? 201;
        body =
          status === 201
            ? {
                success: true,
                data: {
                  id: "msg-1",
                  conversationId: "conv-1",
                  seq: 1,
                  author: { id: ADMIN.id, name: "Administrador SURA", status: "active" },
                  body: input.body,
                  createdAt: "2026-12-04T12:00:00Z",
                  clientMessageId: input.clientMessageId,
                },
              }
            : { success: false, error: { code: "AUTH_TOKEN_EXPIRED", message: "Token vencido." } };
      } else {
        status = 404;
        body = { success: false, error: { code: "NOT_FOUND", message: "Não encontrado." } };
      }

      return { ok: status < 300, status, text: async () => JSON.stringify(body) };
    });
  }

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    mockToken.value = "access-1";
    sends = [];
    sendStatuses = [];
    serve();
  });

  afterEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "true";
    setAuthenticationRecoveryHandler(null);
    setSessionEndedHandler(null);
    delete global.fetch;
  });

  it("com a sessão renovada, o envio é repetido com o mesmo clientMessageId", async () => {
    const renew = jest.fn(async () => {
      mockToken.value = "access-2";
      return true;
    });
    setAuthenticationRecoveryHandler(renew);
    sendStatuses = [401];
    await render(ADMIN, "conv-1");

    await typeAndSend("Depois do 401");

    expect(renew).toHaveBeenCalledTimes(1);
    expect(sends.map((send) => send.token)).toEqual(["Bearer access-1", "Bearer access-2"]);
    expect(sends[0].input.clientMessageId).toBe(sends[1].input.clientMessageId);
    expect(lastBubble()).toMatchObject({ status: "sent", message: { body: "Depois do 401" } });
  });

  it("sem a sessão, o aplicativo segue para o fluxo de sessão e a mensagem fica como não enviada", async () => {
    const sessionEnded = jest.fn();
    setAuthenticationRecoveryHandler(jest.fn(async () => false));
    setSessionEndedHandler(sessionEnded);
    sendStatuses = [401];
    await render(ADMIN, "conv-1");

    await typeAndSend("Sem sessão");

    expect(sends).toHaveLength(1);
    expect(lastBubble()).toMatchObject({ status: "failed", message: { body: "Sem sessão" } });
    // Nenhum aviso de "não pode escrever": a recusa é da sessão, não da conversa.
    expect(texts()).not.toContain("Você não pode escrever nesta conversa.");
    expect(fields()).toHaveLength(1);
  });
});
