// Tela da conversa sobre o mock de cliente do Chat (SPEC-022, T038): o campo de
// escrever segue `viewer.canPublish` (cenários 2.6 e 2.8), a área das mensagens
// aparece para todo participante, e quem não escreve vê, no lugar do campo, o
// aviso com o cadeado (CHAT 22.18 a 22.20), inclusive na conversa só leitura
// (`readOnly`). Na conversa 1 pra 1 com o colega inativo (T057, cenário
// 1.4), o nome leva "(inativo)" e o campo não aparece. O envio e as mensagens
// da SPEC-024 têm testes próprios (`conversation-messages.test.js`).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };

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
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const ConversationHeader = require("@/features/chat/components/ConversationHeader").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const { CHANNEL_KIND } = chatService;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Carlos Menezes, das fixtures de Usuários: colaborador sem a permissão de
// publicar no canal geral, lotado no Hotel Manaus.
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });

let renderer;

async function render(user, conversationId) {
  mockSession.user = user;
  mockParams.id = conversationId;
  await act(async () => {
    renderer = create(React.createElement(ConversationScreen));
  });
}

async function propertyChannelIdOf(user) {
  const { items } = await chatService.listConversations({}, { roles: user.roles, userId: user.id });

  return items.find((item) => item.channelKind === CHANNEL_KIND.PROPERTY).id;
}

const composers = () => renderer.root.findAllByType(Composer);
const messageAreas = () => renderer.root.findAllByType(MessageArea);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("campo de escrever", () => {
  it("(cenário 2.6) no canal geral, sem a permissão de publicar, não aparece, e as mensagens sim", async () => {
    await render(CARLOS, IDS.general);

    expect(renderer.root.findByType(ConversationHeader).props.conversation).toMatchObject({
      channelKind: CHANNEL_KIND.GENERAL,
      viewer: { canPublish: false },
    });
    expect(composers()).toHaveLength(0);
    expect(messageAreas()).toHaveLength(1);
    // No lugar do campo, o aviso com o cadeado (CHAT 22.18).
    expect(texts()).toContain("Só quem tem permissão publica neste canal. Você pode ler as mensagens.");
  });

  it("(cenário 2.7) no canal geral, com a permissão de publicar, aparece", async () => {
    await render(ADMIN, IDS.general);

    expect(composers()).toHaveLength(1);
    expect(messageAreas()).toHaveLength(1);
  });

  it("(cenário 2.8) no canal da propriedade, aparece para quem está lotado", async () => {
    await render(CARLOS, await propertyChannelIdOf(CARLOS));

    expect(renderer.root.findByType(ConversationHeader).props.conversation).toMatchObject({
      channelKind: CHANNEL_KIND.PROPERTY,
      viewer: { canPublish: true },
    });
    expect(composers()).toHaveLength(1);
    expect(messageAreas()).toHaveLength(1);
  });

  it("(SPEC-024) o campo aceita texto, e o enviar fica desabilitado enquanto ele está vazio", async () => {
    await render(CARLOS, await propertyChannelIdOf(CARLOS));

    const field = renderer.root.findByProps({ accessibilityLabel: "Escreva uma mensagem" });
    expect(field.props.editable).not.toBe(false);
    expect(renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" }).props.disabled).toBe(true);
  });
});

describe("conversa só leitura", () => {
  it("(cenário 1.4) 1 pra 1 com o colega inativo mostra o aviso, o nome com (inativo) e não mostra o campo", async () => {
    await render(ADMIN, IDS.directInactive);

    expect(renderer.root.findByType(ConversationHeader).props.conversation).toMatchObject({
      type: "direct",
      counterpart: { status: "inactive" },
      readOnly: true,
    });
    expect(composers()).toHaveLength(0);
    expect(messageAreas()).toHaveLength(1);
    expect(texts()).toContain("João Pereira foi inativado. Você vê o histórico, mas não pode enviar mensagens.");
    expect(texts()).toContain("João Pereira (inativo)");
    // CHAT 22.20: o cabeçalho diz que o colega foi inativado.
    expect(texts()).toContain("Colaborador inativado");
  });

  it("(cenário 1.4) 1 pra 1 só leitura esconde o campo mesmo com `canPublish` verdadeiro", async () => {
    const conversation = await chatService.getConversation(IDS.directInactive, {
      roles: ADMIN.roles,
      userId: ADMIN.id,
    });
    jest.spyOn(chatService, "getConversation").mockResolvedValue({
      ...conversation,
      readOnly: true,
      viewer: { ...conversation.viewer, canPublish: true },
    });

    await render(ADMIN, IDS.directInactive);

    expect(composers()).toHaveLength(0);
    expect(renderer.root.findAllByProps({ accessibilityLabel: "Escreva uma mensagem" })).toHaveLength(0);
    expect(texts()).toContain("João Pereira (inativo)");
  });

  it("mesmo com `canPublish` verdadeiro, `readOnly` esconde o campo", async () => {
    const conversation = await chatService.getConversation(IDS.direct, {
      roles: ADMIN.roles,
      userId: ADMIN.id,
    });
    jest.spyOn(chatService, "getConversation").mockResolvedValue({
      ...conversation,
      type: "channel",
      channelKind: CHANNEL_KIND.PROPERTY,
      counterpart: undefined,
      property: { id: "property-9", name: "Hotel Porto Velho", status: "inactive" },
      readOnly: true,
      viewer: { ...conversation.viewer, canPublish: true },
    });

    await render(ADMIN, "conv-property-property-9");

    expect(composers()).toHaveLength(0);
    // Texto do frame CHAT 22.19 (SPEC-026, T046).
    expect(texts()).toContain("Canal só para leitura. Não há participantes nem mensagens novas.");
    expect(texts()).toContain("Canal · somente leitura");
  });
});

describe("estados", () => {
  it("sem conexão mostra o aviso e tenta de novo", async () => {
    const spy = jest
      .spyOn(chatService, "getConversation")
      .mockRejectedValueOnce(
        new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }),
      );

    await render(CARLOS, IDS.general);

    expect(texts()).toContain("Sem conexão");
    expect(composers()).toHaveLength(0);

    const retry = renderer.root.findByProps({ label: "Tentar novamente" });
    await act(async () => {
      retry.props.onPress();
    });

    expect(spy).toHaveBeenCalledTimes(2);
    expect(messageAreas()).toHaveLength(1);
  });

  it("conversa de que não participa aparece como não encontrada", async () => {
    await render(CARLOS, IDS.manualChannel);

    expect(texts()).toContain("Conversa não encontrada");
    expect(messageAreas()).toHaveLength(0);
  });
});
