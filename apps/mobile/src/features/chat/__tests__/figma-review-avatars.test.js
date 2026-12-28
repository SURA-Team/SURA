// Conferência com o Figma (AJUSTE-008; CHAT 22.01 a 22.23, 23.02, 24.04, 34.06, 34.08 e
// 34.16): o "Voltar", o título e o subtítulo das telas internas do Chat e os avatares
// coloridos de toda pessoa, com o tamanho de cada frame.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

const mockSession = { user: null };
const mockParams = {};

jest.mock("expo-router", () => {
  const { useEffect } = require("react");
  return {
    router: {
      push: jest.fn(),
      replace: jest.fn(),
      back: jest.fn(),
      dismissTo: jest.fn(),
      setParams: jest.fn(),
      canGoBack: () => false,
    },
    useFocusEffect: (effect) => useEffect(effect, [effect]),
    useLocalSearchParams: () => mockParams,
  };
});
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("@/components/ui/AppModal", () => "AppModal");

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const Avatar = require("@/components/ui/Avatar").default;
const { avatarColor } = require("@/components/ui/Avatar");
const Icon = require("@/components/ui/Icon").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const ConversationIcon = require("@/features/chat/components/ConversationIcon").default;
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const ParticipantRow = require("@/features/chat/components/ParticipantRow").default;
const { RequestRow } = require("@/features/chat/components/RequestParts");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const saved = require("@/services/chat/saved-messages-service");
const { resetSavedMessagesMock } = require("@/services/chat/saved-messages-service.mock");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { colors, fontVariants } = require("@/theme");
const NewConversationScreen = require("../../../app/chat/new").default;
const CreateConversationScreen = require("../../../app/chat/create").default;
const ConversationListScreen = require("../../../app/chat/index").default;
const ConversationRequestsScreen = require("../../../app/chat/requests/index").default;
const ConversationDetailsScreen = require("../../../app/chat/[id]/details").default;
const AddParticipantsScreen = require("../../../app/chat/[id]/add-participants").default;
const ChooseNewOwnerScreen = require("../../../app/chat/[id]/new-owner").default;
const PinnedMessagesScreen = require("../../../app/chat/[id]/pinned").default;
const SavedMessagesScreen = require("../../../app/chat/saved/index").default;
const CategoryMessagesScreen = require("../../../app/chat/saved/categories/[categoryId]").default;

const { grey } = colors.palette;
const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

let renderer;

const flat = (style) => StyleSheet.flatten(style);

