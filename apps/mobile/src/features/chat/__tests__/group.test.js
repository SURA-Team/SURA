// Grupos sobre o mock de cliente do Chat (SPEC-022, T063 e T067): sem as ações
// de adicionar e remover para quem não é dono (cenário 3.4); confirmação antes
// de remover e antes de sair; a escolha do novo dono antes de o dono sair
// (cenário 3.6); o aviso de quem saiu na conversa (cenário 3.5); a criação do
// grupo, com quem cria como dono (cenário 3.1), os erros e o bloqueio sem
// conexão; e a adição de participantes (cenário 3.2).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = { id: undefined, created: undefined };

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
jest.mock("@/hooks/useAuth", () => () => ({ user: mockSession.user }));
jest.mock("@/components/ui/AppModal", () => "AppModal");

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { StyleSheet, Text } = require("react-native");
const Button = require("@/components/ui/Button").default;
const Icon = require("@/components/ui/Icon").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const { ALERT_TONES } = require("@/components/ui/InlineAlert");
const SearchField = require("@/components/ui/SearchField").default;
const TextField = require("@/components/ui/TextField").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const ConversationHeader = require("@/features/chat/components/ConversationHeader").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const ParticipantRow = require("@/features/chat/components/ParticipantRow").default;
const {
  GROUP_FAILURE,
  groupFailureOf,
  historyNoticesOf,
  mustChooseSuccessor,
  normalizeConversationName,
  validateGroupForm,
} = require("@/features/chat/group-model");
const { initialSearchFiltersOf } = require("@/features/chat/search-model");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { fontVariants } = require("@/theme");
const ConversationListScreen = require("../../../app/chat/index").default;
const NewConversationScreen = require("../../../app/chat/new").default;
const CreateConversationScreen = require("../../../app/chat/create").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const ConversationDetailsScreen = require("../../../app/chat/[id]/details").default;
const AddParticipantsScreen = require("../../../app/chat/[id]/add-participants").default;
const ChooseNewOwnerScreen = require("../../../app/chat/[id]/new-owner").default;

const { CHAT_ERROR_CODES, HISTORY_ACTION, PARTICIPANT_ROLE } = chatService;

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
// "Turno da noite" (IDS.group) é do administrador, com Carlos, Fernanda e a
// conta do gestor; em "Equipe de Manaus" (IDS.otherOwnerGroup), o dono é o
// gestor, e o administrador só participa.
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const RAFAEL_ID = "user-6";
const JOAO_ID = "user-4";

let renderer;

async function render(screen, user, conversationId, created) {
  mockSession.user = user;
  mockParams.id = conversationId;
  mockParams.created = created;
  await act(async () => {
    renderer = create(React.createElement(screen));
  });
}

async function press(node, ...args) {
  await act(async () => {
    await node.props.onPress(...args);
  });
}

// Digita e espera a busca sair do intervalo de digitação.
async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchField).props.onChangeText(value);
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 350));
  });
}

const contextOf = (user) => ({ roles: user.roles, userId: user.id });
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const alerts = () => renderer.root.findAllByType(InlineAlert);
// O botão com o rótulo, ou a ação tocável que o leva como título ou texto:
// "Adicionar" e "Sair do grupo" são link e opção em linha (CHAT 22.11).
const buttonWithLabel = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label) ??
  renderer.root.findAll(
    (node) =>
      typeof node.props.onPress === "function" &&
      (node.props.title === label ||
        (node.props.accessibilityRole === "button" &&
          node.findAll((child) => child.type === Text && child.props.children === label).length > 0)),
  )[0];
const participantRows = () => renderer.root.findAllByType(ParticipantRow);
const rowOf = (userId) =>
  participantRows().find((row) => row.props.participant.profile.id === userId);
const colleagueRows = () => renderer.root.findAllByType(ColleagueRow);
const modal = () => renderer.root.findByType("AppModal").props;

