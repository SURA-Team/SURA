// Canais manuais sobre o mock de cliente do Chat (SPEC-022, T071 e T074): a
// criação de canal só com `chat.channels.create`, lida das permissões da
// sessão (cenário 4.2); a escolha de quem publica, sempre dentro dos
// participantes (cenário 4.1); o campo de escrever pelo `viewer.canPublish` no
// canal manual (cenário 4.3); a liberação e a retirada da publicação, com
// confirmação, para quem gerencia o canal (CHAT 22.13 e 22.24); a saída do
// canal manual (cenário 4.4) e a escolha do novo dono (cenário 4.6); e sem
// "Sair" nos canais automáticos (cenário 4.5).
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
const { Text } = require("react-native");
const Button = require("@/components/ui/Button").default;
const CheckboxGroup = require("@/components/ui/CheckboxGroup").default;
const ChipGroup = require("@/components/ui/ChipGroup").default;
const InlineAlert = require("@/components/ui/InlineAlert").default;
const SearchField = require("@/components/ui/SearchField").default;
const TextField = require("@/components/ui/TextField").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const Composer = require("@/features/chat/components/Composer").default;
const ParticipantRow = require("@/features/chat/components/ParticipantRow").default;
const {
  canTogglePublication,
  GROUP_FAILURE,
  groupFailureOf,
  publicationLabelOf,
  publishersWithin,
} = require("@/features/chat/group-model");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const permissionsService = require("@/services/permissions/permissions-service");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationListScreen = require("../../../app/chat/index").default;
const CreateConversationScreen = require("../../../app/chat/create").default;
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const ConversationDetailsScreen = require("../../../app/chat/[id]/details").default;
const ChooseNewOwnerScreen = require("../../../app/chat/[id]/new-owner").default;

const { CHANNEL_KIND, CHAT_ERROR_CODES, CONVERSATION_TYPE, PARTICIPANT_ROLE } = chatService;
const { PERMISSIONS } = permissionsService;

function accountOf(email) {
  const account = MOCK_ACCOUNTS.find((item) => item.email === email);

  return Object.freeze({ id: account.id, roles: [...account.roles] });
}

// "Gerentes regionais" (IDS.manualChannel) é do administrador, que publica; a
// conta de RH está liberada para publicar; a do gestor só lê. Permissões do
// mock: o administrador tem `chat.channels.create` e `chat.channels.manage`; RH
// e gestor, só `chat.channels.create`; Carlos, nenhuma das duas.
const ADMIN = accountOf("admin@sura.test");
const HR = accountOf("rh@sura.test");
const MANAGER = accountOf("gestor@sura.test");
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
const RAFAEL_ID = "user-6";

let renderer;

// Espera as permissões da sessão e as consultas do mock, que respondem depois
// de um ciclo do relógio.
async function settle() {
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 0));
  });
}

async function render(screen, user, conversationId) {
  mockSession.user = user;
  mockParams.id = conversationId;
  await act(async () => {
    renderer = create(React.createElement(screen));
  });
  await settle();
}

async function press(node, ...args) {
  await act(async () => {
    await node.props.onPress(...args);
  });
}

async function search(value) {
  await act(async () => {
    renderer.root.findByType(SearchField).props.onChangeText(value);
  });
  await act(async () => {
    await new Promise((resolve) => setTimeout(resolve, 350));
  });
}

async function pick(userId) {
  const row = renderer.root.findAllByType(ColleagueRow).find((item) => item.props.profile.id === userId);
  await press(row, row.props.profile);
}

const contextOf = (user) => ({ roles: user.roles, userId: user.id });
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const alerts = () => renderer.root.findAllByType(InlineAlert);
const buttonWithLabel = (label) =>
  renderer.root.findAllByType(Button).find((node) => node.props.label === label);
const kindChoices = () => renderer.root.findAllByType(ChipGroup);
const rowOf = (userId) =>
  renderer.root
    .findAllByType(ParticipantRow)
    .find((row) => row.props.participant.profile.id === userId);
const modal = () => renderer.root.findByType("AppModal").props;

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

