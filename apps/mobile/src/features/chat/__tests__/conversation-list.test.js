// Lista de conversas sobre o mock de cliente do Chat (SPEC-022, T046): o canal
// geral e o canal da propriedade identificáveis pelo tipo (cenário 2.1), a
// ordem da API, a paginação por cursor e os estados de carregamento, erro e
// sem conexão.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };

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
    useLocalSearchParams: () => ({}),
  };
});
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { Text } = require("react-native");
const Button = require("@/components/ui/Button").default;
const StateCard = require("@/components/ui/StateCard").default;
const { ListLoadingCaption, SkeletonRows } = require("@/features/chat/components/ChatParts");
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const {
  CONVERSATION_KIND,
  conversationAccessibilityLabel,
  describeConversation,
  formatLastActivity,
  loadFailureOf,
  LOAD_FAILURE,
  mergeConversationPages,
} = require("@/features/chat/conversation-presentation");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const {
  MOCK_CHAT_CONVERSATION_IDS: IDS,
  chatPropertyOf,
} = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;

const { CHANNEL_KIND } = chatService;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Carlos Menezes, das fixtures de Usuários, lotado no Hotel Manaus.
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });

let renderer;

async function render(user = CARLOS) {
  mockSession.user = user;
  await act(async () => {
    renderer = create(React.createElement(ConversationListScreen));
  });
}

const rows = () => renderer.root.findAllByType(ConversationRow);
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const buttonWithLabel = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.restoreAllMocks();
  router.push.mockClear();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("tipos de conversa", () => {
  it("(cenário 2.1) mostra o canal geral e o canal da propriedade, identificáveis pelo tipo", async () => {
    await render(CARLOS);

    const conversations = rows().map((row) => row.props.conversation);
    const general = conversations.find((item) => item.channelKind === CHANNEL_KIND.GENERAL);
    const property = conversations.find((item) => item.channelKind === CHANNEL_KIND.PROPERTY);

    expect(describeConversation(general)).toMatchObject({
      kind: CONVERSATION_KIND.GENERAL_CHANNEL,
      title: "Rede Andrade — Geral",
      typeLabel: "Canal geral",
      badge: "Canal",
    });
    const propertyName = chatPropertyOf(property.property.id).name;
    expect(describeConversation(property)).toMatchObject({
      kind: CONVERSATION_KIND.PROPERTY_CHANNEL,
      title: propertyName,
      typeLabel: "Canal da propriedade",
      badge: "Canal",
    });

    // O tipo aparece na tela, na etiqueta e na segunda linha (CHAT 22.03), e
    // no leitor de tela, não só no ícone.
    expect(texts()).toEqual(
      expect.arrayContaining(["Rede Andrade — Geral", "Canal", "Canal da sua propriedade"]),
    );
    expect(conversationAccessibilityLabel(property)).toBe(`${propertyName}, Canal da propriedade`);
  });

  it("distingue 1 pra 1, grupo e canal manual, e o colega inativo leva (inativo)", async () => {
    await render(ADMIN);

    const byId = Object.fromEntries(
      rows().map((row) => [row.props.conversation.id, describeConversation(row.props.conversation)]),
    );

    expect(byId[IDS.direct]).toMatchObject({
      kind: CONVERSATION_KIND.DIRECT,
      typeLabel: "Conversa 1 pra 1",
    });
    expect(byId[IDS.direct].avatar).not.toBeNull();
    expect(byId[IDS.directInactive].title).toMatch(/\(inativo\)$/);
    expect(byId[IDS.direct].badge).toBeNull();
    expect(byId[IDS.group]).toMatchObject({
      kind: CONVERSATION_KIND.GROUP,
      title: "Turno da noite",
      typeLabel: "Grupo",
      badge: "Grupo",
    });
    expect(byId[IDS.manualChannel]).toMatchObject({
      kind: CONVERSATION_KIND.MANUAL_CHANNEL,
      title: "Gerentes regionais",
      typeLabel: "Canal",
    });
  });

  it("a propriedade sem nome (Estrutura fora) ainda aparece como canal da propriedade", () => {
    expect(
      describeConversation({ type: "channel", channelKind: CHANNEL_KIND.PROPERTY, property: { id: "p" } }),
    ).toMatchObject({ title: "Canal da propriedade", typeLabel: "Canal da propriedade" });
  });

  it("nunca mostra telefone nem e-mail do colega (DEC-003 q3)", () => {
    const presentation = describeConversation({
      type: "direct",
      counterpart: {
        id: "user-9",
        name: "Ana",
        status: "active",
        jobTitle: { id: "j", name: "Recepcionista" },
        property: { id: "p", name: "Hotel Centro" },
        email: "ana@sura.test",
        phone: "11999999999",
      },
    });

    expect(presentation.detail).toBe("Recepcionista · Hotel Centro");
    expect(JSON.stringify(presentation)).not.toMatch(/ana@sura\.test|11999999999/);
  });
});

