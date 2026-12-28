// Telas da edição de mensagens (SPEC-031, T022, T041 a T045; CHAT 31.01, 31.02,
// 31.04, 31.05, 31.06 e 31.11): a seção de ações desta spec no menu por seções
// (plano, N15), o selo do tempo restante por `editableUntil`, o modo de edição
// no campo de escrever com o salvar desabilitado sem texto (DEC-100 q1), o
// "editada" ao lado da hora, o erro do prazo vencido abaixo do balão com
// "Enviar como nova mensagem" (T042 e T046; CHAT 31.07) e o fluxo inteiro na
// conversa, sobre o mock de cliente do Chat.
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
const Icon = require("@/components/ui/Icon").default;
const Composer = require("@/features/chat/components/Composer").default;
const MessageActions = require("@/features/chat/components/MessageActions").default;
const {
  changeSectionOf,
  NOT_AUTHOR_NOTE,
  OFFLINE_ITEM_DESCRIPTION,
  remainingNoticeOf,
  WINDOW_CLOSED_NOTE,
} = require("@/features/chat/components/MessageActions/change-sections");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const SECOND = 1000;
const MINUTE = 60 * SECOND;
const START = Date.parse("2026-12-04T12:00:00Z");
const ANA = { id: "user-1", name: "Ana Lima", status: "active" };
const BRUNO = { id: "user-2", name: "Bruno Costa", status: "active" };
const VIEWER = Object.freeze({ canPublish: true, canModerateMessages: false });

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

let renderer;

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);

afterEach(() => {
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("seção de ações desta spec (CHAT 31.01, 31.02, 31.04 e 31.11)", () => {
  const sectionAt = (target, options = {}) =>
    changeSectionOf(target, { viewerId: ANA.id, viewer: VIEWER, now: START + 3 * MINUTE, onEdit: jest.fn(), ...options });

  it("(cenário 1.7, FR-008) a própria mensagem no prazo: 'Editar' e o tempo restante por editableUntil", () => {
    const section = sectionAt(message());

    expect(section.items.map((item) => item.label)).toEqual(["Editar"]);
    expect(section.items[0].disabled).toBe(false);
    expect(section.badge).toEqual({ icon: "clock", text: "Editar e excluir disponíveis por mais 12 min" });
    expect(section.note).toBeUndefined();
  });

  it("o tempo restante vem de editableUntil, não de createdAt + 15 minutos", () => {
    // O servidor mandou uma janela de 5 minutos.
    const section = sectionAt(message({ editableUntil: new Date(START + 5 * MINUTE).toISOString() }));

    expect(section.badge.text).toBe("Editar e excluir disponíveis por mais 2 min");
  });

  it("arredonda os minutos para cima, até o último", () => {
    expect(remainingNoticeOf(11 * MINUTE + 30 * SECOND)).toBe("Editar e excluir disponíveis por mais 12 min");
    expect(remainingNoticeOf(20 * SECOND)).toBe("Editar e excluir disponíveis por mais 1 min");
  });

  it("(cenário 1.3, CHAT 31.02) depois do prazo, 'Editar' some e fica a nota", () => {
    const section = sectionAt(message(), { now: START + 15 * MINUTE });

    expect(section.items).toEqual([]);
    expect(section.badge).toBeUndefined();
    expect(section.note).toBe(WINDOW_CLOSED_NOTE);
  });

  it("(cenário 1.4, CHAT 31.04) a mensagem de outra pessoa não tem 'Editar'", () => {
    const section = sectionAt(message({ author: BRUNO, editableUntil: undefined }));

    expect(section.items).toEqual([]);
    expect(section.badge).toBeUndefined();
    expect(section.note).toBe(NOT_AUTHOR_NOTE);
  });

  it("sem poder escrever na conversa, não há 'Editar' (o selo fica para excluir)", () => {
    const section = sectionAt(message(), { viewer: { ...VIEWER, canPublish: false } });

    expect(section.items).toEqual([]);
    expect(section.badge).toBeDefined();
  });

  it("(CHAT 31.11) sem conexão, 'Editar' aparece indisponível, sem o selo", () => {
    const onEdit = jest.fn();
    const section = sectionAt(message(), { isOffline: true, onEdit });

    expect(section.items).toHaveLength(1);
    expect(section.items[0]).toMatchObject({
      label: "Editar",
      disabled: true,
      description: OFFLINE_ITEM_DESCRIPTION,
    });
    expect(section.badge).toBeUndefined();
  });

  it("a mensagem excluída ou de tipo desconhecido não tem nada desta seção", () => {
    const { body: _body, ...deleted } = message({ deletion: { by: "author", deletedAt: "x" } });

    expect(sectionAt(deleted)).toEqual({ id: "change", items: [] });
    // `sticker` passou a ser conhecida (SPEC-030, história 4); `taskCreated`, ainda não.
    expect(sectionAt(message({ kind: "taskCreated" }))).toEqual({ id: "change", items: [] });
  });
});

describe("menu de ações (T022, formato N15)", () => {
  function renderMenu(sections, onClose = jest.fn()) {
    act(() => {
      renderer = create(React.createElement(MessageActions, { message: message(), sections, onClose }));
    });
  }

  it("mostra o selo no topo e o item com a cor do rótulo; o toque fecha e entrega a mensagem", () => {
    const onEdit = jest.fn();
    const onClose = jest.fn();
    renderMenu([changeSectionOf(message(), { viewerId: ANA.id, viewer: VIEWER, now: START, onEdit })], onClose);

    expect(texts()).toContain("Editar e excluir disponíveis por mais 15 min");
    const item = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: "Editar" });
    act(() => item.props.onPress());

    expect(onClose).toHaveBeenCalled();
    expect(onEdit).toHaveBeenCalledWith(expect.objectContaining({ id: "msg-1" }));
  });

  it("sem conexão, o item indisponível não responde (CHAT 31.11)", () => {
    renderMenu([
      changeSectionOf(message(), { viewerId: ANA.id, viewer: VIEWER, now: START, isOffline: true, onEdit: jest.fn() }),
    ]);

    const item = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: "Editar" });
    expect(item.props.disabled).toBe(true);
    expect(texts()).toContain(OFFLINE_ITEM_DESCRIPTION);
  });
});

