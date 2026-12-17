// Respostas da UX/UI à SPEC-031 (tarefa do Suricato 65f14020, 2026-12-15):
// a recusa da exclusão e da remoção abaixo do balão, com o "x" (CHAT 31.12 e
// 31.13); a falha de rede na confirmação (CHAT 31.14) e o círculo atrás do
// ícone dela (CHAT 31.08 e 31.09, DEC-078 q7); o "x" da edição recusada pelo
// prazo (CHAT 31.07); a falha ao salvar a edição (CHAT 31.17); o balão da
// mensagem não suportada (CHAT 31.16); o item indisponível em cinza (CHAT
// 31.11 e 31.15) e a cor fixa do nome do autor (CHAT 31.10 e 31.16).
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
const { Text } = require("react-native");
const AppModal = require("@/components/ui/AppModal").default;
const { BUTTON_STYLES } = require("@/components/ui/Button");
const Icon = require("@/components/ui/Icon").default;
const { AUTHOR_COLORS, authorColorOf } = require("@/features/chat/author-color");
const Composer = require("@/features/chat/components/Composer").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const {
  changeSectionOf,
  OFFLINE_EDIT_DELETE_NOTICE,
  offlineNoticeOfSection,
} = require("@/features/chat/components/MessageActions/change-sections");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const {
  DELETE_EXPIRED_TEXT,
  deletionConnectionErrorOf,
  deletionRefusalOf,
  EDIT_EXPIRED_TEXT,
  editSaveErrorOf,
  REMOVE_NOT_ALLOWED_TEXT,
} = require("@/features/chat/message-change-feedback");
const { DELETION_ERROR, DELETION_KIND, DELETION_STATUS } = require("@/features/chat/useMessageDeletion");
const { EDIT_ERROR, EDIT_STATUS } = require("@/features/chat/useMessageEditDraft");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock, simulateIncomingMessage } = require("@/services/chat/chat-service.mock");
const { MESSAGE_CHANGE_ERROR_CODES } = require("@/services/chat/message-change-types");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { colors } = require("@/theme");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const MINUTE = 60 * 1000;
const START = Date.parse("2026-12-04T12:00:00Z");
const ANA = { id: "user-1", name: "Ana Lima", status: "active" };
const BRUNO = { id: "user-2", name: "Bruno Costa", status: "active" };

const message = (changes = {}) => ({
  id: "msg-1",
  conversationId: "conv-1",
  seq: 7,
  author: ANA,
  kind: "text",
  body: "Pode liberar até as 13h.",
  createdAt: new Date(START).toISOString(),
  editableUntil: new Date(START + 15 * MINUTE).toISOString(),
  ...changes,
});

const apiError = (status, code) => new ApiRequestError("recusa", { status, code });

let renderer;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const dismissButtons = () => renderer.root.findAll(
  (node) => node.props.accessibilityRole === "button" && node.props.accessibilityLabel === "Dispensar aviso",
);

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

function render(element) {
  act(() => {
    renderer = create(element);
  });
}

describe("textos das recusas e falhas (sem React)", () => {
  const idle = (kind, error) => ({ status: DELETION_STATUS.IDLE, messageId: "msg-1", kind, error });

  it("(CHAT 31.12) o 409 do prazo na própria mensagem vai abaixo do balão", () => {
    expect(deletionRefusalOf(idle(DELETION_KIND.DELETE, DELETION_ERROR.WINDOW_EXPIRED))).toEqual({
      messageId: "msg-1",
      text: "Não foi excluída: o prazo de 15 minutos acabou",
    });
  });

  it("(CHAT 31.13) o 403 ou 409 da moderação vai abaixo do balão da outra pessoa", () => {
    expect(deletionRefusalOf(idle(DELETION_KIND.REMOVE, DELETION_ERROR.NOT_ALLOWED))).toEqual({
      messageId: "msg-1",
      text: "Não foi removida: você não pode mais remover mensagens aqui",
    });
  });

  it("sem frame, nada: a recusa da própria mensagem por outro motivo, a confirmação aberta e o estado inicial", () => {
    expect(deletionRefusalOf(idle(DELETION_KIND.DELETE, DELETION_ERROR.NOT_ALLOWED))).toBeNull();
    expect(deletionRefusalOf(idle(null, null))).toBeNull();
    expect(
      deletionRefusalOf({ ...idle(DELETION_KIND.DELETE, DELETION_ERROR.WINDOW_EXPIRED), status: DELETION_STATUS.CONFIRMING }),
    ).toBeNull();
  });

  it("(CHAT 31.14) a falha de rede fica na confirmação aberta, com o verbo de cada uma", () => {
    const confirming = (kind) => ({ status: DELETION_STATUS.CONFIRMING, kind, error: DELETION_ERROR.CONNECTION });

    expect(deletionConnectionErrorOf(confirming(DELETION_KIND.DELETE))).toBe(
      "Não deu para excluir. Confira a internet e tente de novo.",
    );
    expect(deletionConnectionErrorOf(confirming(DELETION_KIND.REMOVE))).toBe(
      "Não deu para remover. Confira a internet e tente de novo.",
    );
    expect(deletionConnectionErrorOf({ ...confirming(DELETION_KIND.DELETE), error: null })).toBeNull();
  });

  it("(CHAT 31.17) a falha ao salvar a edição: rede, 5xx e sessão; e 400", () => {
    const editing = (error) => ({ status: EDIT_STATUS.EDITING, error });

    expect(editSaveErrorOf(editing(EDIT_ERROR.CONNECTION))).toBe("Não foi salva. Confira a internet e tente de novo.");
    expect(editSaveErrorOf(editing(EDIT_ERROR.INVALID))).toBe("Não foi salva. Revise o texto e tente de novo.");
    expect(editSaveErrorOf(editing(null))).toBeNull();
    expect(editSaveErrorOf({ status: EDIT_STATUS.SAVING, error: null })).toBeNull();
  });
});

