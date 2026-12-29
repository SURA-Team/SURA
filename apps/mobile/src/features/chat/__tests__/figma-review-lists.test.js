// Conferência com o Figma (AJUSTE-009; CHAT 22.01, 22.04, 22.07, 22.11, 22.17, 22.23,
// 23.01, 23.02, 23.11 e 23.15): letras, tamanhos e cores da lista de conversas, de Nova
// conversa, de Novo grupo, dos detalhes do grupo e das solicitações.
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
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));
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
const { Dimensions, StyleSheet, Text, TextInput, View } = require("react-native");
const Icon = require("@/components/ui/Icon").default;
const ScreenHeader = require("@/components/ui/ScreenHeader").default;
const StateCard = require("@/components/ui/StateCard").default;
const { ActionBar, RoleTag, SelectedChip, SelectionMark, TypeBadge } = require("@/features/chat/components/ChatParts");
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const ConversationRow = require("@/features/chat/components/ConversationRow").default;
const ParticipantRow = require("@/features/chat/components/ParticipantRow").default;
const PresenceIndicator = require("@/features/chat/components/PresenceIndicator").default;
const { AvatarPresenceDot } = require("@/features/chat/components/PresenceIndicator");
const { PillTabs, RequestRow, RequestSummaryCard } = require("@/features/chat/components/RequestParts");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { CONVERSATION_TYPE } = require("@/services/chat/chat-types");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const { colors, fontVariants } = require("@/theme");
const ConversationListScreen = require("../../../app/chat/index").default;
const NewConversationScreen = require("../../../app/chat/new").default;
const CreateConversationScreen = require("../../../app/chat/create").default;
const ConversationRequestsScreen = require("../../../app/chat/requests/index").default;
const RestrictedContactScreen = require("../../../app/chat/restricted").default;
const ConversationDetailsScreen = require("../../../app/chat/[id]/details").default;
const AddParticipantsScreen = require("../../../app/chat/[id]/add-participants").default;
const ChooseNewOwnerScreen = require("../../../app/chat/[id]/new-owner").default;

const { grey, primary, red, yellow } = colors.palette;
const { inter } = fontVariants;
const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Carlos Menezes, o colega da conversa 1 pra 1 das fixtures.
const CARLOS_ID = "user-2";

const NAME = { fontSize: 16, lineHeight: 23, color: grey[900] };
const DETAIL = { fontSize: 13, lineHeight: 19, color: grey[500] };
const TITLE = { ...inter.bold, fontSize: 22, lineHeight: 32, color: grey[900] };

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
  Object.assign(mockParams, { id: undefined, kind: undefined, profile: undefined, ...params });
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

const textNode = (value, root = renderer.root) =>
  root
    .findAllByType(Text)
    .find((node) =>
      typeof value === "string" ? node.props.children === value : value.test(String(node.props.children)),
    );
const textStyle = (value, root) => flat(textNode(value, root).props.style);
const iconNamed = (name, root = renderer.root) =>
  root.findAllByType(Icon).find((node) => node.props.name === name);
const inputLabelled = (label) =>
  renderer.root.findAllByType(TextInput).find((node) => node.props.accessibilityLabel === label);
/** O elemento tocável (botão ou aba) pelo nome lido em voz alta. */
const pressable = (label, root = renderer.root) =>
  root.findAll(
    (node) =>
      node.props.accessibilityRole &&
      node.props.onPress &&
      (typeof label === "string"
        ? node.props.accessibilityLabel === label
        : label.test(node.props.accessibilityLabel ?? "")),
  )[0];
const rowOf = (conversationId) =>
  renderer.root.findAllByType(ConversationRow).find((row) => row.props.conversation.id === conversationId);

/** A moldura do campo: a primeira caixa com borda em volta dele, ou ele mesmo. */
function frameOf(input) {
  let node = input;
  while (node && !flat(node.props.style)?.borderWidth) node = node.parent;
  return flat(node.props.style);
}

async function focus(input) {
  await act(async () => {
    input.props.onFocus?.({ nativeEvent: {} });
  });
}

beforeEach(() => {
  resetChatMock();
  resetUserActivity();
  markUserInteraction();
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  realtimeClient.stop();
  realtimeMock.resetMockRealtime();
});

