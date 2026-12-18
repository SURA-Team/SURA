// Campo de escrever (SPEC-024, T035; CHAT 24.05 e 24.06): o botão de enviar só
// fica ativo com texto (cenário 1.5); acima de 4.000 caracteres, contados por
// ponto de código como no servidor (pesquisa, R10), o envio é recusado com o
// aviso do limite (cenário 1.6); e o toque duplo no botão dispara um envio só,
// com um `clientMessageId` (caso de borda).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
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
const Composer = require("@/features/chat/components/Composer").default;
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

const LIMIT_NOTICE = "A mensagem passou do limite de 4.000 caracteres.";

let renderer;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

const field = () => renderer.root.findByType(TextInput);
const sendButton = () => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" });
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

async function type(text) {
  await act(async () => {
    field().props.onChangeText(text);
  });
}

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("Composer", () => {
  let onSend;

  beforeEach(async () => {
    onSend = jest.fn(() => true);
    await act(async () => {
      renderer = create(React.createElement(Composer, { onSend }));
    });
  });

  it("(CHAT 24.05) começa vazio, com o botão de enviar inativo", () => {
    expect(field().props.value).toBe("");
    expect(field().props.placeholder).toBe("Escreva uma mensagem");
    expect(sendButton().props.disabled).toBe(true);
  });

  it("(cenário 1.5) sem texto ou só com espaços e quebras de linha, não envia", async () => {
    await type("   \n  ");
    expect(sendButton().props.disabled).toBe(true);

    await act(async () => {
      sendButton().props.onPress?.();
    });
    expect(onSend).not.toHaveBeenCalled();
  });

  it("(CHAT 24.06) com texto, ativa o botão e envia o texto como foi escrito", async () => {
    await type("Bom dia! 😊\nTudo certo?");
    expect(sendButton().props.disabled).toBe(false);

    await act(async () => {
      sendButton().props.onPress();
    });

    expect(onSend).toHaveBeenCalledWith("Bom dia! 😊\nTudo certo?");
    expect(field().props.value).toBe("");
    expect(sendButton().props.disabled).toBe(true);
  });

  it("(cenário 1.6) acima de 4.000 caracteres, avisa do limite e não envia", async () => {
    // 4.000 emoji são 8.000 unidades UTF-16, mas 4.000 pontos de código.
    await type("😀".repeat(4000));
    expect(texts()).not.toContain(LIMIT_NOTICE);
    expect(sendButton().props.disabled).toBe(false);

    await type("😀".repeat(4000) + "a");
    expect(texts()).toContain(LIMIT_NOTICE);
    expect(sendButton().props.disabled).toBe(true);

    await act(async () => {
      sendButton().props.onPress?.();
    });
    expect(onSend).not.toHaveBeenCalled();
  });

  it("(caso de borda) o toque duplo envia uma vez só", async () => {
    await type("Uma vez");

    await act(async () => {
      sendButton().props.onPress();
      sendButton().props.onPress();
    });

    expect(onSend).toHaveBeenCalledTimes(1);
  });
});

describe("toque duplo na conversa", () => {
  beforeEach(() => {
    resetChatMock();
  });

  it("dispara um envio só, com um clientMessageId", async () => {
    const send = jest.spyOn(chatService, "sendMessage");
    mockSession.user = ADMIN;
    mockParams.id = IDS.group;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();

    await type("Só uma");
    await act(async () => {
      const button = sendButton();
      button.props.onPress();
      button.props.onPress();
    });
    await settle();

    expect(send).toHaveBeenCalledTimes(1);
    const [, input] = send.mock.calls[0];
    expect(input.clientMessageId).toMatch(/^[0-9a-f-]{36}$/);
    const { items } = await chatService.listConversationMessages(
      IDS.group,
      {},
      { roles: ADMIN.roles, userId: ADMIN.id },
    );
    expect(items.filter((item) => item.body === "Só uma")).toHaveLength(1);
  });
});