describe("recusa abaixo do balão, com o 'x' (CHAT 31.07, 31.12 e 31.13)", () => {
  it("(031-1) o 'x' da edição recusada pelo prazo chama onDismissEditExpired", () => {
    const onDismissEditExpired = jest.fn();
    render(
      React.createElement(MessageBubble, {
        isOwn: true,
        message: message(),
        editExpired: true,
        onSendAsNew: jest.fn(),
        onDismissEditExpired,
      }),
    );

    expect(texts()).toContain(EDIT_EXPIRED_TEXT);
    const [dismiss] = dismissButtons();
    expect(dismiss.props.hitSlop).toBe(14);
    const x = dismiss.findByType(Icon);
    expect(x.props).toMatchObject({ name: "x", size: 16, color: colors.palette.red[700] });
    act(() => dismiss.props.onPress());
    expect(onDismissEditExpired).toHaveBeenCalledTimes(1);
  });

  it("a recusa da exclusão aparece abaixo do balão, e o 'x' a dispensa", () => {
    const onDismiss = jest.fn();
    render(
      React.createElement(MessageBubble, {
        isOwn: true,
        message: message(),
        deletionRefusal: { text: DELETE_EXPIRED_TEXT, onDismiss },
      }),
    );

    expect(texts()).toContain(DELETE_EXPIRED_TEXT);
    act(() => dismissButtons()[0].props.onPress());
    expect(onDismiss).toHaveBeenCalledTimes(1);
  });
});