describe("ordem e paginação", () => {
  it("mantém a ordem da API e abre a conversa tocada", async () => {
    const { items } = await chatService.listConversations({}, { roles: ADMIN.roles, userId: ADMIN.id });

    await render(ADMIN);

    expect(rows().map((row) => row.props.conversation.id)).toEqual(items.map((item) => item.id));

    await act(async () => {
      rows()[0].props.onPress(rows()[0].props.conversation);
    });
    // SPEC-026 (T030): a rota leva por onde abrir, do próprio item da lista.
    expect(router.push.mock.calls[0][0]).toMatch(
      new RegExp(`^/chat/${encodeURIComponent(items[0].id)}\\?open=(latest|unread&)`),
    );
  });

  it("carrega a página seguinte pelo cursor e junta as conversas", async () => {
    const summary = (id) => ({
      id,
      type: "group",
      name: `Grupo ${id}`,
      readOnly: false,
      lastActivityAt: "2026-12-01T12:00:00Z",
      viewer: { role: "member", canPublish: true, canManageParticipants: false, canLeave: true },
    });
    const spy = jest
      .spyOn(chatService, "listConversations")
      .mockResolvedValueOnce({ items: [summary("a"), summary("b")], nextCursor: "cursor-1" })
      .mockResolvedValueOnce({ items: [summary("b"), summary("c")], nextCursor: null });

    await render(CARLOS);
    expect(rows()).toHaveLength(2);

    await act(async () => {
      await buttonWithLabel("Carregar mais conversas").props.onPress();
    });

    expect(spy).toHaveBeenLastCalledWith({ cursor: "cursor-1" }, { roles: CARLOS.roles, userId: CARLOS.id });
    expect(rows().map((row) => row.props.conversation.id)).toEqual(["a", "b", "c"]);
    expect(buttonWithLabel("Carregar mais conversas")).toBeUndefined();
  });

  it("junta páginas sem repetir conversa", () => {
    expect(mergeConversationPages([{ id: "a" }, { id: "b" }], [{ id: "b" }, { id: "c" }])).toEqual([
      { id: "a" },
      { id: "b" },
      { id: "c" },
    ]);
  });
});

describe("conversa de que a pessoa saiu (cenário 2.7; DEC-086 q1; CHAT 26.14; T063)", () => {
  const Icon = require("@/components/ui/Icon").default;
  const { colors } = require("@/theme");
  const {
    MOCK_CHAT_HISTORY_FIXTURE: FIXTURE,
    propertyChannelIdOf,
  } = require("@/services/mocks/fixtures/chat-fixtures");
  const PERSON_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "gestor-setor@sura.test");
  const PERSON = Object.freeze({ id: PERSON_ACCOUNT.id, roles: [...PERSON_ACCOUNT.roles] });
  const flat = (node) => Object.assign({}, ...[node.props.style].flat(3).filter(Boolean));
  const rowOf = (id) => rows().find((row) => row.props.conversation.id === id);

  it.each([
    ["saiu", IDS.formerLeftGroup, "Você saiu deste grupo"],
    ["removida", IDS.formerRemovedGroup, "Participação encerrada"],
    ["transferida", propertyChannelIdOf(FIXTURE.oldPropertyId), "Transferência para outra propriedade"],
  ])("o mock lista a conversa (%s) e a linha fica só leitura, com a prévia do motivo", async (_, id, preview) => {
    await render(PERSON);
    const row = rowOf(id);

    expect(row).toBeDefined();
    expect(row.props.conversation.viewer.leftAt).toBeTruthy();
    const previewText = row.findAllByType(Text).find((node) => node.props.children === preview);
    expect(previewText).toBeDefined();
    expect(flat(previewText).color).toBe(colors.text.muted);
    const title = row.findAllByType(Text)[0];
    expect(flat(title).color).toBe(colors.text.muted);
    expect(row.findAllByType(Icon).map((node) => node.props.name)).toContain("lock");
    expect(row.findAllByProps({ accessibilityLabel: "Mensagem não lida" })).toHaveLength(0);
  });

  it("o toque abre a conversa", async () => {
    await render(PERSON);
    const row = rowOf(IDS.formerRemovedGroup);

    await act(async () => {
      row.findByProps({ accessibilityRole: "button" }).props.onPress();
    });
    expect(router.push).toHaveBeenCalledWith(
      `/chat/${encodeURIComponent(IDS.formerRemovedGroup)}?open=latest`,
    );
  });
});

