// Conferência com o Figma (AJUSTE-010; CHAT 24.01, 24.04, 29.01, 30.01, 30.12 e 33.05): o
// topo da conversa, o campo de escrever, o "+" e o emoji do tópico, o "+" das reações
// e os títulos "Anexar" e "Filtros".
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = {};
const mockRealtime = { isOffline: false };
let mockUuid = 0;

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: () => false },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("expo-crypto", () => ({
  randomUUID: jest.fn(() => {
    mockUuid += 1;
    return `00000000-0000-4000-8000-${String(mockUuid).padStart(12, "0")}`;
  }),
}));
jest.mock("expo-image-picker", () => ({ launchImageLibraryAsync: jest.fn() }));
jest.mock("expo-document-picker", () => ({ getDocumentAsync: jest.fn() }));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("@/features/chat/useRealtimeStatus", () => ({
  __esModule: true,
  default: () => ({ isOffline: mockRealtime.isOffline, reconnectedNotice: null, hideReconnectedNotice: () => {} }),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Dimensions, Platform, StyleSheet, Text, TextInput } = require("react-native");
const DocumentPicker = require("expo-document-picker");
const ImagePicker = require("expo-image-picker");
const BottomSheet = require("@/components/ui/BottomSheet").default;
const Icon = require("@/components/ui/Icon").default;
const AttachMenu = require("@/features/chat/components/AttachMenu").default;
const AttachmentPreview = require("@/features/chat/components/AttachmentPreview").default;
const Composer = require("@/features/chat/components/Composer").default;
const ConversationHeader = require("@/features/chat/components/ConversationHeader").default;
const { ThreadHeader } = require("@/features/chat/components/ConversationHeader");
const ReactionRow = require("@/features/chat/components/MessageActions/reaction-row").default;
const { attachOptionsOf } = require("@/features/chat/attachment-model");
const { QUICK_REACTIONS } = require("@/features/chat/reaction-model");
const { MOCK_UPLOAD_POLICY } = require("@/services/files/files-service.mock");
const SearchFilterSheet = require("@/features/chat/components/SearchFilterSheet").default;
const { ATTACH_OFFLINE_NOTICE } = require("@/features/chat/attachment-model");
const { STICKERS } = require("@/features/chat/sticker-model");
const chat = require("@/services/chat/chat-service.mock");
const { CONVERSATION_TYPE } = require("@/services/chat/chat-types");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { colors, fontVariants } = require("@/theme");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const ThreadScreen = require("../../../app/chat/[id]/messages/[messageId]/thread").default;

const { grey } = colors.palette;
const { inter } = fontVariants;
const accountOf = (email) => {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);
  return Object.freeze({ id: account.id, roles: [...account.roles] });
};
const ADMIN = accountOf("admin@sura.test");
const ADMIN_CONTEXT = Object.freeze({ roles: ADMIN.roles, userId: ADMIN.id });

let renderer;

const flat = (style) => StyleSheet.flatten(typeof style === "function" ? style({ pressed: false }) : style);

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

async function settle() {
  for (let round = 0; round < 5; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

const textNode = (value) => renderer.root.findAllByType(Text).find((node) => node.props.children === value);
const buttons = (label) =>
  renderer.root.findAll(
    (node) => node.props.accessibilityLabel === label && typeof node.props.onPress === "function",
  );
const button = (label) => buttons(label)[0];
const iconOf = (node) => node.findByType(Icon).props;
const field = () => renderer.root.findByType(TextInput);
const press = (label) =>
  act(async () => {
    button(label).props.onPress();
  });

// Celular de 390 x 844, com a letra do sistema no tamanho normal.
const SCREEN = { width: 390, height: 844, scale: 3, fontScale: 1 };

beforeEach(() => {
  Dimensions.set({ window: SCREEN, screen: SCREEN });
  chat.resetChatMock();
  mockSession.user = ADMIN;
  mockRealtime.isOffline = false;
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

const GROUP = {
  id: "g1",
  type: CONVERSATION_TYPE.GROUP,
  name: "Turno da noite",
  participantsCount: 4,
  viewer: { canPublish: true },
};
const TITLE = { ...inter.bold, fontSize: 16, lineHeight: 23, color: grey[900] };
const SUBTITLE = { ...inter.regular, fontSize: 13, lineHeight: 19, color: grey[500] };

describe("topo da conversa (CHAT 24.01, 24.04 e 30.12)", () => {
  it("nome e linha de baixo com o tamanho do frame", () => {
    render(React.createElement(ConversationHeader, { conversation: GROUP, onBack: jest.fn() }));

    expect(flat(textNode("Turno da noite").props.style)).toMatchObject(TITLE);
    expect(flat(textNode("Grupo · 4 participantes").props.style)).toMatchObject(SUBTITLE);
  });

  it("no tópico também", () => {
    render(React.createElement(ThreadHeader, { conversation: GROUP, onBack: jest.fn() }));

    expect(flat(textNode("Tópico").props.style)).toMatchObject(TITLE);
    expect(flat(textNode("em Turno da noite").props.style)).toMatchObject(SUBTITLE);
  });

  it.each(["onOpenMenu", "onOpenDetails"])("os três pontos com 20 e o cinza do frame, numa área de 44 (%s)", (action) => {
    const onPress = jest.fn();
    render(React.createElement(ConversationHeader, { conversation: GROUP, onBack: jest.fn(), [action]: onPress }));

    const more = button("Mais opções");
    expect(iconOf(more)).toMatchObject({ name: "dots-vertical", size: 20, color: grey[600] });
    expect(flat(more.props.style)).toMatchObject({ width: 44, height: 44 });
    act(() => more.props.onPress());
    expect(onPress).toHaveBeenCalledTimes(1);
  });
});

describe("campo de escrever (CHAT 24.01)", () => {
  const renderComposer = (props) => render(React.createElement(Composer, { onSend: () => true, ...props }));
  const type = (value) => act(() => field().props.onChangeText(value));

  it.each(["Escreva uma mensagem", "Responder no tópico"])("\"%s\" no cinza do frame, numa linha só, com \"…\"", (text) => {
    renderComposer({ placeholder: text });

    const example = textNode(text);
    expect(example.props).toMatchObject({ numberOfLines: 1, ellipsizeMode: "tail" });
    expect(flat(example.props.style)).toMatchObject({
      ...inter.regular,
      fontSize: 16,
      lineHeight: 23,
      color: grey[600],
    });
    // O do próprio campo passaria para a segunda linha; o leitor de tela lê o nome do campo.
    expect(field().props.placeholder).toBeUndefined();
    expect(field().props.accessibilityLabel).toBe(text);

    type("Oi");
    expect(textNode(text)).toBeUndefined();
  });

  it("o texto de exemplo não passa por baixo do emoji nem segura o toque", () => {
    renderComposer({ onSendSticker: jest.fn() });

    const box = renderer.root.findAllByProps({ testID: "composer-placeholder" })[0];
    expect(flat(box.props.style)).toMatchObject({ left: 14, right: 42, pointerEvents: "none" });
  });

  it("no celular, começa com 44 e cresce sozinho até 6 linhas", () => {
    renderComposer();

    expect(flat(field().props.style)).toMatchObject({ minHeight: 44, maxHeight: 159, lineHeight: 23 });
    expect(flat(field().props.style).height).toBeUndefined();
    expect(field().props.rows).toBeUndefined();
  });

  it("a borda de quem escreve não muda a altura nem a posição do texto", () => {
    const outer = (style) => ({
      left: style.borderWidth + style.paddingHorizontal,
      height: 2 * (style.borderWidth + style.paddingVertical) + style.lineHeight,
    });
    renderComposer();
    expect(outer(flat(field().props.style))).toEqual({ left: 14, height: 44 });

    type("Oi");
    expect(flat(field().props.style).borderWidth).toBe(2);
    expect(outer(flat(field().props.style))).toEqual({ left: 14, height: 44 });
  });

  it("no navegador, começa com uma linha, cresce, para em 6 e volta ao enviar", async () => {
    jest.replaceProperty(Platform, "OS", "web");
    renderComposer();
    expect(field().props.rows).toBe(1);

    // O campo do navegador: pede uma linha por quebra e nunca mede menos que a altura à vista.
    const node = field().instance;
    node.style = {};
    const shown = () => Math.max(44, parseFloat(node.style.height) || 0);
    const asked = () => 21 + 23 * node.props.value.split("\n").length;
    Object.defineProperties(node, {
      offsetHeight: { get: shown },
      clientHeight: { get: () => shown() - 4 },
      scrollHeight: { get: () => Math.max(shown(), asked()) - 4 },
    });
    const heightWith = (lines) => {
      type(Array(lines).fill("linha").join("\n"));
      return node.style.height;
    };

    expect([1, 2, 6, 7, 3].map(heightWith)).toEqual(["44px", "67px", "159px", "159px", "90px"]);
    await press("Enviar mensagem");
    expect(field().props.value).toBe("");
    expect(node.style.height).toBe("44px");
  });

  it("o ícone de enviar, apagado, no cinza claro do frame", () => {
    renderComposer();
    expect(iconOf(button("Enviar mensagem"))).toMatchObject({ size: 20, color: grey[400] });

    type("Oi");
    expect(iconOf(button("Enviar mensagem")).color).toBe(colors.text.onBrand);
  });
});

describe("detalhes de outras telas", () => {
  it("o \"+\" das reações com 20 e o cinza do frame, com área de toque de 44 (CHAT 30.01)", () => {
    render(React.createElement(ReactionRow, { mine: null, onChoose: jest.fn(), onMore: jest.fn() }));

    const more = button("Mais emojis");
    expect(iconOf(more)).toMatchObject({ name: "plus", size: 20, color: grey[500] });
    expect(flat(more.props.style)).toMatchObject({ width: 28, height: 28 });
    expect(28 + 2 * more.props.hitSlop).toBe(44);
  });

  it("as reações ficam juntas, no centro da barra de 48, que é toda de toque (CHAT 30.01; AJUSTE-033)", () => {
    render(React.createElement(ReactionRow, { mine: null, onChoose: jest.fn(), onMore: jest.fn() }));

    const bar = flat(renderer.root.findByProps({ testID: "quick-reactions" }).props.style);
    expect(bar).toMatchObject({ justifyContent: "center", paddingVertical: 6 });
    expect(bar.gap).toBeUndefined();

    const options = QUICK_REACTIONS.map((emoji) => button(`Reagir com ${emoji}`));
    for (const option of options) {
      expect(flat(option.props.style)).toMatchObject({ width: 36, height: 36 });
      // Lado a lado, sem folga: para os lados, o toque iria para o emoji vizinho.
      expect(option.props.hitSlop).toEqual({ top: 6, bottom: 6 });
    }
    // Antes do primeiro emoji e depois do "+" sobra o mesmo.
    expect(flat(button("Mais emojis").props.style).marginHorizontal).toBe((36 - 22) / 2);
  });

  it("as opções de \"Anexar\" com o espaço e o recuo do frame (CHAT 29.01; AJUSTE-033)", () => {
    const { options } = attachOptionsOf(MOCK_UPLOAD_POLICY, { platform: "ios" });
    render(React.createElement(AttachMenu, { visible: true, options, onSelect: jest.fn(), onClose: jest.fn() }));

    const option = renderer.root.findByProps({ testID: "attach-option-camera" });
    expect(flat(option.props.style)).toMatchObject({
      gap: 14,
      minHeight: 68,
      paddingVertical: 12,
      paddingHorizontal: 4,
    });
    let list = option.parent;
    while (typeof list.type !== "string") list = list.parent;
    expect(flat(list.props.style).gap).toBe(6);
    expect(flat(textNode("Câmera").props.style).lineHeight).toBe(23);
    expect(flat(textNode("Tirar uma foto agora").props.style).lineHeight).toBe(19);
  });

  it("\"Anexar\" e \"Filtros\" começam na mesma coluna do conteúdo (CHAT 29.01 e 33.05)", async () => {
    render(React.createElement(AttachMenu, { visible: true, options: [], onSelect: jest.fn(), onClose: jest.fn() }));
    expect(flat(textNode("Anexar").props.style).marginLeft).toBeUndefined();
    act(() => renderer.unmount());

    render(
      React.createElement(SearchFilterSheet, { context: ADMIN_CONTEXT, onApply: jest.fn(), onClose: jest.fn() }),
    );
    await settle();
    expect(flat(textNode("Filtros").props.style).marginLeft).toBeUndefined();
  });

  it("as outras folhas continuam com o título recuado (USR 15.06)", () => {
    render(React.createElement(BottomSheet, { visible: true, title: "Filtrar usuários", onClose: jest.fn() }));

    expect(flat(textNode("Filtrar usuários").props.style).marginLeft).toBe(20);
  });
});

describe("\"+\" e emoji no tópico (CHAT 30.12)", () => {
  let root;

  async function renderThread() {
    root = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-9000-000000000001", body: "Alguém viu o carregador?" },
      ADMIN_CONTEXT,
    );
    Object.assign(mockParams, { id: IDS.group, messageId: root.id });
    await act(async () => {
      renderer = create(React.createElement(ThreadScreen));
    });
    await settle();
  }

  const replies = async () => (await chat.listThreadMessages(IDS.group, root.id, {}, ADMIN_CONTEXT)).items;

  it("o emoji entra no texto da resposta", async () => {
    await renderThread();

    await press("Emojis e figurinhas");
    await press("Inserir 👍");

    expect(field().props.value).toBe("👍");
  });

  it("a figurinha sai como resposta do tópico", async () => {
    await renderThread();

    await press("Emojis e figurinhas");
    const tab = renderer.root.findAll(
      (node) => node.props.accessibilityRole === "tab" && typeof node.props.onPress === "function" &&
        node.findAllByType(Text).some((text) => text.props.children === "Figurinhas"),
    )[0];
    act(() => tab.props.onPress());
    await press(`Enviar figurinha ${STICKERS[0].name}`);
    await settle();

    expect(await replies()).toEqual([
      expect.objectContaining({ kind: "sticker", sticker: { id: STICKERS[0].id }, threadRootId: root.id }),
    ]);
  });

  it("a imagem escolhida no \"+\" sai como resposta do tópico, com a legenda", async () => {
    ImagePicker.launchImageLibraryAsync.mockResolvedValue({
      canceled: false,
      assets: [{ uri: "file:///foto.jpg", fileName: "foto.jpg", mimeType: "image/jpeg", fileSize: 1000 }],
    });
    await renderThread();

    await press("Anexar");
    act(() => {
      renderer.root.findAllByProps({ testID: "attach-option-gallery" })[0].props.onPress();
    });
    // No iPhone, a galeria espera a folha sair, e a prévia, meio segundo.
    act(() => renderer.root.findByType(AttachMenu).props.onDismiss());
    await act(() => new Promise((resolve) => setTimeout(resolve, 700)));
    const preview = renderer.root.findByType(AttachmentPreview);
    expect(preview.props).toMatchObject({ visible: true, images: [expect.objectContaining({ name: "foto.jpg" })] });
    await act(async () => preview.props.onSend("É este?"));
    await settle();

    expect(await replies()).toEqual([
      expect.objectContaining({ kind: "image", body: "É este?", threadRootId: root.id }),
    ]);
  });

  it("sem internet, o \"+\" não abre a folha e o aviso aparece", async () => {
    mockRealtime.isOffline = true;
    await renderThread();
    expect(textNode(ATTACH_OFFLINE_NOTICE)).toBeUndefined();

    await press("Anexar");

    expect(textNode(ATTACH_OFFLINE_NOTICE)).toBeDefined();
    expect(renderer.root.findByType(AttachMenu).props.visible).toBe(false);
  });
});

// Os detalhes estão em `attach-menu-iphone.test.js`; aqui, só que as duas telas seguem a regra.
describe("\"+\" no iPhone (AJUSTE-040)", () => {
  it.each([
    ["na conversa", ConversationScreen],
    ["no tópico", ThreadScreen],
  ])("%s, \"Galeria\" e \"Documento\" só abrem depois que a folha sai", async (_where, Screen) => {
    const message = await chat.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-9000-000000000002", body: "Alguém viu o carregador?" },
      ADMIN_CONTEXT,
    );
    Object.assign(mockParams, { id: IDS.group, messageId: Screen === ThreadScreen ? message.id : undefined });
    await act(async () => {
      renderer = create(React.createElement(Screen));
    });
    await settle();
    const sheet = () => renderer.root.findByType(AttachMenu).props;

    for (const [option, picker] of [
      ["gallery", ImagePicker.launchImageLibraryAsync],
      ["document", DocumentPicker.getDocumentAsync],
    ]) {
      picker.mockReset().mockResolvedValue({ canceled: true, assets: null });
      await press("Anexar");
      act(() => sheet().onSelect(option));
      expect([sheet().visible, picker.mock.calls.length]).toEqual([false, 0]);

      await act(async () => sheet().onDismiss());
      expect(picker).toHaveBeenCalledTimes(1);
    }
  });
});