describe("criar canal (cenários 4.1 e 4.2)", () => {
  it("(cenário 4.2) sem `chat.channels.create`, a opção de canal não aparece", async () => {
    await render(CreateConversationScreen, CARLOS);

    expect(kindChoices()).toHaveLength(0);
    expect(buttonWithLabel("Criar grupo")).toBeDefined();
    expect(buttonWithLabel("Criar canal")).toBeUndefined();

    act(() => renderer.unmount());
    await render(ConversationListScreen, CARLOS);
    expect(buttonWithLabel("Criar grupo")).toBeDefined();
    expect(buttonWithLabel("Criar grupo ou canal")).toBeUndefined();
  });

  it("(cenário 4.2) o servidor recusa o canal sem a permissão, mesmo direto na API", async () => {
    await expect(
      chatService.createChannel({ name: "Recepção", participantIds: [RAFAEL_ID] }, contextOf(CARLOS)),
    ).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: PERMISSIONS.CHAT_CHANNELS_CREATE },
    });
  });

  it("(cenário 4.2) a opção aparece quando `getCurrentUserPermissions` traz `chat.channels.create`", async () => {
    const grants = jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.CHAT_CHANNELS_CREATE }]);

    await render(CreateConversationScreen, CARLOS);

    expect(grants).toHaveBeenCalled();
    expect(kindChoices()).toHaveLength(1);
    expect(kindChoices()[0].props.options.map((option) => option.label)).toEqual(["Grupo", "Canal"]);

    act(() => renderer.unmount());
    await render(ConversationListScreen, CARLOS);
    expect(buttonWithLabel("Criar grupo ou canal")).toBeDefined();
  });

  it("(cenário 4.1) cria o canal com quem publica sempre dentro dos participantes", async () => {
    const createChannel = jest.spyOn(chatService, "createChannel");

    await render(CreateConversationScreen, ADMIN);
    await act(async () => {
      kindChoices()[0].props.onChange("channel");
    });
    expect(texts()).toContain("Criar canal");

    await act(async () => {
      renderer.root.findByType(TextField).props.onChangeText("  Recepção Manaus  ");
    });
    await search("Carlos");
    await pick(CARLOS.id);
    await search("Rafael");
    await pick(RAFAEL_ID);

    // Os dois liberados para publicar; depois Rafael sai da seleção.
    const publishers = () => renderer.root.findByType(CheckboxGroup);
    expect(publishers().props.options.map((option) => option.value)).toEqual([CARLOS.id, RAFAEL_ID]);
    await act(async () => {
      publishers().props.onToggle(CARLOS.id);
      publishers().props.onToggle(RAFAEL_ID);
    });
    expect(publishers().props.values).toEqual([CARLOS.id, RAFAEL_ID]);
    await pick(RAFAEL_ID);
    expect(publishers().props.values).toEqual([CARLOS.id]);

    await press(buttonWithLabel("Criar canal"));

    expect(createChannel).toHaveBeenCalledWith(
      { name: "Recepção Manaus", participantIds: [CARLOS.id], publisherIds: [CARLOS.id] },
      contextOf(ADMIN),
    );
    const created = await createChannel.mock.results[0].value;
    expect(created).toMatchObject({
      type: CONVERSATION_TYPE.CHANNEL,
      channelKind: CHANNEL_KIND.MANUAL,
      owner: { id: ADMIN.id },
      viewer: { canPublish: true, canManageParticipants: true, canLeave: true },
    });
    expect(router.replace).toHaveBeenCalledWith(`/chat/${encodeURIComponent(created.id)}`);

    const forCarlos = await chatService.getConversation(created.id, contextOf(CARLOS));
    expect(forCarlos.viewer.canPublish).toBe(true);
  });

  it("a recusa 403 do servidor vira aviso, sem criar o canal", async () => {
    // A sessão diz que pode, mas o servidor (pelos papéis) recusa.
    jest
      .spyOn(permissionsService, "getUserGrants")
      .mockResolvedValue([{ code: PERMISSIONS.CHAT_CHANNELS_CREATE }]);

    await render(CreateConversationScreen, CARLOS);
    await act(async () => {
      kindChoices()[0].props.onChange("channel");
    });
    await act(async () => {
      renderer.root.findByType(TextField).props.onChangeText("Recepção");
    });
    await search("Rafael");
    await pick(RAFAEL_ID);
    await press(buttonWithLabel("Criar canal"));

    expect(router.replace).not.toHaveBeenCalled();
    expect(alerts()[0].props.title).toBe("Não é possível criar canais");
  });
});

describe("campo de escrever no canal manual (cenário 4.3)", () => {
  it.each([
    ["o dono", ADMIN, true],
    ["quem foi liberado", HR, true],
    ["quem não foi liberado", MANAGER, false],
  ])("%s: o campo segue `viewer.canPublish`", async (_label, user, canPublish) => {
    const conversation = await chatService.getConversation(IDS.manualChannel, contextOf(user));
    expect(conversation.viewer.canPublish).toBe(canPublish);

    await render(ConversationScreen, user, IDS.manualChannel);

    expect(renderer.root.findAllByType(Composer)).toHaveLength(canPublish ? 1 : 0);
  });
});