// Toca a ação principal da confirmação, como o AppModal faria.
async function confirmModal() {
  await act(async () => {
    await modal().primaryAction.onPress();
  });
}

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.restoreAllMocks();
  router.push.mockClear();
  router.replace.mockClear();
  router.dismissTo.mockClear();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("detalhe do grupo", () => {
  it("(cenário 3.4) sem as ações de adicionar e remover para quem não é dono", async () => {
    const conversation = await chatService.getConversation(IDS.otherOwnerGroup, contextOf(ADMIN));
    expect(conversation.viewer).toMatchObject({ canManageParticipants: false, canLeave: true });

    await render(ConversationDetailsScreen, ADMIN, IDS.otherOwnerGroup);

    expect(participantRows().length).toBeGreaterThan(1);
    expect(buttonWithLabel("Adicionar")).toBeUndefined();
    expect(participantRows().every((row) => row.props.onRemove === undefined)).toBe(true);
    // Sair continua disponível a qualquer participante (DEC-003 q4).
    expect(buttonWithLabel("Sair do grupo")).toBeDefined();
  });

  it("(cenário 3.4) o servidor recusa quem não é dono, mesmo direto na API", async () => {
    await expect(
      chatService.addConversationParticipants(IDS.otherOwnerGroup, { userIds: [RAFAEL_ID] }, contextOf(ADMIN)),
    ).rejects.toMatchObject({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED });
  });

  it("mostra os participantes com o dono primeiro e as ações de dono para o dono", async () => {
    await render(ConversationDetailsScreen, ADMIN, IDS.group);

    const [first, ...others] = participantRows();
    expect(first.props.participant).toMatchObject({
      role: PARTICIPANT_ROLE.OWNER,
      profile: { id: ADMIN.id },
    });
    // A própria pessoa aparece como "Você", com a etiqueta de dono (CHAT 22.11).
    expect(texts()).toEqual(expect.arrayContaining(["Detalhes do grupo", "Você", "Dono", "PARTICIPANTES · 4"]));
    expect(texts().some((text) => /^Grupo · 4 participantes · criado em \d{2}\/\d{2}\/\d{4}$/.test(text))).toBe(true);
    expect(buttonWithLabel("Adicionar")).toBeDefined();
    // Remover aparece para os demais, nunca para o dono nem para si.
    expect(first.props.onRemove).toBeUndefined();
    expect(others.every((row) => typeof row.props.onRemove === "function")).toBe(true);
  });

  it("\"Adicionar\" abre a busca de colegas", async () => {
    await render(ConversationDetailsScreen, ADMIN, IDS.group);

    await press(buttonWithLabel("Adicionar"));

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/add-participants`);
  });

  it("o resumo traz Silenciar, Buscar e Adicionar, nesta ordem; sem ser dono, os dois primeiros (CHAT 22.11 e 22.12)", async () => {
    const actions = () => texts().filter((text) => ["Silenciar", "Buscar", "Adicionar"].includes(text));

    await render(ConversationDetailsScreen, ADMIN, IDS.group);
    // O segundo "Adicionar" é o link ao lado de "PARTICIPANTES".
    expect(actions()).toEqual(["Silenciar", "Buscar", "Adicionar", "Adicionar"]);
    for (const label of ["Silenciar", "Buscar", "Adicionar"]) {
      const [text] = renderer.root.findAll((node) => node.type === Text && node.props.children === label);
      expect(StyleSheet.flatten(text.props.style)).toMatchObject({ fontSize: 13, lineHeight: 19 });
    }

    act(() => renderer.unmount());
    await render(ConversationDetailsScreen, ADMIN, IDS.otherOwnerGroup);
    expect(actions()).toEqual(["Silenciar", "Buscar"]);
  });

  it("\"Buscar\" abre a busca filtrada pelo grupo (AJUSTE-006)", async () => {
    await render(ConversationDetailsScreen, ADMIN, IDS.group);

    await press(buttonWithLabel("Buscar"));

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/chat/search",
      params: { conversationId: IDS.group },
    });
  });

  it("pede confirmação antes de remover (CHAT 22.15)", async () => {
    const remove = jest.spyOn(chatService, "removeConversationParticipant");

    await render(ConversationDetailsScreen, ADMIN, IDS.group);

    await act(async () => {
      rowOf(CARLOS.id).props.onRemove();
    });

    expect(remove).not.toHaveBeenCalled();
    expect(modal()).toMatchObject({
      visible: true,
      title: "Remover Carlos Menezes do grupo?",
      description: "Carlos Menezes deixa de receber as mensagens novas e não poderá mais escrever no grupo.",
      primaryAction: expect.objectContaining({ label: "Sim, remover" }),
      secondaryAction: { label: "Cancelar" },
    });

    // Cancelar fecha sem remover.
    await act(async () => {
      modal().onRequestClose();
    });
    expect(modal().visible).toBe(false);
    expect(remove).not.toHaveBeenCalled();

    await act(async () => {
      rowOf(CARLOS.id).props.onRemove();
    });
    await confirmModal();

    expect(remove).toHaveBeenCalledWith(IDS.group, CARLOS.id, contextOf(ADMIN));
    expect(modal().visible).toBe(false);
    expect(rowOf(CARLOS.id)).toBeUndefined();
  });

  it("pede confirmação antes de sair e volta à lista depois (CHAT 22.16)", async () => {
    const leave = jest.spyOn(chatService, "leaveConversation");

    await render(ConversationDetailsScreen, ADMIN, IDS.otherOwnerGroup);
    await press(buttonWithLabel("Sair do grupo"));

    expect(leave).not.toHaveBeenCalled();
    expect(router.push).not.toHaveBeenCalled();
    expect(modal()).toMatchObject({
      visible: true,
      title: "Sair do grupo?",
      description: "Você deixa de receber as mensagens novas. Os participantes verão que você saiu.",
      primaryAction: expect.objectContaining({ label: "Sim, sair do grupo" }),
      secondaryAction: { label: "Continuar no grupo" },
    });

    await confirmModal();

    expect(leave).toHaveBeenCalledWith(IDS.otherOwnerGroup, {}, contextOf(ADMIN));
    expect(router.dismissTo).toHaveBeenCalledWith("/chat");

    const { items } = await chatService.listConversations({}, contextOf(ADMIN));
    // DEC-086 q1 (SPEC-026): a conversa continua na lista, só para leitura.
    expect(items.find((item) => item.id === IDS.otherOwnerGroup).viewer.leftReason).toBe("left");
  });

  it("(cenário 3.6) o dono com outros participantes escolhe o novo dono antes de sair", async () => {
    const leave = jest.spyOn(chatService, "leaveConversation");

    await render(ConversationDetailsScreen, ADMIN, IDS.group);
    await press(buttonWithLabel("Sair do grupo"));

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/new-owner`);
    expect(modal().visible).toBe(false);
    expect(leave).not.toHaveBeenCalled();
  });

  it("(cenário 3.6) se a saída voltar com 409 de sucessor, leva à escolha do novo dono", async () => {
    jest.spyOn(chatService, "leaveConversation").mockRejectedValueOnce(
      new ApiRequestError("Escolha o novo dono", {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED,
      }),
    );

    await render(ConversationDetailsScreen, ADMIN, IDS.otherOwnerGroup);
    await press(buttonWithLabel("Sair do grupo"));
    await confirmModal();

    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.otherOwnerGroup}/new-owner`);
    expect(router.dismissTo).not.toHaveBeenCalled();
  });

  it("sem conexão ao remover, avisa e não remove", async () => {
    jest
      .spyOn(chatService, "removeConversationParticipant")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await render(ConversationDetailsScreen, ADMIN, IDS.group);
    await act(async () => {
      rowOf(CARLOS.id).props.onRemove();
    });
    await confirmModal();

    expect(alerts()[0].props).toMatchObject({ title: "Sem conexão", tone: ALERT_TONES.WARNING });
    expect(rowOf(CARLOS.id)).toBeDefined();
  });
});

describe("escolher o novo dono (cenário 3.6, CHAT 22.17)", () => {
  it("\"Transferir e sair\" tem o vermelho e a letra do frame", async () => {
    await render(ChooseNewOwnerScreen, ADMIN, IDS.group);

    const button = buttonWithLabel("Transferir e sair");
    const { style } = button.find((node) => typeof node.props.style === "function").props;
    expect(StyleSheet.flatten(style({ pressed: false }))).toMatchObject({
      backgroundColor: "#A9302D",
      borderColor: "#A9302D",
      borderRadius: 12,
    });
    expect(StyleSheet.flatten(button.findByType(Text).props.style)).toMatchObject({
      ...fontVariants.inter.semiBold,
      fontSize: 16,
      lineHeight: 20,
      color: "#FFFFFF",
    });
  });

  it("lista só os outros participantes e exige a escolha antes da confirmação", async () => {
    const leave = jest.spyOn(chatService, "leaveConversation");

    await render(ChooseNewOwnerScreen, ADMIN, IDS.group);

    const candidateIds = colleagueRows().map((row) => row.props.profile.id);
    expect(candidateIds).not.toContain(ADMIN.id);
    expect(candidateIds).toContain(CARLOS.id);
    expect(colleagueRows().every((row) => row.props.selected === false)).toBe(true);

    await press(buttonWithLabel("Transferir e sair"));

    expect(texts()).toContain("Escolha quem passa a ser o dono.");
    expect(modal().visible).toBe(false);
    expect(leave).not.toHaveBeenCalled();
  });

  it("confirma, sai e passa o grupo à pessoa escolhida, que vê o aviso de saída (cenário 3.5)", async () => {
    const leave = jest.spyOn(chatService, "leaveConversation");

    await render(ChooseNewOwnerScreen, ADMIN, IDS.group);

    const carlos = colleagueRows().find((row) => row.props.profile.id === CARLOS.id);
    await press(carlos, carlos.props.profile);
    expect(colleagueRows().find((row) => row.props.profile.id === CARLOS.id).props.selected).toBe(true);

    await press(buttonWithLabel("Transferir e sair"));

    expect(leave).not.toHaveBeenCalled();
    expect(modal()).toMatchObject({
      visible: true,
      title: "Sair do grupo?",
      description: "Carlos Menezes passa a ser o dono do grupo. Você deixa de receber as mensagens novas.",
      primaryAction: expect.objectContaining({ label: "Sim, sair do grupo" }),
      secondaryAction: { label: "Continuar no grupo" },
    });

    await confirmModal();

    expect(leave).toHaveBeenCalledWith(IDS.group, { newOwnerId: CARLOS.id }, contextOf(ADMIN));
    expect(router.dismissTo).toHaveBeenCalledWith("/chat");

    const group = await chatService.getConversation(IDS.group, contextOf(CARLOS));
    expect(group.owner).toMatchObject({ id: CARLOS.id });
    expect(group.viewer.role).toBe(PARTICIPANT_ROLE.OWNER);

    act(() => renderer.unmount());
    await render(ConversationScreen, CARLOS, IDS.group);

    expect(renderer.root.findByType(MessageArea).props.notices.map((notice) => notice.text)).toContain(
      "Administrador SURA saiu do grupo",
    );
    expect(texts()).toContain("Administrador SURA saiu do grupo");
  });

  it("se a pessoa escolhida saiu nesse meio-tempo, avisa e pede outra escolha", async () => {
    await render(ChooseNewOwnerScreen, ADMIN, IDS.group);

    const carlos = colleagueRows().find((row) => row.props.profile.id === CARLOS.id);
    await press(carlos, carlos.props.profile);
    await press(buttonWithLabel("Transferir e sair"));

    // Carlos sai antes da confirmação.
    await chatService.leaveConversation(IDS.group, {}, contextOf(CARLOS));
    await confirmModal();

    expect(router.dismissTo).not.toHaveBeenCalled();
    expect(alerts()[0].props.title).toBe("Escolha outro participante");
    expect(colleagueRows().map((row) => row.props.profile.id)).not.toContain(CARLOS.id);
    expect(colleagueRows().every((row) => row.props.selected === false)).toBe(true);
  });
});

describe("conversa do grupo", () => {
  it("o cabeçalho do grupo abre o detalhe; o da conversa 1 pra 1, não", async () => {
    await render(ConversationScreen, ADMIN, IDS.group);

    const header = renderer.root.findByType(ConversationHeader);
    await act(async () => {
      header.props.onOpenDetails();
    });
    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.group}/details`);

    act(() => renderer.unmount());
    await render(ConversationScreen, ADMIN, IDS.direct);

    expect(renderer.root.findByType(ConversationHeader).props.onOpenDetails).toBeUndefined();
  });

  it.each([
    ["grupo", IDS.group, "Turno da noite"],
    ["conversa 1 pra 1", IDS.direct, "Carlos Menezes"],
  ])("a lupa do cabeçalho abre a busca filtrada pela conversa: %s (AJUSTE-006, CHAT 24.01 e 24.04)", async (_, id, title) => {
    await render(ConversationScreen, ADMIN, id);

    const [lupa] = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Buscar na conversa" && typeof node.props.onPress === "function",
    );
    await press(lupa);

    expect(router.push).toHaveBeenCalledWith({
      pathname: "/chat/search",
      params: { conversationId: id },
    });
    // O nome não vai no endereço: o filtro o recebe pela memória.
    expect(initialSearchFiltersOf({ conversationId: id }).conversation).toEqual({ id, title });
  });

  it("(cenário 3.5) os demais veem o aviso de quem saiu, do mais antigo ao mais recente", () => {
    const notices = historyNoticesOf(
      [
        { id: "h3", action: HISTORY_ACTION.PARTICIPANT_LEFT, occurredAt: "2026-12-01T12:00:00Z", subject: { id: "user-3", name: "Fernanda Lima" } },
        { id: "h2", action: HISTORY_ACTION.PARTICIPANT_ADDED, occurredAt: "2026-12-01T11:00:00Z", subject: { id: "user-6", name: "Rafael Costa" } },
        { id: "h1", action: HISTORY_ACTION.PARTICIPANT_LEFT, occurredAt: "2026-12-01T10:00:00Z", subject: { id: "user-2", name: "Carlos Menezes" } },
      ],
      { type: "group" },
    );

    expect(notices.map((notice) => notice.text)).toEqual([
      "Carlos Menezes saiu do grupo",
      "Alguém adicionou Rafael Costa",
      "Fernanda Lima saiu do grupo",
    ]);
    expect(notices.map((notice) => notice.icon)).toEqual(["logout", "user-plus", "logout"]);
  });

  it("(CHAT 22.10) a criação e os adicionados juntos num aviso só, com \"Você\" para quem consulta", () => {
    const viewer = { id: "user-1", name: "Ana Prado" };
    const at = "2026-12-01T10:00:00Z";
    const notices = historyNoticesOf(
      [
        { id: "h4", action: HISTORY_ACTION.PARTICIPANT_ADDED, occurredAt: at, actor: viewer, subject: { id: "user-4", name: "Bruno Alves" } },
        { id: "h3", action: HISTORY_ACTION.PARTICIPANT_ADDED, occurredAt: at, actor: viewer, subject: { id: "user-3", name: "Ana Souza" } },
        { id: "h2", action: HISTORY_ACTION.PARTICIPANT_ADDED, occurredAt: at, actor: viewer, subject: { id: "user-2", name: "Carlos Pereira" } },
        { id: "h1", action: HISTORY_ACTION.CONVERSATION_CREATED, occurredAt: at, actor: viewer },
      ],
      { type: "group", name: "Recepção — Turno da noite" },
      new Date("2026-12-01T15:00:00Z"),
      "user-1",
    );

    expect(notices.map((notice) => notice.text)).toEqual([
      "Você criou o grupo “Recepção — Turno da noite”",
      "Você adicionou Carlos Pereira, Ana Souza e Bruno Alves",
    ]);
    expect(notices.every((notice) => notice.day === "Hoje")).toBe(true);
  });

  it("(CHAT 22.10) logo depois da criação, o aviso flutuante confirma", async () => {
    await render(ConversationScreen, ADMIN, IDS.group, "group");

    expect(texts()).toContain("Grupo criado. Os participantes já podem conversar.");
  });
});