describe("na conversa, sobre o mock (CHAT 31.12 a 31.14)", () => {
  const accountOf = (email) => {
    const account = MOCK_ACCOUNTS.find((item) => item.email === email);
    return { id: account.id, roles: [...account.roles] };
  };
  const ADMIN = accountOf("admin@sura.test");
  const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });

  beforeEach(() => {
    resetChatMock();
  });

  async function settle() {
    for (let round = 0; round < 4; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function openAs(user, conversationId) {
    mockSession.user = user;
    mockParams.id = conversationId;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  async function choose(body, label) {
    const bubble = renderer.root
      .findAll((node) => node.props.onLongPress && String(node.props.accessibilityLabel).includes(body))
      .at(0);
    await act(async () => bubble.props.onLongPress());
    const item = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: label });
    await act(async () => item.props.onPress());
  }

  async function ownDelete(body, clientMessageId) {
    await chatService.sendMessage(IDS.group, { clientMessageId, body }, { roles: CARLOS.roles, userId: CARLOS.id });
    await openAs(CARLOS, IDS.group);
    await choose(body, "Excluir");
  }

  const button = (label) =>
    renderer.root.findAll((node) => node.props.accessibilityRole === "button" && node.props.accessibilityLabel === label).at(0);
  // A confirmação da exclusão; as folhas da SPEC-034 (T070) também usam o `AppModal`.
  const modal = () =>
    renderer.root
      .findAllByType(AppModal)
      .find((node) => node.props.primaryAction?.buttonStyle === BUTTON_STYLES.DANGER);

  it("(031-11) a confirmação desenha o círculo atrás do ícone, como o CHAT 31.08", async () => {
    await ownDelete("Com círculo", "00000000-0000-4000-8000-000000000931");

    expect(modal().props).toMatchObject({ visible: true, iconBackgroundColor: colors.palette.red[50] });
    const circle = renderer.root.findByProps({ testID: "app-modal-icon-circle" });
    expect(circle.findByType(Icon).props).toMatchObject({ name: "trash", size: 32, color: colors.palette.red[700] });
  });

  it("(CHAT 31.12) no 409 do prazo, a confirmação fecha e o aviso aparece abaixo do balão; o 'x' o tira", async () => {
    jest
      .spyOn(chatService, "deleteMessage")
      .mockRejectedValue(apiError(409, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_WINDOW_EXPIRED));
    await ownDelete("Passou do prazo", "00000000-0000-4000-8000-000000000932");

    await act(async () => button("Sim, excluir").props.onPress());
    await settle();

    expect(modal().props.visible).toBe(false);
    expect(texts()).toEqual(expect.arrayContaining(["Passou do prazo", DELETE_EXPIRED_TEXT]));

    await act(async () => dismissButtons()[0].props.onPress());
    expect(texts()).not.toContain(DELETE_EXPIRED_TEXT);
  });

  it("(CHAT 31.14) na falha de rede, a confirmação continua aberta com o aviso acima dos botões", async () => {
    const spy = jest.spyOn(chatService, "deleteMessage").mockRejectedValue(new Error("Network request failed"));
    await ownDelete("Sem rede", "00000000-0000-4000-8000-000000000933");

    await act(async () => button("Sim, excluir").props.onPress());
    await settle();

    expect(spy).toHaveBeenCalledTimes(1);
    expect(modal().props.visible).toBe(true);
    expect(texts()).toEqual(
      expect.arrayContaining(["Excluir esta mensagem?", "Não deu para excluir. Confira a internet e tente de novo."]),
    );
  });

  it("(CHAT 31.13) no 403 da moderação, o aviso aparece abaixo do balão da outra pessoa, com o 'x'", async () => {
    simulateIncomingMessage(IDS.group, CARLOS.id, "Conteúdo indevido");
    jest.spyOn(chatService, "deleteMessage").mockRejectedValue(apiError(403, "FORBIDDEN"));
    await openAs(ADMIN, IDS.group);
    await choose("Conteúdo indevido", "Remover mensagem");

    await act(async () => button("Sim, remover").props.onPress());
    await settle();

    expect(modal().props.visible).toBe(false);
    expect(texts()).toEqual(expect.arrayContaining(["Conteúdo indevido", REMOVE_NOT_ALLOWED_TEXT]));
    await act(async () => dismissButtons()[0].props.onPress());
    expect(texts()).not.toContain(REMOVE_NOT_ALLOWED_TEXT);
  });

  it("(CHAT 31.14) na remoção, a falha de rede diz 'remover'", async () => {
    simulateIncomingMessage(IDS.group, CARLOS.id, "Remover sem rede");
    jest.spyOn(chatService, "deleteMessage").mockRejectedValue(apiError(503, "SERVICE_UNAVAILABLE"));
    await openAs(ADMIN, IDS.group);
    await choose("Remover sem rede", "Remover mensagem");

    await act(async () => button("Sim, remover").props.onPress());
    await settle();

    expect(modal().props.visible).toBe(true);
    expect(texts()).toContain("Não deu para remover. Confira a internet e tente de novo.");
  });
});

describe("pop-up sem o círculo (padrão das outras specs)", () => {
  it("sem iconBackgroundColor, o ícone fica sem círculo, como antes", () => {
    render(React.createElement(AppModal, { visible: true, iconName: "trash", title: "Título" }));

    expect(renderer.root.findAllByProps({ testID: "app-modal-icon-circle" })).toHaveLength(0);
    expect(renderer.root.findByType(Icon).props.name).toBe("trash");
  });
});

describe("falha ao salvar a edição (CHAT 31.17)", () => {
  function renderComposer(changes) {
    const edit = {
      isEditing: true,
      status: EDIT_STATUS.EDITING,
      messageId: "msg-1",
      original: "Pode liberar até as 13h.",
      draft: "Pode liberar até as 14h.",
      error: null,
      canSave: true,
      setDraft: jest.fn(),
      save: jest.fn(),
      cancel: jest.fn(),
      ...changes,
    };
    render(React.createElement(Composer, { edit, onSend: jest.fn() }));
  }

  it("rede, 5xx ou sessão: continua em edição com o rascunho, e o erro fica acima da linha do campo", () => {
    renderComposer({ error: EDIT_ERROR.CONNECTION });

    const shown = texts();
    expect(shown).toContain("Não foi salva. Confira a internet e tente de novo.");
    expect(shown.indexOf("Editando mensagem")).toBeLessThan(
      shown.indexOf("Não foi salva. Confira a internet e tente de novo."),
    );
    expect(renderer.root.findByProps({ accessibilityLabel: "Escreva uma mensagem" }).props.value).toBe(
      "Pode liberar até as 14h.",
    );
  });

  it("400: pede para revisar o texto", () => {
    renderComposer({ error: EDIT_ERROR.INVALID });

    expect(texts()).toContain("Não foi salva. Revise o texto e tente de novo.");
  });

  it("sem erro, nada aparece", () => {
    renderComposer({});

    expect(texts().filter((text) => String(text).startsWith("Não foi salva"))).toEqual([]);
  });
});