describe("detalhe do canal manual (CHAT 22.13)", () => {
  it("mostra quem publica e quem só lê; o dono libera e retira, com confirmação (CHAT 22.24)", async () => {
    const update = jest.spyOn(chatService, "updateConversationParticipant");

    await render(ConversationDetailsScreen, ADMIN, IDS.manualChannel);

    expect(rowOf(ADMIN.id).props.publication).toBe("Publica");
    expect(rowOf(HR.id).props.publication).toBe("Publica");
    expect(rowOf(MANAGER.id).props.publication).toBe("Só lê");
    // O dono sempre publica: não há o que liberar nele.
    expect(rowOf(ADMIN.id).props.onTogglePublication).toBeUndefined();

    await act(async () => {
      rowOf(MANAGER.id).props.onTogglePublication();
    });
    expect(update).not.toHaveBeenCalled();
    expect(modal()).toMatchObject({ visible: true, title: "Liberar a publicação?" });

    await confirmModal();
    expect(update).toHaveBeenCalledWith(IDS.manualChannel, MANAGER.id, { canPublish: true }, contextOf(ADMIN));
    expect(rowOf(MANAGER.id).props.publication).toBe("Publica");

    await act(async () => {
      rowOf(HR.id).props.onTogglePublication();
    });
    expect(modal()).toMatchObject({ visible: true, title: "Retirar a publicação?" });

    // Cancelar não muda nada.
    await act(async () => {
      modal().onRequestClose();
    });
    expect(update).toHaveBeenCalledTimes(1);

    await act(async () => {
      rowOf(HR.id).props.onTogglePublication();
    });
    await confirmModal();
    expect(update).toHaveBeenLastCalledWith(IDS.manualChannel, HR.id, { canPublish: false }, contextOf(ADMIN));
    expect(rowOf(HR.id).props.publication).toBe("Só lê");
  });

  it("participante sem `chat.channels.manage` não vê as ações de quem gerencia, e o servidor recusa", async () => {
    await render(ConversationDetailsScreen, HR, IDS.manualChannel);

    expect(buttonWithLabel("Adicionar")).toBeUndefined();
    const rows = renderer.root.findAllByType(ParticipantRow);
    expect(rows.every((row) => row.props.onTogglePublication === undefined)).toBe(true);
    expect(rows.every((row) => row.props.onRemove === undefined)).toBe(true);
    expect(buttonWithLabel("Sair do canal")).toBeDefined();

    await expect(
      chatService.updateConversationParticipant(IDS.manualChannel, MANAGER.id, { canPublish: true }, contextOf(HR)),
    ).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: PERMISSIONS.CHAT_CHANNELS_MANAGE },
    });
  });

  it("quem tem `chat.channels.manage` gerencia o canal de outro dono", async () => {
    const channel = await chatService.createChannel(
      { name: "Supervisores", participantIds: [ADMIN.id, CARLOS.id] },
      contextOf(MANAGER),
    );

    await render(ConversationDetailsScreen, ADMIN, channel.id);

    expect(buttonWithLabel("Adicionar")).toBeDefined();
    expect(rowOf(MANAGER.id).props.onTogglePublication).toBeUndefined();
    expect(rowOf(MANAGER.id).props.onRemove).toBeUndefined();
    expect(typeof rowOf(CARLOS.id).props.onTogglePublication).toBe("function");
    expect(typeof rowOf(CARLOS.id).props.onRemove).toBe("function");
  });

  it("o mock recusa como o servidor: dono, grupo e quem não participa (409)", async () => {
    const context = contextOf(ADMIN);

    await expect(
      chatService.updateConversationParticipant(IDS.manualChannel, ADMIN.id, { canPublish: false }, context),
    ).rejects.toMatchObject({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED });
    await expect(
      chatService.updateConversationParticipant(IDS.group, CARLOS.id, { canPublish: true }, context),
    ).rejects.toMatchObject({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED });
    await expect(
      chatService.updateConversationParticipant(IDS.manualChannel, RAFAEL_ID, { canPublish: true }, context),
    ).rejects.toMatchObject({
      status: 409,
      code: CHAT_ERROR_CODES.CONVERSATION_USER_UNAVAILABLE,
      details: { unavailableUserIds: [RAFAEL_ID] },
    });
  });

  it("quem saiu antes da confirmação vira aviso, sem quebrar a tela", async () => {
    await render(ConversationDetailsScreen, ADMIN, IDS.manualChannel);

    await act(async () => {
      rowOf(MANAGER.id).props.onTogglePublication();
    });
    await chatService.leaveConversation(IDS.manualChannel, {}, contextOf(MANAGER));
    await confirmModal();

    expect(alerts()[0].props.title).toBe("Participante indisponível");
    expect(rowOf(MANAGER.id)).toBeUndefined();
  });
});