describe("campo de escrever no modo de edição (CHAT 31.05; cenário 1.6)", () => {
  function editState(changes = {}) {
    return {
      isEditing: true,
      messageId: "msg-1",
      original: "Pode liberar até as 13h.",
      draft: "Pode liberar até as 13h.",
      canSave: false,
      setDraft: jest.fn(),
      save: jest.fn(),
      cancel: jest.fn(),
      ...changes,
    };
  }

  function renderComposer(edit) {
    act(() => {
      renderer = create(React.createElement(Composer, { edit, onSend: jest.fn() }));
    });
  }

  const saveButton = () => renderer.root.findByProps({ accessibilityLabel: "Salvar edição" });

  it("mostra 'Editando mensagem' com o texto atual e o campo com o texto da edição", () => {
    renderComposer(editState({ draft: "Pode liberar até as 14h." }));

    expect(texts()).toEqual(expect.arrayContaining(["Editando mensagem", "Pode liberar até as 13h."]));
    expect(renderer.root.findByType(TextInput).props.value).toBe("Pode liberar até as 14h.");
    // O lápis e o "x" do Figma (AJUSTE-002).
    const icons = renderer.root.findAllByType(Icon).map((icon) => icon.props.name);
    expect(icons).toEqual(expect.arrayContaining(["pencil", "x"]));
  });

  it("salvar fica desabilitado sem canSave (vazio ou só espaços), sem mensagem de erro", () => {
    const edit = editState({ draft: "   " });
    renderComposer(edit);

    expect(saveButton().props.disabled).toBe(true);
    expect(texts()).not.toContain("A mensagem passou do limite de 4.000 caracteres.");
  });

  it("digitar muda o rascunho, salvar chama save e o 'x' cancela", () => {
    const edit = editState({ draft: "Pode liberar até as 14h.", canSave: true });
    renderComposer(edit);

    act(() => renderer.root.findByType(TextInput).props.onChangeText("Pode liberar até as 15h."));
    expect(edit.setDraft).toHaveBeenCalledWith("Pode liberar até as 15h.");

    expect(saveButton().props.disabled).toBe(false);
    act(() => saveButton().props.onPress());
    expect(edit.save).toHaveBeenCalledTimes(1);

    act(() => renderer.root.findByProps({ accessibilityLabel: "Cancelar edição" }).props.onPress());
    expect(edit.cancel).toHaveBeenCalledTimes(1);
  });

  it("sem edição, o campo volta a enviar", () => {
    renderComposer({ isEditing: false });

    expect(renderer.root.findAllByProps({ accessibilityLabel: "Salvar edição" })).toHaveLength(0);
    expect(renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" })).toBeTruthy();
  });
});

describe("'editada' no balão (CHAT 31.06, T043)", () => {
  function renderBubble(target) {
    act(() => {
      renderer = create(React.createElement(MessageBubble, { isOwn: true, message: target }));
    });
  }

  it("aparece com editedAt, ao lado da hora", () => {
    renderBubble(message({ editedAt: new Date(START + MINUTE).toISOString() }));

    expect(texts()).toContain("editada");
  });

  it("não aparece na mensagem não editada", () => {
    renderBubble(message());

    expect(texts()).not.toContain("editada");
  });
});

describe("prazo vencido abaixo do balão (CHAT 31.07)", () => {
  const ERROR_TEXT = "Não foi editada: o prazo de 15 minutos acabou";

  it("mostra o aviso e 'Enviar como nova mensagem', que chama onSendAsNew", () => {
    const onSendAsNew = jest.fn();
    act(() => {
      renderer = create(
        React.createElement(MessageBubble, { isOwn: true, message: message(), editExpired: true, onSendAsNew }),
      );
    });

    expect(texts()).toEqual(expect.arrayContaining([ERROR_TEXT, "Enviar como nova mensagem"]));
    act(() => renderer.root.findByProps({ accessibilityLabel: "Enviar como nova mensagem" }).props.onPress());
    expect(onSendAsNew).toHaveBeenCalledTimes(1);
  });

  it("sem editExpired, nada aparece", () => {
    act(() => {
      renderer = create(React.createElement(MessageBubble, { isOwn: true, message: message(), onSendAsNew: jest.fn() }));
    });

    expect(texts()).not.toContain(ERROR_TEXT);
    expect(renderer.root.findAllByProps({ accessibilityLabel: "Enviar como nova mensagem" })).toHaveLength(0);
  });
});

describe("na conversa, sobre o mock (cenário 1.1)", () => {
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

  async function openEdit(body, clientMessageId) {
    const sent = await chatService.sendMessage(
      IDS.group,
      { clientMessageId, body },
      { roles: CARLOS.roles, userId: CARLOS.id },
    );
    mockSession.user = CARLOS;
    mockParams.id = IDS.group;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();

    const bubble = renderer.root
      .findAll((node) => node.props.onLongPress && String(node.props.accessibilityLabel).includes(body))
      .at(0);
    await act(async () => bubble.props.onLongPress());
    const editItem = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: "Editar" });
    await act(async () => editItem.props.onPress());

    return sent;
  }

  it("(cenário 1.8) prazo vencido: o campo sai da edição, o aviso fica no balão, e o texto vai como mensagem nova", async () => {
    const sent = await openEdit("Original", "00000000-0000-4000-8000-000000000902");
    await act(async () => renderer.root.findByType(TextInput).props.onChangeText("Corrigido"));

    // A edição chega ao servidor depois do prazo (caso de borda: minuto 14, salvo no 16).
    jest.spyOn(Date, "now").mockReturnValue(Date.parse(sent.editableUntil) + MINUTE);
    await act(async () => renderer.root.findByProps({ accessibilityLabel: "Salvar edição" }).props.onPress());
    await settle();

    expect(renderer.root.findByType(Composer).props.edit.isEditing).toBe(false);
    expect(renderer.root.findByType(TextInput).props.value).toBe("");
    expect(texts()).toEqual(
      expect.arrayContaining(["Não foi editada: o prazo de 15 minutos acabou", "Enviar como nova mensagem"]),
    );

    await act(async () =>
      renderer.root.findByProps({ accessibilityLabel: "Enviar como nova mensagem" }).props.onPress(),
    );
    await settle();

    expect(texts()).not.toContain("Não foi editada: o prazo de 15 minutos acabou");
    const page = await chatService.listConversationMessages(IDS.group, {}, { roles: CARLOS.roles, userId: CARLOS.id });
    const original = page.items.find((item) => item.id === sent.id);
    expect(original).toMatchObject({ body: "Original" });
    expect(original.editedAt).toBeUndefined();
    const copies = page.items.filter((item) => item.id !== sent.id && item.body === "Corrigido");
    expect(copies).toHaveLength(1);
    expect(copies[0].clientMessageId).not.toBe(sent.clientMessageId);
  });

  it("toque longo, 'Editar', salvar: o balão mostra o texto novo com 'editada' e o aviso", async () => {
    const sent = await chatService.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000901", body: "Reunião às 9h" },
      { roles: CARLOS.roles, userId: CARLOS.id },
    );
    mockSession.user = CARLOS;
    mockParams.id = IDS.group;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();

    const bubble = renderer.root
      .findAll((node) => node.props.onLongPress && String(node.props.accessibilityLabel).includes("Reunião às 9h"))
      .at(0);
    await act(async () => bubble.props.onLongPress());

    expect(texts().some((text) => /^Editar e excluir disponíveis por mais \d+ min$/.test(text))).toBe(true);
    const editItem = renderer.root.findByProps({ accessibilityRole: "menuitem", accessibilityLabel: "Editar" });
    await act(async () => editItem.props.onPress());

    expect(renderer.root.findByType(Composer).props.edit).toMatchObject({ isEditing: true, messageId: sent.id });
    const input = renderer.root.findByType(TextInput);
    expect(input.props.value).toBe("Reunião às 9h");

    await act(async () => input.props.onChangeText("Reunião às 10h"));
    await act(async () => renderer.root.findByProps({ accessibilityLabel: "Salvar edição" }).props.onPress());
    await settle();

    expect(texts()).toEqual(expect.arrayContaining(["Reunião às 10h", "editada", "Mensagem editada."]));
    expect(renderer.root.findByType(Composer).props.edit.isEditing).toBe(false);
  });

  // T040: os casos de "Editar" no menu da conversa de verdade, pelo toque longo.
  async function openActions(body) {
    mockSession.user = CARLOS;
    mockParams.id = IDS.group;
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();

    const bubble = renderer.root
      .findAll((node) => node.props.onLongPress && String(node.props.accessibilityLabel).includes(body))
      .at(0);
    await act(async () => bubble.props.onLongPress());
  }

  // `deep: false`: o item, sem os nós internos que repetem as mesmas propriedades.
  const editItems = () =>
    renderer.root.findAll(
      (node) => node.props.accessibilityRole === "menuitem" && node.props.accessibilityLabel === "Editar",
      { deep: false },
    );
  // Sem nenhuma ação com item, a folha não abre (o Modal fica com visible={false}).
  const menuOpen = () => renderer.root.findAllByProps({ accessibilityRole: "menu" }).length > 0;

  it("(cenário 1.3, CHAT 31.02) com o menu aberto, 'Editar' some quando passa editableUntil", async () => {
    const sent = await chatService.sendMessage(
      IDS.group,
      { clientMessageId: "00000000-0000-4000-8000-000000000903", body: "Saio às 18h" },
      { roles: CARLOS.roles, userId: CARLOS.id },
    );
    await openActions("Saio às 18h");
    expect(editItems()).toHaveLength(1);

    // O relógio passa de editableUntil; a contagem do menu vira no próximo segundo.
    jest.spyOn(Date, "now").mockReturnValue(Date.parse(sent.editableUntil) + SECOND);
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 1100));
    });

    // Sem "Editar" nem "Excluir". No menu único (SPEC-034, T070), a folha
    // continua com "Favoritar" e "Categorizar" e, no grupo, com "Informações da
    // mensagem" (SPEC-025, T047).
    expect(editItems()).toHaveLength(0);
    expect(menuOpen()).toBe(true);
    expect(texts()).not.toContain("Excluir");
    expect(texts()).toContain("Favoritar");
    expect(
      renderer.root
        .findAll((node) => node.props.accessibilityRole === "menuitem", { deep: false })
        .map((node) => node.props.accessibilityLabel),
    ).toContain("Informações da mensagem");
    expect(texts().some((text) => /^Editar e excluir disponíveis por mais/.test(String(text)))).toBe(false);
  });

  it("(cenário 1.4, CHAT 31.04) a mensagem de outra pessoa não tem 'Editar'", async () => {
    await openActions("Anotado ✅");

    // O participante comum não tem ação desta spec na mensagem de outra pessoa; no menu
    // único (SPEC-034, T070), a folha abre só com as da SPEC-034.
    expect(editItems()).toHaveLength(0);
    expect(menuOpen()).toBe(true);
    expect(texts()).not.toContain("Excluir");
    expect(texts()).toContain("Favoritar");
  });

  describe("sem conexão (CHAT 31.11)", () => {
    const Network = require("expo-network");
    const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
    const online = async () => ({ isConnected: true, isInternetReachable: true });

    afterEach(() => {
      act(() => realtimeClient.stop());
      Network.getNetworkStateAsync.mockImplementation(online);
    });

    it("'Editar' aparece indisponível e o toque não abre a edição", async () => {
      await chatService.sendMessage(
        IDS.group,
        { clientMessageId: "00000000-0000-4000-8000-000000000904", body: "Chego às 8h" },
        { roles: CARLOS.roles, userId: CARLOS.id },
      );
      Network.getNetworkStateAsync.mockImplementation(async () => ({ isConnected: false, isInternetReachable: false }));
      realtimeClient.start({ roles: CARLOS.roles, userId: CARLOS.id });
      await openActions("Chego às 8h");

      expect(realtimeClient.getSnapshot().isOffline).toBe(true);
      const [item] = editItems();
      expect(item.props.disabled).toBe(true);
      expect(texts()).toContain(OFFLINE_ITEM_DESCRIPTION);
      expect(texts().some((text) => /^Editar e excluir disponíveis por mais/.test(String(text)))).toBe(false);

      await act(async () => item.props.onPress?.());
      expect(renderer.root.findByType(Composer).props.edit.isEditing).toBe(false);
    });
  });
});