describe("lista de conversas (CHAT 22.01 e 23.01)", () => {
  it("o título, o total em preto e a ordem têm a letra e o tamanho do frame", async () => {
    await render(ConversationListScreen);

    expect(textStyle("Chat")).toMatchObject(TITLE);
    expect(textStyle("Converse com a equipe da rede.")).toMatchObject({ fontSize: 14, color: grey[500] });
    expect(textStyle(/^\d+ conversas$/)).toMatchObject({
      ...inter.semiBold,
      fontSize: 14,
      lineHeight: 20,
      color: grey[900],
    });
    expect(textStyle("Mais recentes primeiro")).toMatchObject({ ...inter.medium, ...DETAIL });
  });

  it("o nome e a linha de baixo têm 16 e 13", async () => {
    await render(ConversationListScreen);

    const row = rowOf(IDS.manualChannel);
    expect(textStyle("Gerentes regionais", row)).toMatchObject({ ...inter.semiBold, ...NAME });
    const preview = row.findAllByType(Text).at(-1);
    expect(flat(preview.props.style)).toMatchObject({ ...inter.regular, ...DETAIL });
  });

  it("o selo fica à direita, junto da hora, e o nome comprido é cortado antes dele", async () => {
    await render(ConversationListScreen);

    const row = rowOf(IDS.group);
    const title = textNode("Turno da noite", row);
    expect(title.props.numberOfLines).toBe(1);
    // Ocupando a sobra da linha, o nome empurra o selo e a hora para a direita.
    expect(flat(title.props.style)).toMatchObject({ flex: 1, minWidth: 0 });

    // Na mesma linha, nesta ordem: o nome, o selo e a hora.
    const [name, badge, time] = row.findAllByType(TypeBadge)[0].parent.children;
    expect(name.props.children).toBe("Turno da noite");
    expect(badge.props.label).toBe("Grupo");
    expect(time.props.children).toMatch(/^\d{2}[:/]\d{2}$|^Ontem$/);
  });

  it("o cartão de solicitações continua na lista, com nome de 16 e linha de 13", async () => {
    await render(ConversationListScreen);

    const card = renderer.root.findByType(RequestSummaryCard);
    expect(textStyle("3 solicitações de conversa", card)).toMatchObject({ ...inter.semiBold, ...NAME });
    expect(textStyle(/ e mais 1$/, card)).toMatchObject({ ...inter.regular, ...DETAIL, color: grey[600] });
    expect(iconNamed("chevron-right", card).props.size).toBe(20);
  });

  it("o contador da aba que não está aberta é do vermelho do frame", async () => {
    await render(ConversationListScreen);

    const requests = pressable("Solicitações, 3");
    const [, count] = requests.findAllByType(Text);
    expect(flat(count.props.style)).toMatchObject({ fontSize: 11, lineHeight: 16, color: colors.text.onBrand });
    expect(flat(count.parent.props.style).backgroundColor).toBe(red[700]);
  });
});

describe("ponto de online no avatar da lista (CHAT 22.01)", () => {
  const visibleDots = () =>
    renderer.root.findAllByType(AvatarPresenceDot).filter((dot) => dot.props.presence);

  it("aparece no colega online, some no ausente e entra no nome lido em voz alta", async () => {
    realtimeClient.start({ roles: ADMIN.roles, userId: ADMIN.id });
    await render(ConversationListScreen);
    act(() => realtimeMock.setMockPresence(CARLOS_ID, "online"));
    await settle();

    const labelOf = (conversationId) =>
      pressable(/./, rowOf(conversationId)).props.accessibilityLabel;
    const [dot] = rowOf(IDS.direct).findAllByType(AvatarPresenceDot);
    expect(dot.props).toMatchObject({ presence: "online", size: 48 });
    expect(flat(dot.findByType(View).props.style)).toMatchObject({ width: 12, height: 12 });
    expect(labelOf(IDS.direct)).toMatch(/, online(,|$)/);

    act(() => realtimeMock.setMockPresence(CARLOS_ID, "away"));
    await settle();

    expect(rowOf(IDS.direct).findByType(AvatarPresenceDot).props.presence).toBeNull();
    expect(labelOf(IDS.direct)).not.toMatch(/online|ausente/i);
  });

  it("não aparece em grupo, em canal nem no colega inativado, e some sem a conexão", async () => {
    realtimeClient.start({ roles: ADMIN.roles, userId: ADMIN.id });
    await render(ConversationListScreen);
    act(() => realtimeMock.setMockPresence(CARLOS_ID, "online"));
    await settle();

    const withDot = renderer.root
      .findAllByType(ConversationRow)
      .filter((row) => row.findByType(AvatarPresenceDot).props.presence)
      .map((row) => row.props.conversation);
    expect(withDot.map(({ id }) => id)).toContain(IDS.direct);
    expect(withDot.map(({ id }) => id)).not.toContain(IDS.directInactive);
    expect(withDot.every(({ type }) => type === CONVERSATION_TYPE.DIRECT)).toBe(true);

    act(() => realtimeClient.stop());
    await settle();

    expect(visibleDots()).toHaveLength(0);
  });
});

