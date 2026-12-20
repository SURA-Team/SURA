// Figurinhas (SPEC-030, história 4; T059 e T063): o seletor do campo de
// escrever com as abas "Emojis" e "Figurinhas" (CHAT 30.02 e 30.03), o envio
// da figurinha do pacote fixo e o balão sem fundo (CHAT 30.22) — cenário 4.1;
// só o pacote fixo, sem figurinha própria, e o servidor recusa o que não é
// da lista — cenário 4.3. O mock de cliente segue as regras do servidor.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined };
let mockUuid = 0;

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
const { Image, Text, TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const StickerPicker = require("@/features/chat/components/StickerPicker").default;
const { STICKER_PACK_TITLE } = require("@/features/chat/components/StickerPicker");
const { PICKER_EMOJIS } = require("@/features/chat/reaction-model");
const { STICKERS, STICKER_PREVIEW_TEXT, stickerOf } = require("@/features/chat/sticker-model");
const { previewOf } = require("@/features/chat/conversation-presentation");
const { messageChangeActionsOf } = require("@/features/chat/message-change-model");
const { describeReplyQuote, replyQuoteFromMessage } = require("@/features/chat/reply-model");
const chat = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN_USER = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const ADMIN = Object.freeze({ roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id });
const STICKER_IDS = ["sura-01", "sura-02", "sura-03", "sura-04", "sura-05", "sura-06", "sura-07", "sura-08"];

let renderer;
let sequence = 0;
const nextClientId = () => `00000000-0000-4000-9000-${String((sequence += 1)).padStart(12, "0")}`;

async function settle() {
  for (let round = 0; round < 3; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

const texts = () =>
  renderer.root
    .findAllByType(Text)
    .flatMap((node) => [].concat(node.props.children))
    .filter((item) => typeof item === "string");
const pressable = (label) =>
  renderer.root.find((node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function");

async function expectError(promise, expected) {
  const error = await promise.catch((caught) => caught);
  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject(expected);
}

beforeEach(() => {
  chat.resetChatMock();
  resetUserActivity();
  markUserInteraction();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
  jest.clearAllMocks();
});

describe("pacote fixo de figurinhas", () => {
  it("(cenário 4.3) tem só as 8 figurinhas do S.U.R.A., com nome e imagem", () => {
    expect(STICKERS.map((sticker) => sticker.id)).toEqual(STICKER_IDS);
    for (const sticker of STICKERS) {
      expect(sticker.name).toEqual(expect.any(String));
      expect(sticker.source).toBeTruthy();
    }
    expect(stickerOf("sura-09")).toBeNull();
  });

  it("a prévia da lista e a citação dizem \"Figurinha\"", () => {
    const sticker = {
      id: "m9",
      seq: 9,
      kind: "sticker",
      sticker: { id: "sura-02" },
      author: { id: "user-2", name: "Carlos" },
    };
    const conversation = {
      type: "group",
      lastMessage: { id: "m9", kind: "sticker", authorId: "user-2", authorName: "Carlos", body: "" },
    };

    expect(previewOf(conversation, ADMIN.userId)).toBe(`Carlos: ${STICKER_PREVIEW_TEXT}`);
    expect(describeReplyQuote(replyQuoteFromMessage(sticker)).excerpt).toBe(STICKER_PREVIEW_TEXT);
  });

  it("(T062) a figurinha própria se exclui, mas não se edita", () => {
    const own = {
      id: "m1",
      kind: "sticker",
      sticker: { id: "sura-01" },
      author: { id: ADMIN.userId },
      editableUntil: new Date(Date.now() + 60_000).toISOString(),
    };

    expect(
      messageChangeActionsOf(own, { viewerId: ADMIN.userId, viewer: { canPublish: true } }),
    ).toMatchObject({ edit: false, delete: true });
  });
});

describe("figurinha no mock", () => {
  it("(cenário 4.1) envia a figurinha sem texto e a devolve com `sticker.id`", async () => {
    const message = await chat.sendMessage(
      IDS.group,
      { clientMessageId: nextClientId(), kind: "sticker", stickerId: "sura-04" },
      ADMIN,
    );

    expect(message).toMatchObject({ kind: "sticker", sticker: { id: "sura-04" } });
    const { items } = await chat.listConversationMessages(IDS.group, {}, ADMIN);
    expect(items.at(-1)).toMatchObject({ id: message.id, kind: "sticker", sticker: { id: "sura-04" } });
  });

  it("(cenário 4.3) recusa a figurinha fora do pacote e as combinações inválidas", async () => {
    const send = (input) => chat.sendMessage(IDS.group, { clientMessageId: nextClientId(), ...input }, ADMIN);

    await expectError(send({ kind: "sticker", stickerId: "minha-figurinha" }), { status: 400 });
    await expectError(send({ kind: "sticker" }), { status: 400 });
    await expectError(send({ kind: "sticker", stickerId: "sura-01", body: "oi" }), { status: 400 });
    await expectError(send({ body: "oi", stickerId: "sura-01" }), { status: 400 });
    await expectError(send({ kind: "taskCreated", body: "oi" }), { status: 400 });
  });

  it("a repetição com outra figurinha é conflito, e a edição é recusada", async () => {
    const clientMessageId = nextClientId();
    const message = await chat.sendMessage(IDS.group, { clientMessageId, kind: "sticker", stickerId: "sura-01" }, ADMIN);
    const again = await chat.sendMessage(IDS.group, { clientMessageId, kind: "sticker", stickerId: "sura-01" }, ADMIN);
    expect(again.id).toBe(message.id);

    await expectError(
      chat.sendMessage(IDS.group, { clientMessageId, kind: "sticker", stickerId: "sura-02" }, ADMIN),
      { status: 409 },
    );
    await expectError(chat.editMessage(IDS.group, message.id, { body: "texto" }, ADMIN), {
      status: 409,
      code: "KIND_NOT_EDITABLE",
    });
  });
});

describe("seletor de emojis e figurinhas", () => {
  it("(CHAT 30.02) abre na aba Emojis; (CHAT 30.03) a aba Figurinhas mostra o pacote fixo", () => {
    const onSticker = jest.fn();
    const onClose = jest.fn();
    render(React.createElement(StickerPicker, { visible: true, onEmoji: jest.fn(), onSticker, onClose }));

    expect(renderer.root.findAllByProps({ accessibilityLabel: `Inserir ${PICKER_EMOJIS[0]}` }).length).toBeGreaterThan(0);
    expect(texts()).not.toContain(STICKER_PACK_TITLE);

    act(() =>
      renderer.root
        .find((node) => node.props.accessibilityRole === "tab" && node.props.accessibilityState?.selected === false)
        .props.onPress(),
    );

    expect(texts()).toContain(STICKER_PACK_TITLE);
    const tiles = renderer.root.findAll(
      (node) => typeof node.props.testID === "string" && node.props.testID.startsWith("sticker-sura-") && node.props.onPress,
    );
    expect(tiles.map((tile) => tile.props.testID)).toEqual(STICKER_IDS.map((id) => `sticker-${id}`));
    // Só o pacote fixo: não há botão de criar ou enviar figurinha própria.
    expect(texts().some((text) => /criar|minhas/i.test(text))).toBe(false);

    act(() => pressable("Enviar figurinha Parabéns!").props.onPress());
    expect(onClose).toHaveBeenCalled();
    expect(onSticker).toHaveBeenCalledWith("sura-04");
  });

  it("o emoji entra no texto, no lugar do cursor", () => {
    render(React.createElement(Composer, { onSend: jest.fn(), onSendSticker: jest.fn() }));
    const input = () => renderer.root.findByType(TextInput);

    act(() => input().props.onChangeText("Bom dia"));
    act(() => pressable("Emojis e figurinhas").props.onPress());
    act(() => renderer.root.findByType(StickerPicker).props.onEmoji("😀"));

    expect(input().props.value).toBe("Bom dia😀");
  });

  it("sem `onSendSticker` (thread) e na edição, o campo fica sem o smile", () => {
    render(React.createElement(Composer, { onSend: jest.fn() }));

    expect(renderer.root.findAllByProps({ testID: "composer-smile" })).toHaveLength(0);
  });
});

describe("figurinha na conversa", () => {
  async function renderConversation() {
    mockSession.user = ADMIN_USER;
    mockParams.id = IDS.group;
    realtimeClient.start(ADMIN);
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  it("(cenário 4.1) a figurinha escolhida aparece na conversa, sem balão, com a hora", async () => {
    await renderConversation();

    await act(async () => {
      renderer.root.findByType(Composer).props.onSendSticker("sura-02");
    });
    await settle();

    const bubble = renderer.root.findAllByType(MessageBubble).at(-1);
    // Confirmada pelo servidor (mock): não fica pendente nem falha.
    expect(bubble.props.status).toBe("sent");
    expect(bubble.props.message).toMatchObject({ kind: "sticker", sticker: { id: "sura-02" } });
    expect(bubble.props.message.id).toEqual(expect.any(String));
    expect(bubble.findByProps({ testID: "sticker-message" })).toBeTruthy();
    expect(bubble.findAllByType(Image).some((image) => image.props.source === stickerOf("sura-02").source)).toBe(true);

    const label = bubble.findByProps({ testID: "sticker-message" }).props.accessibilityLabel;
    expect(label).toContain(`${STICKER_PREVIEW_TEXT} Obrigado!`);
  });
});