describe("criar grupo", () => {
  async function typeName(value) {
    await act(async () => {
      renderer.root.findByType(TextField).props.onChangeText(value);
    });
  }

  async function pick(userId) {
    const row = colleagueRows().find((item) => item.props.profile.id === userId);
    await press(row, row.props.profile);
  }

  it("\"Novo grupo\", na nova conversa, abre a criação; sem conexão, a lista a bloqueia (CHAT 22.04)", async () => {
    await render(NewConversationScreen, CARLOS);
    await press(buttonWithLabel("Novo grupo"));
    expect(router.push).toHaveBeenCalledWith("/chat/create");

    act(() => renderer.unmount());
    jest
      .spyOn(chatService, "listConversations")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));
    await render(ConversationListScreen, CARLOS);

    expect(buttonWithLabel("Nova conversa").props.disabled).toBe(true);
  });

  it("mostra os erros quando falta nome ou participante, sem enviar", async () => {
    const createGroup = jest.spyOn(chatService, "createGroup");

    await render(CreateConversationScreen, CARLOS);
    await typeName("   ");
    await press(buttonWithLabel("Criar grupo"));

    expect(createGroup).not.toHaveBeenCalled();
    // Textos do CHAT 22.08.
    expect(texts()).toEqual(
      expect.arrayContaining([
        "Revise os campos destacados para criar o grupo.",
        "Informe o nome do grupo",
        "Escolha pelo menos um participante",
        "PARTICIPANTES · NENHUM SELECIONADO",
      ]),
    );
  });

  it("(cenário 3.1) cria o grupo sem os espaços das pontas e o abre, com quem criou como dono", async () => {
    const createGroup = jest.spyOn(chatService, "createGroup");

    await render(CreateConversationScreen, CARLOS);
    await typeName("  Recepção  ");
    await search("Rafael");
    await pick(RAFAEL_ID);
    expect(texts()).toContain("PARTICIPANTES · 1 SELECIONADO");
    // O "x" da pílula de quem foi escolhido, de 20 (CHAT 22.07; AJUSTE-002).
    const chips = renderer.root.findAll(
      (node) => node.props.accessibilityLabel === "Participantes escolhidos",
    )[0];
    expect(chips.findByType(Icon).props).toMatchObject({ name: "x", size: 20 });

    await press(buttonWithLabel("Criar grupo"));

    expect(createGroup).toHaveBeenCalledWith(
      { name: "Recepção", participantIds: [RAFAEL_ID] },
      contextOf(CARLOS),
    );
    const created = await createGroup.mock.results[0].value;
    // A conversa criada abre por cima da lista, com o aviso de criação.
    expect(router.dismissTo).toHaveBeenCalledWith("/chat");
    expect(router.push).toHaveBeenCalledWith(`/chat/${encodeURIComponent(created.id)}?created=group`);
    expect(created.owner).toMatchObject({ id: CARLOS.id });

    const rafaelList = await chatService.listConversations({}, { roles: [], userId: RAFAEL_ID });
    expect(rafaelList.items.map((item) => item.id)).toContain(created.id);
  });

  it("colega recusado pelo 409 sai da seleção, com o aviso", async () => {
    jest.spyOn(chatService, "searchChatDirectory").mockResolvedValue({
      items: [
        { id: JOAO_ID, name: "João Pereira", status: "active" },
        { id: RAFAEL_ID, name: "Rafael Costa", status: "active" },
      ],
      pagination: { page: 1, pageSize: 20, totalItems: 2, totalPages: 1 },
    });
    const createGroup = jest.spyOn(chatService, "createGroup");

    await render(CreateConversationScreen, CARLOS);
    await typeName("Turno");
    await search("Jo");
    await pick(JOAO_ID);
    await pick(RAFAEL_ID);
    await press(buttonWithLabel("Criar grupo"));

    await expect(createGroup.mock.results[0].value).rejects.toMatchObject({
      status: 409,
      code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE,
      details: { unavailableUserIds: [JOAO_ID] },
    });
    expect(router.push).not.toHaveBeenCalled();
    expect(alerts()[0].props.title).toBe("Colega indisponível");
    expect(alerts()[0].props.description).toMatch(/^João Pereira não está disponível/);
    expect(colleagueRows().find((row) => row.props.profile.id === JOAO_ID).props.selected).toBe(false);
    expect(colleagueRows().find((row) => row.props.profile.id === RAFAEL_ID).props.selected).toBe(true);
  });

  it("sem conexão, a criação do grupo fica bloqueada, com o aviso de sem conexão (CHAT 22.29)", async () => {
    const createGroup = jest
      .spyOn(chatService, "createGroup")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await render(CreateConversationScreen, CARLOS);
    await typeName("Recepção");
    await search("Rafael");
    await pick(RAFAEL_ID);
    // Sem conexão, a busca refeita depois da falha também não responde.
    jest
      .spyOn(chatService, "searchChatDirectory")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));
    await press(buttonWithLabel("Criar grupo"));

    expect(texts()).toEqual(
      expect.arrayContaining([
        "Sem conexão. Você pode preencher o grupo, mas a criação fica bloqueada até a conexão voltar.",
        "Criar grupo fica disponível quando a conexão voltar.",
      ]),
    );
    expect(buttonWithLabel("Criar grupo").props.disabled).toBe(true);
    // O formulário continua preenchido.
    expect(texts()).toContain("PARTICIPANTES · 1 SELECIONADO");

    // O toque bloqueado não chega ao servidor.
    await press(buttonWithLabel("Criar grupo"));
    expect(createGroup).toHaveBeenCalledTimes(1);

    await press(buttonWithLabel("Tentar novamente"));

    expect(buttonWithLabel("Criar grupo").props.disabled).toBe(false);
  });

  it("com a conexão de volta, a busca seguinte carregando não bloqueia de novo a criação", async () => {
    jest
      .spyOn(chatService, "createGroup")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));

    await render(CreateConversationScreen, CARLOS);
    await typeName("Recepção");
    await search("Rafael");
    await pick(RAFAEL_ID);
    jest
      .spyOn(chatService, "searchChatDirectory")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));
    await press(buttonWithLabel("Criar grupo"));
    await press(buttonWithLabel("Tentar novamente"));
    expect(buttonWithLabel("Criar grupo").props.disabled).toBe(false);

    // Uma busca nova que ainda não respondeu não é falta de conexão.
    jest.spyOn(chatService, "searchChatDirectory").mockReturnValueOnce(new Promise(() => {}));
    await search("Fernanda");

    expect(texts()).not.toContain("Criar grupo fica disponível quando a conexão voltar.");
    expect(buttonWithLabel("Criar grupo").props.disabled).toBe(false);
  });

  it("sem conexão na busca de colegas, a criação também fica bloqueada", async () => {
    await render(CreateConversationScreen, CARLOS);
    jest
      .spyOn(chatService, "searchChatDirectory")
      .mockRejectedValueOnce(new ApiRequestError("Falha de rede", { status: 0, code: "NETWORK_ERROR" }));
    await search("Rafael");

    expect(texts()).toContain("Sem conexão");
    expect(buttonWithLabel("Criar grupo").props.disabled).toBe(true);
  });
});