describe("buscas do Chat (CHAT 22.04, 22.07, 22.23, 23.02 e 23.05)", () => {
  it.each([
    ["Nova conversa", NewConversationScreen, {}, "Buscar colega pelo nome"],
    ["Novo grupo", CreateConversationScreen, {}, "Buscar colega pelo nome"],
    ["Adicionar participantes", AddParticipantsScreen, { id: IDS.group }, "Buscar colega pelo nome"],
    ["Solicitações", ConversationRequestsScreen, {}, "Buscar solicitação pelo nome"],
  ])("%s: exemplo cinza, \"x\" só de contorno e borda roxa em uso", async (_name, Screen, params, label) => {
    await render(Screen, params);

    expect(inputLabelled(label).props.placeholderTextColor).toBe(grey[500]);
    expect(frameOf(inputLabelled(label))).toMatchObject({ borderWidth: 1, borderColor: grey[200] });

    await focus(inputLabelled(label));
    expect(frameOf(inputLabelled(label))).toMatchObject({
      borderWidth: 2,
      borderColor: colors.brand.primary,
    });

    await act(async () => {
      inputLabelled(label).props.onChangeText("ma");
    });
    await settle();
    expect(iconNamed("x-circle").props).toMatchObject({ color: grey[400], size: 20 });
    expect(iconNamed("close-circle-fill")).toBeUndefined();
  });
});

describe("Nova conversa (CHAT 22.04)", () => {
  it("\"Novo grupo\" e \"Novo canal\" têm 16 e 13, e o canal traz o texto do frame", async () => {
    await render(NewConversationScreen);

    for (const title of ["Novo grupo", "Novo canal"]) {
      expect(textStyle(title)).toMatchObject({ ...inter.medium, ...NAME });
    }
    for (const description of [
      "Escolha os participantes",
      "Só quem você liberar pode escrever. Os outros leem.",
    ]) {
      expect(textStyle(description)).toMatchObject({ ...inter.regular, ...DETAIL });
    }
    expect(textStyle("SUGESTÕES")).toMatchObject({ ...inter.semiBold, fontSize: 13, color: grey[600] });
  });
});

describe("Novo grupo (CHAT 22.07)", () => {
  const NAME_LABEL = "NOME DO GRUPO";

  it("o rótulo do nome é cinza, sem letras espaçadas, e o campo tem letra de 16", async () => {
    await render(CreateConversationScreen);

    const label = textStyle(NAME_LABEL);
    expect(label).toMatchObject({ ...inter.semiBold, fontSize: 13, lineHeight: 19, color: grey[600] });
    expect(label.letterSpacing ?? 0).toBe(0);
    const participants = textStyle(/^PARTICIPANTES/);
    expect(participants).toMatchObject({ fontSize: 13, lineHeight: 19, color: grey[600] });
    expect(participants.letterSpacing ?? 0).toBe(0);
    expect(flat(inputLabelled(NAME_LABEL).props.style)).toMatchObject({ fontSize: 16 });
  });

  it("o nome ganha a borda roxa ao tocar", async () => {
    await render(CreateConversationScreen);

    const focusBorder = () => renderer.root.findAll((node) => node.props.testID === "field-focus-border");
    expect(focusBorder()).toHaveLength(0);
    await focus(inputLabelled(NAME_LABEL));

    expect(flat(focusBorder()[0].props.style)).toMatchObject({
      borderWidth: 2,
      borderColor: colors.brand.primary,
    });
  });

  it("o participante escolhido vira etiqueta de 45, com \"x\" sem círculo e área de toque de 44", async () => {
    await render(CreateConversationScreen);
    const [first] = renderer.root.findAllByType(ColleagueRow);
    await act(async () => {
      first.props.onPress(first.props.profile);
    });

    const chip = renderer.root.findByType(SelectedChip);
    expect(flat(chip.findAllByType(View)[0].props.style)).toMatchObject({ minHeight: 45, borderRadius: 999 });
    expect(textStyle(chip.props.label, chip)).toMatchObject({ ...inter.medium, fontSize: 13, lineHeight: 19 });
    expect(chip.findByType(Icon).props).toMatchObject({ name: "x", size: 20, color: colors.text.onBrand });
    const remove = pressable(`Retirar ${chip.props.label}`, chip);
    expect(flat(remove.props.style).width + 2 * remove.props.hitSlop).toBe(44);

    await act(async () => {
      remove.props.onPress();
    });
    expect(renderer.root.findAllByType(SelectedChip)).toHaveLength(0);
  });
});