describe("balão da mensagem não suportada (CHAT 31.16)", () => {
  it("usa o balão do aviso, com o ícone de informação", () => {
    const { body: _body, ...rest } = message({ author: BRUNO, kind: "poll" });
    render(React.createElement(MessageBubble, { isOwn: false, message: rest, showAuthor: true }));

    expect(texts()).toContain("Mensagem não suportada nesta versão");
    expect(renderer.root.findAllByType(Icon).map((icon) => icon.props.name)).toContain("info");
  });
});

describe("item indisponível sem conexão (CHAT 31.01, 31.11 e 031-4)", () => {
  const sectionAt = (options = {}) =>
    changeSectionOf(message(), {
      viewerId: ANA.id,
      viewer: { canPublish: true },
      now: START + 3 * MINUTE,
      onEdit: jest.fn(),
      onDelete: jest.fn(),
      ...options,
    });

  it("(031-5) com conexão, 'Editar' na cor escura dos demais itens, e 'Excluir' em vermelho", () => {
    const [edit, remove] = sectionAt().items;

    expect(edit.labelColor).toBeUndefined();
    expect(edit.iconColor).toBe(colors.palette.grey[900]);
    expect(remove.labelColor).toBe(colors.palette.red[700]);
  });

  it("sem conexão, 'Editar' e 'Excluir' ficam em cinza, sem esmaecer, e a faixa diz que voltam", () => {
    const section = sectionAt({ isOffline: true });

    for (const item of section.items) {
      expect(item).toMatchObject({
        disabled: true,
        dimmed: false,
        labelColor: colors.palette.grey[500],
        iconColor: colors.palette.grey[500],
      });
    }
    expect(offlineNoticeOfSection(section)).toBe(OFFLINE_EDIT_DELETE_NOTICE);
  });

  it("o menu não esmaece o item com dimmed: false, e continua esmaecendo o disabled sem ele", () => {
    const flat = (style) => Object.assign({}, ...[style].flat(Infinity).filter(Boolean));
    const item = (id, extra) => ({ id, icon: "copy", label: id, disabled: true, onPress: jest.fn(), ...extra });
    render(
      React.createElement(MessageActions, {
        message: message(),
        onClose: jest.fn(),
        sections: [{ id: "s", items: [item("cinza", { dimmed: false }), item("padrao")] }],
      }),
    );

    const styleOf = (label) => {
      const node = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: label });
      return flat(node.props.style({ pressed: false }));
    };
    expect(styleOf("cinza").opacity).toBeUndefined();
    expect(styleOf("padrao").opacity).toBe(0.45);
  });
});

describe("cor fixa do nome do autor (CHAT 31.10 e 31.16; 031-12)", () => {
  it("a paleta é a dos frames, e a mesma pessoa tem sempre a mesma cor", () => {
    expect(AUTHOR_COLORS).toEqual([colors.palette.primary[600], colors.palette.yellow[800], colors.palette.green[700]]);
    expect(authorColorOf("user-2")).toBe(authorColorOf("user-2"));
    const used = new Set(["user-1", "user-2", "user-3", "user-4", "user-5", "user-6"].map(authorColorOf));
    expect(used.size).toBeGreaterThan(1);
  });

  const authorText = (name) =>
    renderer.root.findAllByType(Text).find((node) => node.props.children === name);
  const colorOf = (node) => Object.assign({}, ...[node.props.style].flat().filter(Boolean)).color;

  it("o nome no balão comum do grupo usa a cor da pessoa", () => {
    render(React.createElement(MessageBubble, { isOwn: false, message: message({ author: BRUNO }), showAuthor: true }));

    expect(colorOf(authorText("Bruno Costa"))).toBe(authorColorOf(BRUNO.id));
  });

  it("o nome no balão do aviso usa a mesma cor", () => {
    const { body: _body, ...rest } = message({ author: BRUNO, deletion: { by: "author", deletedAt: "x" } });
    render(React.createElement(MessageBubble, { isOwn: false, message: rest, showAuthor: true }));

    expect(colorOf(authorText("Bruno Costa"))).toBe(authorColorOf(BRUNO.id));
  });
});