describe("adicionar participantes (cenário 3.2, CHAT 22.23)", () => {
  it("o dono adiciona um colega ativo e volta ao detalhe", async () => {
    const add = jest.spyOn(chatService, "addConversationParticipants");

    await render(AddParticipantsScreen, ADMIN, IDS.group);
    await search("Rafael");
    const rafael = colleagueRows().find((row) => row.props.profile.id === RAFAEL_ID);
    await press(rafael, rafael.props.profile);
    await press(buttonWithLabel("Adicionar ao grupo"));

    expect(add).toHaveBeenCalledWith(IDS.group, { userIds: [RAFAEL_ID] }, contextOf(ADMIN));
    expect(router.replace).toHaveBeenCalledWith(`/chat/${IDS.group}/details`);

    const { items } = await chatService.listConversationParticipants(IDS.group, {}, contextOf(ADMIN));
    expect(items.map((item) => item.profile.id)).toContain(RAFAEL_ID);
  });

  it("sem escolha, pede ao menos um participante", async () => {
    const add = jest.spyOn(chatService, "addConversationParticipants");

    await render(AddParticipantsScreen, ADMIN, IDS.group);
    await press(buttonWithLabel("Adicionar ao grupo"));

    expect(add).not.toHaveBeenCalled();
    expect(texts()).toContain("Escolha pelo menos um participante");
  });

  it("se a conversa não carregar, mostra a falha com \"Tentar novamente\", sem a busca", async () => {
    jest
      .spyOn(chatService, "getConversation")
      .mockRejectedValueOnce(new ApiRequestError("Falha", { status: 500, code: "INTERNAL_ERROR" }));

    await render(AddParticipantsScreen, ADMIN, IDS.group);

    expect(texts()).toContain("Não foi possível carregar a conversa");
    expect(renderer.root.findAllByType(SearchField)).toHaveLength(0);
    expect(buttonWithLabel("Adicionar ao grupo")).toBeUndefined();

    await press(buttonWithLabel("Tentar novamente"));

    expect(buttonWithLabel("Adicionar ao grupo")).toBeDefined();
  });

  it("409 sem a lista de recusados avisa sem dizer que retirou alguém da seleção", async () => {
    jest.spyOn(chatService, "addConversationParticipants").mockRejectedValueOnce(
      new ApiRequestError("Indisponível", {
        status: 409,
        code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE,
      }),
    );

    await render(AddParticipantsScreen, ADMIN, IDS.group);
    await search("Rafael");
    const rafael = colleagueRows().find((row) => row.props.profile.id === RAFAEL_ID);
    await press(rafael, rafael.props.profile);
    await press(buttonWithLabel("Adicionar ao grupo"));

    expect(alerts()[0].props.title).toBe("Colegas indisponíveis");
    expect(alerts()[0].props.description).not.toMatch(/Retiramos/);
    expect(colleagueRows().find((row) => row.props.profile.id === RAFAEL_ID).props.selected).toBe(true);
  });

  it("quem já participa aparece apagado, com \"Já participa do grupo\", e não é escolhido", async () => {
    await render(AddParticipantsScreen, ADMIN, IDS.group);
    await search("Carlos");

    const carlos = colleagueRows().find((row) => row.props.profile.id === CARLOS.id);
    expect(carlos.props.note).toBe("Já participa do grupo");
    expect(carlos.props.selected).toBe(false);
    expect(texts()).toContain("Já participa do grupo");
  });
});