describe("estados", () => {
  it("carregamento mostra o cartão em esqueleto e \"Carregando conversas…\" abaixo (CHAT 22.02)", async () => {
    jest.spyOn(chatService, "listConversations").mockReturnValue(new Promise(() => {}));

    await render(CARLOS);

    expect(renderer.root.findByType(ListLoadingCaption).props.label).toBe("Carregando conversas…");
    expect(renderer.root.findAllByType(SkeletonRows)).toHaveLength(1);
    expect(rows()).toHaveLength(0);
  });

  it("ao carregar mais, as conversas que chegaram ficam, com o esqueleto abaixo (CHAT 22.02)", async () => {
    const summary = (id) => ({
      id,
      type: "group",
      name: `Grupo ${id}`,
      readOnly: false,
      lastActivityAt: "2026-12-01T12:00:00Z",
      viewer: { role: "member", canPublish: true, canManageParticipants: false, canLeave: true },
    });
    jest
      .spyOn(chatService, "listConversations")
      .mockResolvedValueOnce({ items: [summary("a"), summary("b")], nextCursor: "cursor-1" })
      .mockReturnValueOnce(new Promise(() => {}));

    await render(CARLOS);
    expect(renderer.root.findAllByType(ListLoadingCaption)).toHaveLength(0);

    await act(async () => {
      buttonWithLabel("Carregar mais conversas").props.onPress();
    });

    expect(rows().map((row) => row.props.conversation.id)).toEqual(["a", "b"]);
    expect(rows()[1].props.isLast).toBe(false);
    expect(renderer.root.findAllByType(SkeletonRows)).toHaveLength(1);
    expect(renderer.root.findByType(ListLoadingCaption).props.label).toBe("Carregando conversas…");
    expect(buttonWithLabel("Carregar mais conversas")).toBeUndefined();
  });

  it("erro mostra a falha com Tentar novamente", async () => {
    const spy = jest
      .spyOn(chatService, "listConversations")
      .mockRejectedValueOnce(
        new ApiRequestError("Indisponível", { status: 503, code: "SERVICE_UNAVAILABLE" }),
      );

    await render(CARLOS);

    expect(texts()).toContain("Não foi possível carregar as conversas");
    expect(rows()).toHaveLength(0);

    await act(async () => {
      buttonWithLabel("Tentar novamente").props.onPress();
    });

    expect(spy).toHaveBeenCalledTimes(2);
    expect(rows().length).toBeGreaterThan(0);
  });

  it("sem conexão mostra o aviso de sem conexão e bloqueia a criação (CHAT 22.21)", async () => {
    jest
      .spyOn(chatService, "listConversations")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await render(CARLOS);

    expect(texts()).toContain("Sem conexão");
    expect(buttonWithLabel("Tentar novamente")).toBeDefined();
    expect(rows()).toHaveLength(0);
    expect(buttonWithLabel("Nova conversa").props.disabled).toBe(true);
    expect(texts()).toContain("Criar conversa e grupo fica disponível quando a conexão voltar.");
  });

  it("(CHAT 22.03) com só os canais automáticos, convida a começar uma conversa", async () => {
    const automatic = (id, channelKind) => ({
      id,
      type: "channel",
      channelKind,
      property: channelKind === CHANNEL_KIND.PROPERTY ? { id: "p", name: "Hotel Batel" } : undefined,
      readOnly: false,
      lastActivityAt: "2026-12-01T08:00:00Z",
      viewer: { role: "member", canPublish: false, canManageParticipants: false, canLeave: false },
    });
    jest.spyOn(chatService, "listConversations").mockResolvedValue({
      items: [automatic("geral", CHANNEL_KIND.GENERAL), automatic("prop", CHANNEL_KIND.PROPERTY)],
      nextCursor: null,
    });

    await render(CARLOS);

    expect(rows()).toHaveLength(2);
    expect(texts()).toEqual(expect.arrayContaining(["Comece uma conversa", "2 conversas"]));
    // O lápis na folha do frame (AJUSTE-002).
    expect(renderer.root.findByType(StateCard).props.icon).toBe("message-plus");
  });

  it("(CHAT 22.01) um só botão, fixo, abre a nova conversa, de onde se cria o grupo", async () => {
    await render(CARLOS);

    expect(buttonWithLabel("Criar grupo")).toBeUndefined();
    expect(texts()).toEqual(expect.arrayContaining(["Chat", "Converse com a equipe da rede."]));

    await act(async () => {
      buttonWithLabel("Nova conversa").props.onPress();
    });
    expect(router.push).toHaveBeenCalledWith("/chat/new");
  });

  it("classifica as falhas", () => {
    expect(loadFailureOf(null)).toBeNull();
    expect(loadFailureOf({ status: 0, code: "REQUEST_TIMEOUT" })).toBe(LOAD_FAILURE.OFFLINE);
    expect(loadFailureOf({ status: 404, code: "CONVERSATION_NOT_FOUND" })).toBe(LOAD_FAILURE.NOT_FOUND);
    expect(loadFailureOf({ status: 503, code: "SERVICE_UNAVAILABLE" })).toBe(LOAD_FAILURE.ERROR);
  });

  it("formata a última atividade", () => {
    const now = new Date(2026, 11, 1, 18, 0);

    expect(formatLastActivity(new Date(2026, 11, 1, 9, 5).toISOString(), now)).toBe("09:05");
    expect(formatLastActivity(new Date(2026, 10, 30, 9, 5).toISOString(), now)).toBe("Ontem");
    expect(formatLastActivity(new Date(2026, 10, 8, 9, 5).toISOString(), now)).toBe("08/11");
    expect(formatLastActivity("inválida", now)).toBe("");
  });
});