describe("sair do canal", () => {
  it("(cenário 4.4) o participante sai, com confirmação, e deixa de ver o canal", async () => {
    const leave = jest.spyOn(chatService, "leaveConversation");

    await render(ConversationDetailsScreen, MANAGER, IDS.manualChannel);
    await press(buttonWithLabel("Sair do canal"));

    expect(leave).not.toHaveBeenCalled();
    expect(modal()).toMatchObject({ visible: true, title: "Sair do canal?" });

    await confirmModal();

    expect(leave).toHaveBeenCalledWith(IDS.manualChannel, {}, contextOf(MANAGER));
    expect(router.dismissTo).toHaveBeenCalledWith("/chat");
    const { items } = await chatService.listConversations({}, contextOf(MANAGER));
    expect(items.map((item) => item.id)).not.toContain(IDS.manualChannel);
  });

  it("(cenário 4.6) o dono escolhe o novo dono, que passa a publicar", async () => {
    await render(ConversationDetailsScreen, ADMIN, IDS.manualChannel);
    await press(buttonWithLabel("Sair do canal"));
    expect(router.push).toHaveBeenCalledWith(`/chat/${IDS.manualChannel}/new-owner`);

    act(() => renderer.unmount());
    await render(ChooseNewOwnerScreen, ADMIN, IDS.manualChannel);
    expect(texts()).toContain("Antes de sair, escolha quem passa a ser o dono do canal.");

    await pick(MANAGER.id);
    await press(buttonWithLabel("Sair do canal"));
    expect(modal()).toMatchObject({
      visible: true,
      title: "Sair do canal?",
      description: "Gestor Manaus passa a ser o dono do canal. Você deixa de receber as mensagens novas.",
    });
    await confirmModal();

    expect(router.dismissTo).toHaveBeenCalledWith("/chat");
    const channel = await chatService.getConversation(IDS.manualChannel, contextOf(MANAGER));
    expect(channel.owner).toMatchObject({ id: MANAGER.id });
    expect(channel.viewer).toMatchObject({ role: PARTICIPANT_ROLE.OWNER, canPublish: true });
  });

  it("(cenário 4.5) sem \"Sair\" nem ações de dono no canal geral e no da propriedade", async () => {
    const { items } = await chatService.listConversations({}, contextOf(ADMIN));
    const automatic = items.filter((item) => item.channelKind && item.channelKind !== CHANNEL_KIND.MANUAL);
    expect(automatic.map((item) => item.channelKind).sort()).toEqual([
      CHANNEL_KIND.GENERAL,
      CHANNEL_KIND.PROPERTY,
    ]);

    for (const channel of automatic) {
      expect(channel.viewer).toMatchObject({ canLeave: false, canManageParticipants: false });

      await render(ConversationDetailsScreen, ADMIN, channel.id);
      expect(buttonWithLabel("Sair do canal")).toBeUndefined();
      expect(buttonWithLabel("Adicionar")).toBeUndefined();
      expect(renderer.root.findAllByType(ParticipantRow).length).toBeGreaterThan(0);
      expect(
        renderer.root.findAllByType(ParticipantRow).every((row) => row.props.publication === undefined),
      ).toBe(true);
      act(() => renderer.unmount());
      renderer = null;
    }

    await expect(
      chatService.leaveConversation(IDS.general, {}, contextOf(ADMIN)),
    ).rejects.toMatchObject({ status: 409, code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED });
  });
});

describe("modelo", () => {
  it("quem publica fica dentro dos participantes, na ordem da escolha", () => {
    expect(publishersWithin(["b", "x", "a"], ["a", "b", "c"])).toEqual(["a", "b"]);
  });

  it("a publicação aparece e se muda só no canal manual, por quem gerencia, nunca no dono", () => {
    const manual = { type: "channel", channelKind: "manual", viewer: { canManageParticipants: true } };
    const group = { type: "group", viewer: { canManageParticipants: true } };
    const member = { role: PARTICIPANT_ROLE.MEMBER, canPublish: false };
    const owner = { role: PARTICIPANT_ROLE.OWNER, canPublish: true };

    expect(publicationLabelOf(manual, member)).toBe("Só lê");
    expect(publicationLabelOf(manual, owner)).toBe("Publica");
    expect(publicationLabelOf(group, member)).toBeNull();
    expect(canTogglePublication(manual, member)).toBe(true);
    expect(canTogglePublication(manual, owner)).toBe(false);
    expect(canTogglePublication(group, member)).toBe(false);
    expect(canTogglePublication({ ...manual, viewer: { canManageParticipants: false } }, member)).toBe(false);
  });

  it("classifica o 403 de permissão", () => {
    expect(groupFailureOf({ status: 403, code: "FORBIDDEN" })).toBe(GROUP_FAILURE.FORBIDDEN);
  });
});