describe("modelo", () => {
  it("valida o nome e os participantes como o contrato", () => {
    expect(normalizeConversationName("  Turno  ")).toBe("Turno");
    expect(validateGroupForm({ name: "Turno", participantIds: ["user-2"] })).toEqual({});
    expect(validateGroupForm({ name: "x".repeat(81), participantIds: ["user-2"] }).name).toBe(
      "Use até 80 caracteres.",
    );
    expect(
      validateGroupForm({ name: "Turno", participantIds: Array.from({ length: 101 }, (_, i) => `u${i}`) })
        .participants,
    ).toBe("Escolha até 100 participantes por vez.");
  });

  it("o dono escolhe o sucessor só enquanto houver outros participantes", () => {
    const owner = { role: PARTICIPANT_ROLE.OWNER };
    expect(mustChooseSuccessor({ viewer: owner, participantsCount: 3 })).toBe(true);
    expect(mustChooseSuccessor({ viewer: owner, participantsCount: 1 })).toBe(false);
    expect(mustChooseSuccessor({ viewer: { role: PARTICIPANT_ROLE.MEMBER }, participantsCount: 3 })).toBe(false);
  });

  it("classifica as recusas", () => {
    expect(groupFailureOf({ status: 0, code: "NETWORK_ERROR" })).toBe(GROUP_FAILURE.OFFLINE);
    expect(groupFailureOf({ status: 404, code: CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND })).toBe(
      GROUP_FAILURE.NOT_FOUND,
    );
    expect(groupFailureOf({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_OWNER_SUCCESSOR_REQUIRED })).toBe(
      GROUP_FAILURE.SUCCESSOR_REQUIRED,
    );
    expect(groupFailureOf({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED })).toBe(
      GROUP_FAILURE.NOT_ALLOWED,
    );
    expect(groupFailureOf({ status: 400, code: "VALIDATION_ERROR" })).toBe(GROUP_FAILURE.VALIDATION);
  });
});