async function settle() {
  for (let round = 0; round < 4; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(Screen, params = {}) {
  mockSession.user = ADMIN;
  Object.assign(mockParams, { id: undefined, kind: undefined, categoryId: undefined, ...params });
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  await settle();
}

function renderPiece(element) {
  act(() => {
    renderer = create(element);
  });
}

const textStyle = (value) =>
  flat(
    renderer.root
      .findAllByType(Text)
      .find((node) => (typeof value === "string" ? node.props.children === value : value.test(node.props.children)))
      .props.style,
  );

function expectColoredAvatars(size) {
  const avatars = renderer.root.findAllByType(Avatar);

  expect(avatars.length).toBeGreaterThan(0);
  for (const avatar of avatars) expect(avatar.props).toMatchObject({ colored: true, size });
}

function expectPersonTexts(name, detail) {
  expect(textStyle(name)).toMatchObject({
    ...fontVariants.inter.semiBold,
    fontSize: 16,
    lineHeight: 23,
    color: grey[900],
  });
  expect(textStyle(detail)).toMatchObject({
    ...fontVariants.inter.regular,
    fontSize: 13,
    lineHeight: 19,
    color: grey[500],
  });
}

beforeEach(() => {
  resetChatMock();
  resetSavedMessagesMock();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

describe("topo das telas", () => {
  it.each([
    ["Nova conversa", NewConversationScreen, {}, null],
    ["Novo grupo", CreateConversationScreen, {}, /^Você será o dono do grupo/],
    ["Detalhes do grupo", ConversationDetailsScreen, { id: IDS.group }, null],
    ["Escolha o novo dono", ChooseNewOwnerScreen, { id: IDS.group }, /^Você é o dono deste grupo/],
    ["Adicionar participantes", AddParticipantsScreen, { id: IDS.group }, /^Turno da noite · 4 participantes/],
    ["Mensagens fixadas", PinnedMessagesScreen, { id: IDS.group }, /^Turno da noite/],
    ["Mensagens salvas", SavedMessagesScreen, {}, "Só você vê suas favoritas e categorias."],
    ["Escalas", CategoryMessagesScreen, { category: "Escalas" }, "Categoria pessoal"],
  ])("%s: Voltar de 16, título com entrelinha de 32 e subtítulo cinza", async (title, Screen, params, subtitle) => {
    const { category, ...route } = params;
    if (category) {
      const context = { roles: ADMIN.roles, userId: ADMIN.id };
      route.categoryId = (await saved.createMessageCategory({ name: category }, context)).id;
    }

    await render(Screen, route);

    expect(textStyle("Voltar")).toMatchObject({
      ...fontVariants.inter.medium,
      fontSize: 16,
      lineHeight: 23,
      color: colors.brand.deep,
    });
    const arrow = renderer.root.findAllByType(Icon).find((node) => node.props.name === "arrow-left");
    expect(arrow.props).toMatchObject({ color: colors.brand.primary, size: 20 });
    expect(textStyle(title)).toMatchObject({
      ...fontVariants.inter.bold,
      fontSize: 22,
      lineHeight: 32,
      color: grey[900],
    });
    if (subtitle) {
      expect(textStyle(subtitle)).toMatchObject({ fontSize: 14, lineHeight: 20, color: grey[500] });
    }
  });
});

describe("avatares das pessoas", () => {
  it.each([
    ["Nova conversa", NewConversationScreen, {}, ColleagueRow],
    ["Novo grupo", CreateConversationScreen, {}, ColleagueRow],
    ["Adicionar participantes", AddParticipantsScreen, { id: IDS.group }, ColleagueRow],
    ["Escolha o novo dono", ChooseNewOwnerScreen, { id: IDS.group }, ColleagueRow],
    ["Detalhes do grupo", ConversationDetailsScreen, { id: IDS.group }, ParticipantRow],
    ["Solicitações", ConversationRequestsScreen, {}, RequestRow],
    ["Lista de conversas", ConversationListScreen, {}, ConversationRow],
  ])("%s: coloridos, de 48", async (_name, Screen, params, Row) => {
    await render(Screen, params);

    expect(renderer.root.findAllByType(Row).length).toBeGreaterThan(0);
    expectColoredAvatars(48);
  });

  it("a letra branca tem 24 e o fundo é a cor da pessoa", () => {
    renderPiece(
      React.createElement(ColleagueRow, {
        profile: {
          id: "user-3",
          name: "Fernanda Lima",
          status: "active",
          jobTitle: { name: "Governanta" },
        },
      }),
    );

    expect(textStyle("FL")).toMatchObject({ fontSize: 24, color: colors.text.onBrand });
    const [circle] = renderer.root.findByType(Avatar).findAll((node) => node.type === "View");
    expect(flat(circle.props.style)).toMatchObject({
      width: 48,
      height: 48,
      backgroundColor: avatarColor("Fernanda Lima"),
    });
    expectPersonTexts("Fernanda Lima", "Governanta");
  });

  it("o selo ao lado do nome tem o tamanho do CHAT 23.14, para sobrar espaço para o nome", () => {
    renderPiece(
      React.createElement(ColleagueRow, {
        profile: { id: "user-3", name: "Fernanda Lima", status: "active" },
        tag: "Contato pela liderança",
      }),
    );

    expect(textStyle("Contato pela liderança")).toMatchObject({ fontSize: 11, lineHeight: 16 });
  });

  it("o participante tem o nome em 16 e o cargo em 13", () => {
    renderPiece(
      React.createElement(ParticipantRow, {
        participant: {
          id: "p-1",
          role: "participant",
          profile: { id: "user-3", name: "Fernanda Lima", status: "active", jobTitle: { name: "Governanta" } },
        },
        viewerId: "user-1",
      }),
    );

    expectPersonTexts("Fernanda Lima", "Governanta");
  });

  it("em \"Quem pode publicar\", o avatar e as letras são os da lista de colegas", async () => {
    await render(CreateConversationScreen, { kind: "channel" });

    expectColoredAvatars(48);
    expectPersonTexts("Você", "Gerencia o canal");
  });

  it("na mensagem recebida, o avatar é colorido, de 32", () => {
    renderPiece(
      React.createElement(MessageBubble, {
        message: {
          id: "m-1",
          body: "Bom dia",
          createdAt: "2026-12-28T09:00:00Z",
          author: { id: "user-3", name: "Fernanda Lima", status: "active" },
        },
        showAuthor: true,
      }),
    );

    expectColoredAvatars(32);
    expect(textStyle("FL")).toMatchObject({ fontSize: 16, color: colors.text.onBrand });
  });
});

describe("ícone da conversa", () => {
  it("o avatar do colega é colorido", () => {
    renderPiece(
      React.createElement(ConversationIcon, {
        presentation: { icon: "user", avatar: { name: "Fernanda Lima" } },
        size: 40,
      }),
    );

    expectColoredAvatars(40);
    expect(textStyle("FL").fontSize).toBe(18);
  });

  it.each([
    [40, 11, 20],
    [48, 13, 20],
    [64, 18, 32],
  ])("no grupo, o quadrado de %i tem cantos de %i e ícone de %i", (size, borderRadius, iconSize) => {
    renderPiece(
      React.createElement(ConversationIcon, { presentation: { icon: "users", avatar: null }, size }),
    );

    const [tile] = renderer.root.findAll((node) => node.type === "View");
    expect(flat(tile.props.style)).toMatchObject({
      width: size,
      height: size,
      borderRadius,
      backgroundColor: "#EBEEFA",
    });
    expect(renderer.root.findByType(Icon).props.size).toBe(iconSize);
  });
});