describe("caixas e círculos de seleção (CHAT 22.07, 22.17 e 22.23; TAR 35.11)", () => {
  it.each([
    ["caixa vazia", { checked: false }, grey[400]],
    ["caixa marcada", { checked: true }, colors.brand.primary],
    ["círculo vazio", { checked: false, single: true }, grey[400]],
    ["círculo escolhido", { checked: true, single: true }, colors.brand.primary],
  ])("%s: borda de 2", (_name, props, borderColor) => {
    renderPiece(React.createElement(SelectionMark, props));

    const [mark, dot] = renderer.root.findAllByType(View);
    expect(flat(mark.props.style)).toMatchObject({ width: 22, height: 22, borderWidth: 2, borderColor });
    // O ponto de dentro do círculo continua com 12.
    if (props.single && props.checked) {
      expect(flat(dot.props.style)).toMatchObject({ width: 12, height: 12 });
    }
  });

  it.each([
    ["Novo grupo", CreateConversationScreen, {}],
    ["Escolha o novo dono", ChooseNewOwnerScreen, { id: IDS.group }],
    ["Adicionar participantes", AddParticipantsScreen, { id: IDS.group }],
  ])("%s usa essa marca", async (_name, Screen, params) => {
    await render(Screen, params);

    expect(renderer.root.findAllByType(SelectionMark).length).toBeGreaterThan(0);
  });
});

describe("Detalhes do grupo (CHAT 22.11)", () => {
  it("o nome tem 20 e \"Sair do grupo\" tem 16", async () => {
    await render(ConversationDetailsScreen, { id: IDS.group });

    expect(textStyle("Turno da noite")).toMatchObject({
      ...inter.bold,
      fontSize: 20,
      lineHeight: 29,
      color: grey[900],
    });
    expect(textStyle("Sair do grupo")).toMatchObject({ ...inter.medium, fontSize: 16, lineHeight: 23 });
    expect(textStyle("Antes de sair, você escolhe o novo dono")).toMatchObject(DETAIL);
  });

  const OWNER = {
    role: "owner",
    profile: { id: CARLOS_ID, name: "Carlos Menezes", jobTitleName: "Recepcionista" },
  };
  /** O nome e o que divide a linha com ele. */
  const nameLine = () => textNode("Carlos Menezes").parent.parent;

  it("com a presença, \"Dono\" fica na linha do nome, e \"Online\" sozinho à direita (CHAT 27.04)", () => {
    renderPiece(React.createElement(ParticipantRow, { participant: OWNER, presence: "online", viewerId: "u-1" }));

    expect(renderer.root.findAllByType(RoleTag)).toHaveLength(1);
    expect(nameLine().findAllByType(RoleTag)).toHaveLength(1);
    expect(nameLine().findAllByType(PresenceIndicator)).toHaveLength(0);
    expect(textStyle("Online")).toMatchObject({ ...inter.medium, fontSize: 13, lineHeight: 19 });
  });

  it("sem a presença, \"Dono\" continua na linha do nome, que vai até a borda (CHAT 22.11)", () => {
    renderPiece(React.createElement(ParticipantRow, { participant: OWNER, presence: null, viewerId: "u-1" }));

    expect(renderer.root.findAllByType(RoleTag)).toHaveLength(1);
    expect(nameLine().findAllByType(RoleTag)).toHaveLength(1);
    // Só a foto e os textos: uma coluna vazia à direita afastaria "Dono" da borda.
    expect(renderer.toJSON().children).toHaveLength(2);
  });

  it("no canal manual, \"Dono\" fica na linha do nome, e \"Publica\", sozinho à direita (CHAT 22.13)", () => {
    const participant = { ...OWNER, canPublish: true };
    renderPiece(React.createElement(ParticipantRow, { participant, publication: "Publica", viewerId: "u-1" }));

    const labels = (node) => node.findAllByType(RoleTag).map((tag) => tag.props.label);
    expect(labels(renderer.root)).toEqual(["Dono", "Publica"]);
    expect(labels(nameLine())).toEqual(["Dono"]);
  });

  it("com a letra grande do sistema, \"Dono\" desce inteiro, sem espremer o nome", () => {
    const window = Dimensions.get("window");
    try {
      Dimensions.set({ window: { ...window, width: 360, fontScale: 1.3 } });
      renderPiece(React.createElement(ParticipantRow, { participant: OWNER, presence: "online", viewerId: "u-1" }));

      expect(flat(nameLine().props.style)).toMatchObject({ flexDirection: "row", flexWrap: "wrap" });
      expect(textStyle("Carlos Menezes")).toMatchObject({ flexBasis: 130, flexGrow: 1, flexShrink: 1 });
    } finally {
      Dimensions.set({ window });
    }
  });
});

describe("barra de baixo do Chat e de Tarefas (CHAT 22.01 e TAR 35.01)", () => {
  it("tem a sombra leve do frame", () => {
    renderPiece(React.createElement(ActionBar, { action: { label: "Nova conversa", onPress: () => {} } }));

    expect(flat(renderer.root.findAllByType(View)[0].props.style)).toMatchObject({
      shadowColor: "#121A26",
      shadowOffset: { width: 0, height: -2 },
      shadowOpacity: 0.06,
      shadowRadius: 8,
    });
  });
});

describe("solicitações (CHAT 23.02 e 23.11)", () => {
  it("o título, a explicação e as linhas têm o tamanho do frame", async () => {
    await render(ConversationRequestsScreen);

    expect(textStyle("Chat")).toMatchObject(TITLE);
    expect(textStyle(/^Conversas novas chegam aqui primeiro/)).toMatchObject(DETAIL);

    const [row] = renderer.root.findAllByType(RequestRow);
    const [, name, , detail, excerpt] = row.findAllByType(Text);
    expect(flat(name.props.style)).toMatchObject({ ...inter.semiBold, ...NAME });
    expect(flat(detail.props.style)).toMatchObject(DETAIL);
    expect(flat(excerpt.props.style)).toMatchObject({ ...DETAIL, color: grey[900] });
  });

  it("os filtros têm 44 de altura e letra de 13", async () => {
    await render(ConversationRequestsScreen);

    expect(textStyle("Todas")).toMatchObject({ ...inter.medium, fontSize: 13, lineHeight: 19 });
    const pill = textNode("Todas").parent;
    expect(flat(pill.props.style)).toMatchObject({ minHeight: 44, paddingHorizontal: 12 });
  });

  it("nas arquivadas, o aviso tem letra de 13 e o contador de Novas é vermelho", async () => {
    await render(ConversationRequestsScreen);
    await act(async () => {
      pressable("Arquivadas").props.onPress();
    });
    await settle();

    expect(textStyle(/^Mensagens de quem está aqui não geram aviso/)).toMatchObject({
      ...inter.medium,
      fontSize: 13,
      lineHeight: 19,
      color: colors.brand.deep,
    });
    const [, count] = pressable("Novas, 3").findAllByType(Text);
    expect(flat(count.parent.props.style).backgroundColor).toBe(red[700]);
  });
});

describe("contato pela liderança (CHAT 23.15)", () => {
  const openWith = (profile) =>
    render(RestrictedContactScreen, { profile: profile ? JSON.stringify(profile) : undefined });

  it("traz o nome da pessoa, o escudo de 32 no amarelo do frame e o cadeado preto", async () => {
    await openWith({ id: "user-11", name: "Camila Barbosa", status: "active" });

    expect(textStyle("Para falar com Camila, fale com sua liderança")).toMatchObject({ ...inter.bold });
    expect(textNode("Sua liderança leva o assunto até Camila.")).toBeDefined();
    // Pelo cartão, e não pelo nome: o desenho do escudo é da AJUSTE-002.
    const [shield] = renderer.root.findByType(StateCard).findAllByType(Icon);
    expect(shield.props).toMatchObject({ color: yellow[700], size: 32 });
    expect(iconNamed("lock").props).toMatchObject({ color: colors.text.black, size: 20 });
    expect(textStyle("Você não pode iniciar conversa com esta pessoa.")).toMatchObject({
      ...inter.medium,
      fontSize: 13,
      lineHeight: 19,
    });
  });

  it("sem o nome, fala em \"esta pessoa\"", async () => {
    await openWith(null);

    expect(textNode("Para falar com esta pessoa, fale com sua liderança")).toBeDefined();
    expect(textNode("Sua liderança leva o assunto até esta pessoa.")).toBeDefined();
  });
});

describe("cabeçalho de tela", () => {
  it("fora do Chat, o título continua como antes", () => {
    renderPiece(React.createElement(ScreenHeader, { title: "Setores", subtitle: "Veja os setores." }));

    expect(textStyle("Setores")).toMatchObject({
      ...fontVariants.montserrat.bold,
      color: colors.text.primary,
    });
    expect(textStyle("Veja os setores.").color).toBe(colors.text.muted);
  });

  it("as abas têm o fundo lilás do frame", async () => {
    await render(ConversationListScreen);

    const [tabs] = renderer.root.findByType(PillTabs).findAllByType(View);
    expect(flat(tabs.props.style)).toMatchObject({ backgroundColor: primary[50], borderRadius: 12 });
  });
});
