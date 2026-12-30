// Telas do histórico e da rolagem (SPEC-026, história 1, T029 e T030): a
// `MessageArea` em `FlatList` com `maintainVisibleContentPosition` e os estados
// dos CHAT 26.01 a 26.06, 26.11 e 26.13, e a tela da conversa abrindo pelo modo
// certo (do item da lista ou, por outro caminho, de `getConversation`). A
// lógica da janela tem testes próprios (`conversation-history.test.js`).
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
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "00000000-0000-4000-8000-000000000001") }));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { FlatList, StyleSheet, Text } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const HistoryStart = require("@/features/chat/components/HistoryStart").default;
const MessageArea = require("@/features/chat/components/MessageArea").default;
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const {
  historyStartOf,
  newMessagesLabelOf,
  OPEN_AT,
  openingOf,
  openingParamsOf,
  unreadLabelOf,
} = require("@/features/chat/history-presentation");
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { realtimeClient } = require("@/services/chat/realtime/realtime-client");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const { createPhone } = require("../test-support/phone-list");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });

let renderer;

function messageOf(seq, { author = "user-2", day = 1 } = {}) {
  return {
    id: `msg-${seq}`,
    conversationId: "conv-1",
    seq,
    body: `Mensagem ${seq}`,
    author: { id: author, name: author },
    createdAt: new Date(Date.UTC(2026, 10, day, 12, 0, seq % 60)).toISOString(),
  };
}

const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const list = () => renderer.root.findByType(FlatList);
/** O primeiro ancestral tocável do texto `label`. */
function pressableWithText(label) {
  let node = renderer.root.findAllByType(Text).find((text) => text.props.children === label);
  while (node && typeof node.props.onPress !== "function") node = node.parent;

  return node;
}

async function renderArea(props) {
  await act(async () => {
    renderer = create(React.createElement(MessageArea, { viewerId: "user-1", ...props }));
  });
}

async function updateArea(props) {
  await act(async () => {
    renderer.update(React.createElement(MessageArea, { viewerId: "user-1", ...props }));
  });
}

/** Simula a rolagem nativa: `offset` do topo, com conteúdo e vista dados. */
async function scrollTo(offset, { contentHeight = 2000, viewportHeight = 500 } = {}) {
  await act(async () => {
    list().props.onScroll({
      nativeEvent: {
        contentOffset: { x: 0, y: offset },
        contentSize: { width: 390, height: contentHeight },
        layoutMeasurement: { width: 390, height: viewportHeight },
      },
    });
  });
}

async function contentSized(height = 2000) {
  await act(async () => {
    list().props.onContentSizeChange(390, height);
  });
}

/** Simula a mudança de altura da lista, como quando o teclado abre. */
async function listSized(height) {
  await act(async () => {
    list().props.onLayout({ nativeEvent: { layout: { x: 0, y: 0, width: 390, height } } });
  });
}

/** Os pedidos de ida ao fim que chegam ao `ScrollView`, quem conhece a altura real do conteúdo. */
function spyOnListEnd() {
  const scrollToEnd = jest.fn();
  jest.spyOn(FlatList.prototype, "getScrollResponder").mockReturnValue({ scrollToEnd });
  // A repetição do quadro seguinte tem teste próprio.
  jest.spyOn(global, "requestAnimationFrame").mockImplementation(() => 0);

  return scrollToEnd;
}

/**
 * As medidas como o celular avisa: a da lista antes da do conteúdo, e nenhuma
 * que não tenha mudado na mesma lista. O conteúdo ocupa ao menos a altura dela.
 */
function createMeasurer() {
  const seen = new WeakMap();

  return async (viewportHeight, naturalHeight) => {
    const { instance } = list();
    const last = seen.get(instance) ?? {};
    const contentHeight = Math.max(viewportHeight, naturalHeight);
    seen.set(instance, { viewportHeight, contentHeight });
    if (last.viewportHeight !== viewportHeight) await listSized(viewportHeight);
    if (last.contentHeight !== contentHeight) await contentSized(contentHeight);
  };
}

afterEach(() => {
  jest.useRealTimers();
  jest.restoreAllMocks();
  act(() => renderer?.unmount());
  renderer = null;
});

describe("textos e abertura (funções puras)", () => {
  it("contagens no singular e no plural (CHAT 26.01 e 26.05)", () => {
    expect(unreadLabelOf(1)).toBe("1 mensagem não lida");
    expect(unreadLabelOf(3)).toBe("3 mensagens não lidas");
    expect(newMessagesLabelOf(1)).toBe("1 mensagem nova");
    expect(newMessagesLabelOf(4)).toBe("4 mensagens novas");
  });

  it("o item da lista com `hasUnread` leva a posição de leitura para a rota (T030)", () => {
    expect(openingParamsOf({ hasUnread: true, lastSeq: 9, viewer: { lastReadSeq: 6 } })).toEqual({
      open: OPEN_AT.UNREAD,
      lastReadSeq: "6",
      lastSeq: "9",
    });
    expect(openingParamsOf({ hasUnread: false, lastSeq: 9, viewer: { lastReadSeq: 9 } })).toEqual({
      open: OPEN_AT.LATEST,
    });
  });

  it("da rota abre sem esperar a conversa; por outro caminho, espera `getConversation`", () => {
    expect(openingOf({ open: "unread", lastReadSeq: "6", lastSeq: "9" }, null)).toEqual({
      aroundSeq: 7,
      unread: { lastReadSeq: 6, lastSeq: 9 },
    });
    expect(openingOf({ open: "latest" }, null)).toEqual({ aroundSeq: undefined, unread: null });
    expect(openingOf({}, null)).toBeNull();
    // Parâmetro inválido cai na conversa.
    expect(openingOf({ open: "unread", lastReadSeq: "x" }, null)).toBeNull();
    expect(
      openingOf({}, { hasUnread: true, lastSeq: 5, viewer: { lastReadSeq: 2 } }),
    ).toEqual({ aroundSeq: 3, unread: { lastReadSeq: 2, lastSeq: 5 } });
    expect(openingOf({}, { hasUnread: false, lastSeq: 5, viewer: { lastReadSeq: 5 } })).toEqual({
      aroundSeq: undefined,
      unread: null,
    });
  });

  it("o início da conversa 1 pra 1 traz o colega, o cargo, a propriedade e o 'desde' (CHAT 26.04)", () => {
    const direct = {
      type: "direct",
      createdAt: "2026-03-03T12:00:00Z",
      counterpart: { name: "Ana Souza", jobTitle: { name: "Recepcionista" }, property: { name: "Hotel Batel" } },
      viewer: { joinedAt: "2026-03-03T12:00:00Z" },
    };

    expect(historyStartOf(direct)).toMatchObject({
      title: "Início da conversa com Ana Souza",
      detail: "Recepcionista · Hotel Batel · desde 03/03/2026",
    });
    // Quem entrou depois vê o CHAT 26.07 (T046), e não o início.
    expect(
      historyStartOf({ ...direct, viewer: { joinedAt: "2026-05-01T12:00:00Z" } }),
    ).toBeNull();
  });
});

describe("início do histórico de grupo e canal (CHAT 26.15, 26.16, 26.19 e 26.20)", () => {
  const createdAt = "2026-11-12T15:00:00Z";
  const viewer = { joinedAt: createdAt };
  const created = {
    id: "h-1",
    action: "conversationCreated",
    occurredAt: createdAt,
    actor: { id: "user-2", name: "Carlos Pereira", status: "active" },
  };

  it("(26.15) grupo: \"Início do grupo …\" e \"Criado por … em …\", com o ícone de grupo", () => {
    const group = { type: "group", name: "Recepção — Turno da noite", createdAt, viewer };
    const start = historyStartOf(group, [created], "user-9");

    expect(start).toMatchObject({
      title: "Início do grupo Recepção — Turno da noite",
      detail: "Criado por Carlos Pereira em 12/11/2026",
    });
    expect(start.presentation.icon).toBe("users");
    // Sem o histórico, quem criou é o dono da conversa; sem os dois, só o título.
    expect(historyStartOf({ ...group, owner: { id: "user-3", name: "Ana Souza" } }, []).detail).toBe(
      "Criado por Ana Souza em 12/11/2026",
    );
    expect(historyStartOf(group, undefined).detail).toBe("");
    expect(historyStartOf(group, [created], "user-2").detail).toBe("Criado por você em 12/11/2026");
  });

  it("(26.16) canal da propriedade: \"Canal automático da propriedade …\", com o ícone `building`", () => {
    const channel = { type: "channel", channelKind: "property", property: { id: "p-1", name: "Hotel Batel" }, createdAt, viewer };
    const start = historyStartOf(channel, []);

    expect(start).toMatchObject({
      title: "Início do canal Hotel Batel",
      detail: "Canal automático da propriedade Hotel Batel",
    });
    expect(start.presentation.icon).toBe("building");
  });

  it("(26.19) canal geral: só o título, sem o nome da rede, que o contrato não traz", () => {
    expect(historyStartOf({ type: "channel", channelKind: "general", createdAt, viewer }, [])).toMatchObject({
      title: "Início do canal Rede Andrade — Geral",
      detail: "",
    });
  });

  it("(26.20) canal manual: \"Início do canal …\" e \"Criado por … em …\"", () => {
    const channel = { type: "channel", channelKind: "manual", name: "Gerentes regionais", createdAt, viewer };

    expect(historyStartOf(channel, [created])).toMatchObject({
      title: "Início do canal Gerentes regionais",
      detail: "Criado por Carlos Pereira em 12/11/2026",
    });
  });

  it("quem entrou depois do começo continua com o aviso do CHAT 26.07", () => {
    const group = { type: "group", name: "Equipe", createdAt, viewer: { joinedAt: "2026-11-20T10:00:00Z" } };

    expect(historyStartOf(group, [created])).toBeNull();
  });
});

describe("área das mensagens em FlatList (T029)", () => {
  const messages = [1, 2, 3, 4, 5].map((seq) => messageOf(seq, { day: seq < 4 ? 1 : 2 }));

  it("usa `FlatList` com `maintainVisibleContentPosition` (FR-007)", async () => {
    await renderArea({ messages });

    // A linha 0 é a data.
    expect(list().props.maintainVisibleContentPosition).toEqual({ minIndexForVisible: 1 });
    expect(renderer.root.findAllByType(MessageBubble)).toHaveLength(5);
  });

  it("carregando ao abrir mostra o esqueleto (CHAT 26.02); sem mensagens, o vazio (CHAT 26.06)", async () => {
    await renderArea({ isLoading: true });
    expect(texts()).toContain("Carregando mensagens…");

    await updateArea({ messages: [] });
    expect(texts()).toContain("Nenhuma mensagem por aqui");
  });

  it("sem não lidas, abre no fim (cenário 1.1)", async () => {
    const scrollToEnd = spyOnListEnd();
    const estimated = jest.spyOn(FlatList.prototype, "scrollToEnd").mockImplementation(() => {});
    const scrollToIndex = jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    await renderArea({ messages });
    await contentSized();

    expect(scrollToEnd).toHaveBeenCalledWith({ animated: false });
    // Sem linhas medidas, o fim que a `FlatList` calcula é o começo da lista.
    expect(estimated).not.toHaveBeenCalled();
    expect(scrollToIndex).not.toHaveBeenCalled();
  });

  it("a ida ao fim se repete no quadro seguinte, com a tela nova já montada (AJUSTE-039)", async () => {
    const scrollToEnd = spyOnListEnd();
    const frames = [];
    requestAnimationFrame.mockImplementation((callback) => frames.push(callback));
    await renderArea({ messages });
    await contentSized();
    expect(scrollToEnd).toHaveBeenCalledTimes(1);

    frames.forEach((callback) => callback());
    expect(scrollToEnd.mock.calls).toEqual([[{ animated: false }], [{ animated: false }]]);
  });

  it("com não lidas, mostra a divisão antes da primeira não lida e abre nela (cenário 1.2, CHAT 26.01)", async () => {
    const scrollToEnd = spyOnListEnd();
    const scrollToIndex = jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    await renderArea({ messages, unreadDivider: { seq: 4, count: 2 } });

    const rows = list().props.data;
    const dividerIndex = rows.findIndex((row) => row.kind === "unread");
    expect(rows[dividerIndex + 1].entry.message.seq).toBe(4);
    // A divisão de data do segundo dia vem antes da divisão de não lidas.
    expect(rows[dividerIndex - 1].kind).toBe("day");
    expect(texts()).toContain("2 mensagens não lidas");

    await contentSized();
    expect(scrollToIndex).toHaveBeenCalledWith({ index: dividerIndex, viewPosition: 0, animated: false });
    expect(scrollToEnd).not.toHaveBeenCalled();
  });

  it("depois de uma nova carga (ida ao fim), abre no fim, mesmo com a divisão", async () => {
    const scrollToEnd = spyOnListEnd();
    const scrollToIndex = jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    const props = { messages, unreadDivider: { seq: 4, count: 2 } };
    await renderArea(props);
    await contentSized();
    await updateArea({ ...props, isLoading: true });
    await updateArea(props);
    await contentSized(2100);

    expect(scrollToIndex).toHaveBeenCalledTimes(1);
    expect(scrollToEnd).toHaveBeenCalled();
  });

  it("perto do topo, com mais antes, pede o trecho anterior; carregando, o aviso do CHAT 26.03 (cenário 1.3)", async () => {
    const onLoadOlder = jest.fn();
    const props = { messages, hasMoreBefore: true, olderStatus: "idle", onLoadOlder };
    await renderArea(props);
    await contentSized();
    await scrollTo(1500);
    expect(onLoadOlder).not.toHaveBeenCalled();

    await scrollTo(40);
    expect(onLoadOlder).toHaveBeenCalledTimes(1);

    await updateArea({ ...props, olderStatus: "loading" });
    expect(texts()).toContain("Carregando mensagens anteriores…");
    await scrollTo(20);
    expect(onLoadOlder).toHaveBeenCalledTimes(1);
  });

  it("antes de posicionar a abertura, não pede o trecho anterior", async () => {
    const onLoadOlder = jest.fn();
    await renderArea({ messages, hasMoreBefore: true, olderStatus: "idle", onLoadOlder });
    await scrollTo(0);

    expect(onLoadOlder).not.toHaveBeenCalled();
  });

  it("na falha do trecho anterior, o aviso do CHAT 26.13 com 'Tentar novamente', sem repetir sozinho", async () => {
    const onLoadOlder = jest.fn();
    const onRetryOlder = jest.fn();
    await renderArea({ messages, hasMoreBefore: true, olderStatus: "error", onLoadOlder, onRetryOlder });
    await contentSized();

    expect(texts()).toContain("Não foi possível carregar as mensagens anteriores.");
    await scrollTo(0);
    expect(onLoadOlder).not.toHaveBeenCalled();

    await act(async () => {
      pressableWithText("Tentar novamente").props.onPress();
    });
    expect(onRetryOlder).toHaveBeenCalledTimes(1);
  });

  it("sem mais nada antes, mostra o início da conversa (cenário 1.4, CHAT 26.04)", async () => {
    const start = { title: "Início da conversa com Ana Souza", detail: "desde 03/03/2026", presentation: { avatar: { name: "Ana Souza" }, icon: "thread" } };
    const onLoadOlder = jest.fn();
    await renderArea({
      messages,
      hasMoreBefore: false,
      onLoadOlder,
      historyStart: React.createElement(HistoryStart, { start }),
    });
    await contentSized();
    await scrollTo(0);

    expect(texts()).toContain("Início da conversa com Ana Souza");
    expect(onLoadOlder).not.toHaveBeenCalled();
  });

  it("com a janela longe do fim, perto do fim pede o trecho seguinte", async () => {
    jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    const onLoadNewer = jest.fn();
    await renderArea({ messages, unreadDivider: { seq: 4, count: 2 }, hasMoreAfter: true, onLoadNewer });
    await contentSized();
    await scrollTo(1450);

    expect(onLoadNewer).toHaveBeenCalledTimes(1);
  });

  it("o último trecho que chega não leva ao fim quem lia as não lidas (FR-007)", async () => {
    jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    const scrollToEnd = spyOnListEnd();
    const props = { messages, unreadDivider: { seq: 4, count: 2 } };
    await renderArea({ ...props, hasMoreAfter: true });
    await contentSized();
    // O fim do que já chegou.
    await scrollTo(1500);

    await updateArea({ ...props, hasMoreAfter: false });
    await contentSized(4000);
    expect(scrollToEnd).not.toHaveBeenCalled();

    await scrollTo(3500, { contentHeight: 4000 });
    await contentSized(4060);
    expect(scrollToEnd).toHaveBeenCalled();
  });

  it("o trecho que cabe na tela, com mais mensagens por vir, não conta como o fim (FR-007)", async () => {
    jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    const scrollToEnd = spyOnListEnd();
    const props = { messages, unreadDivider: { seq: 4, count: 2 } };
    const measure = createMeasurer();
    await renderArea({ ...props, hasMoreAfter: true });
    await measure(500, 400);

    await updateArea({ ...props, hasMoreAfter: false });
    await measure(500, 1400);
    expect(scrollToEnd).not.toHaveBeenCalled();
  });

  it("informa se a pessoa está vendo o fim e mostra 'N mensagens novas' com a ida ao fim (cenário 1.5, CHAT 26.05)", async () => {
    const scrollToEnd = spyOnListEnd();
    const onFollowingChange = jest.fn();
    const onGoToEnd = jest.fn();
    const props = { messages, onFollowingChange, onGoToEnd };
    await renderArea(props);
    await contentSized();
    await scrollTo(600);
    expect(onFollowingChange).toHaveBeenLastCalledWith(false);

    await updateArea({ ...props, newCount: 1 });
    expect(texts()).toContain("1 mensagem nova");
    scrollToEnd.mockClear();
    await act(async () => {
      renderer.root.findByProps({ accessibilityLabel: "1 mensagem nova" }).props.onPress();
    });
    expect(onGoToEnd).toHaveBeenCalledTimes(1);
    expect(scrollToEnd).toHaveBeenCalledWith({ animated: true });
    expect(onFollowingChange).toHaveBeenLastCalledWith(true);

    await updateArea({ ...props, newCount: 3 });
    expect(texts()).toContain("3 mensagens novas");
  });

  it("a ida ao fim não para no caminho com as linhas que vão sendo desenhadas; para se a pessoa rolar (AJUSTE-039)", async () => {
    const scrollToEnd = spyOnListEnd();
    const onFollowingChange = jest.fn();
    await renderArea({ messages, newCount: 1, onFollowingChange });
    await contentSized();
    const goToEnd = () =>
      act(async () => renderer.root.findByProps({ accessibilityLabel: "1 mensagem nova" }).props.onPress());

    await scrollTo(200);
    await goToEnd();
    await scrollTo(900);
    expect(onFollowingChange).toHaveBeenLastCalledWith(true);
    scrollToEnd.mockClear();
    await contentSized(2400);
    expect(scrollToEnd.mock.calls).toEqual([[{ animated: false }]]);

    await goToEnd();
    await act(async () => list().props.onScrollBeginDrag());
    await scrollTo(900, { contentHeight: 2400 });
    scrollToEnd.mockClear();
    await contentSized(2500);
    expect(scrollToEnd).not.toHaveBeenCalled();
  });

  it("a nova tentativa de abrir na linha não alcança a lista da carga seguinte (AJUSTE-039)", async () => {
    jest.useFakeTimers();
    const scrollToIndex = jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(function fail({ index }) {
      this.props.onScrollToIndexFailed({ index, averageItemLength: 0 });
    });
    const retry = async () => {
      scrollToIndex.mockClear();
      await act(async () => jest.advanceTimersByTime(50));
    };
    const props = { messages, unreadDivider: { seq: 4, count: 2 } };
    await renderArea(props);
    await contentSized();
    await retry();
    expect(scrollToIndex).toHaveBeenCalledTimes(1);

    // A carga seguinte traz a mesma divisão, noutra lista.
    await updateArea({ ...props, isLoading: true });
    await updateArea(props);
    await retry();
    expect(scrollToIndex).not.toHaveBeenCalled();

    // Quem já começou a rolar também não é puxado de volta.
    await updateArea({ ...props, anchorSeq: 2 });
    await contentSized();
    await act(async () => list().props.onScrollBeginDrag());
    await retry();
    expect(scrollToIndex).not.toHaveBeenCalled();
  });

  it("depois de um salto, avisa de novo que a pessoa vê o fim (AJUSTE-039)", async () => {
    jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
    const onFollowingChange = jest.fn();
    const props = { messages, onFollowingChange };
    const measure = createMeasurer();
    await renderArea(props);
    await measure(500, 400);
    await updateArea({ ...props, isLoading: true });
    await measure(500, 330);
    onFollowingChange.mockClear();

    // O salto deixa a conversa sem acompanhar o fim, e aqui ele está à vista.
    await updateArea({ ...props, anchorSeq: 2 });
    await measure(500, 400);
    expect(onFollowingChange).toHaveBeenLastCalledWith(true);
  });

  it("quando o teclado encurta a lista, quem via o fim continua vendo (AJUSTE-039)", async () => {
    const scrollToEnd = spyOnListEnd();
    await renderArea({ messages });
    await listSized(500);
    expect(scrollToEnd).not.toHaveBeenCalled();
    await contentSized();

    for (const height of [250, 227, 500]) {
      scrollToEnd.mockClear();
      await listSized(height);
      expect(scrollToEnd.mock.calls).toEqual([[{ animated: false }]]);
    }
  });

  it.each([
    ["depois das mensagens", { isLoading: false }],
    ["antes das mensagens", { isLoading: true }],
  ])(
    "com não lidas que cabem na tela, o teclado também não esconde o fim (conversa que chega %s; AJUSTE-039)",
    async (_order, { isLoading }) => {
      const scrollToEnd = spyOnListEnd();
      const scrollToIndex = jest.spyOn(FlatList.prototype, "scrollToIndex").mockImplementation(() => {});
      const onFollowingChange = jest.fn();
      const props = { messages, onFollowingChange, unreadDivider: { seq: 2, count: 4 } };
      const measure = createMeasurer();
      if (isLoading) {
        await renderArea({ ...props, isLoading });
        await measure(500, 330);
        await updateArea({ ...props, isLoading: false });
      } else {
        await renderArea(props);
      }
      await measure(500, 400);
      // Tudo à vista: a rolagem até a divisão não sai do lugar, e o Android não avisa nada.
      expect(scrollToIndex).toHaveBeenCalledTimes(1);
      // O iPhone deixa puxar a lista além do começo, e o fim continua à vista.
      await scrollTo(-90, { contentHeight: 500 });

      await measure(250, 400);
      expect(scrollToEnd).toHaveBeenCalled();
      expect(scrollToIndex).toHaveBeenCalledTimes(1);

      // A resposta enviada também aparece.
      scrollToEnd.mockClear();
      await measure(250, 460);
      expect(scrollToEnd).toHaveBeenCalled();
      expect(onFollowingChange).not.toHaveBeenCalledWith(false);
    },
  );

  it("quando o teclado encurta a lista, quem lia mensagens antigas não sai do lugar (AJUSTE-039)", async () => {
    const scrollToEnd = spyOnListEnd();
    await renderArea({ messages });
    await contentSized();
    await scrollTo(600);
    scrollToEnd.mockClear();
    await listSized(250);

    // Longe do fim da conversa, com um trecho seguinte ainda por carregar.
    await scrollTo(1750, { viewportHeight: 250 });
    await updateArea({ messages, hasMoreAfter: true });
    await listSized(500);
    expect(scrollToEnd).not.toHaveBeenCalled();
  });
});

describe.each(["android", "ios"])("onde a conversa para no celular (%s; AJUSTE-039)", (system) => {
  const ROW_HEIGHTS = { header: 120, day: 30, unread: 24, notice: 36, message: 60 };
  const someMessages = (count) => Array.from({ length: count }, (_item, index) => messageOf(index + 1));
  const pendingOf = (id) => ({
    clientMessageId: id,
    body: `Enviada ${id}`,
    createdAt: "2026-11-01T12:30:00.000Z",
    status: "sending",
  });
  const someNotices = (count, occurredAt = messageOf(3).createdAt) =>
    Array.from({ length: count }, (_item, index) => ({
      id: `aviso-${index}`,
      icon: "info",
      text: `Aviso ${index}`,
      occurredAt,
    }));
  let phone;
  let props;

  /** Abre a conversa numa lista de 500 pontos. */
  async function open(initial) {
    phone = createPhone({
      getList: list,
      heightOf: (row) => row.entry?.message?.height ?? ROW_HEIGHTS[row.kind],
      system,
      height: 500,
    });
    props = initial;
    await renderArea(props);
    await phone.settle();
  }

  async function change(changes) {
    props = { ...props, ...changes };
    await updateArea(props);
    await phone.settle();
  }

  it("abre na última mensagem e mostra inteira a que chega depois", async () => {
    await open({ messages: someMessages(20) });
    expect(phone.distanceToEnd()).toBe(0);

    await change({ messages: [...props.messages, { ...messageOf(21), height: 320 }] });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it("na conversa que cabe na tela, a mensagem que chega não fica abaixo da borda", async () => {
    await open({ messages: someMessages(2) });
    for (const count of [3, 4, 5]) {
      await change({ messages: someMessages(count) });
      expect(phone.distanceToEnd()).toBe(0);
    }
  });

  it("na conversa nova, as primeiras mensagens aparecem", async () => {
    await open({ messages: [] });
    for (const count of [1, 2, 3]) {
      await change({ messages: someMessages(count) });
      expect(phone.distanceToEnd()).toBe(0);
    }
  });

  it("a mensagem enviada aparece para quem lia as antigas; a de um colega não tira a pessoa do lugar", async () => {
    await open({ messages: someMessages(20) });
    await phone.drag(200);
    const reading = phone.topOf("message-msg-5");

    await change({ messages: someMessages(21) });
    expect(phone.topOf("message-msg-5")).toBe(reading);

    await change({ pending: [pendingOf("a")] });
    expect(phone.distanceToEnd()).toBe(0);

    // A confirmação e a falha não contam como envio.
    await phone.drag(200);
    await change({ pending: [{ ...pendingOf("a"), status: "failed" }] });
    await change({ messages: [...someMessages(21), messageOf(22, { author: "user-1" })], pending: [] });
    expect(phone.topOf("message-msg-5")).toBe(reading);
  });

  it("a mensagem enviada antes de a conversa carregar também aparece", async () => {
    const unreadDivider = { seq: 5, count: 26 };
    await open({ isLoading: true });
    await change({ pending: [pendingOf("a")] });
    await change({ isLoading: false, messages: someMessages(30), unreadDivider });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it("os avisos do histórico, que chegam depois, não escondem a primeira não lida", async () => {
    await open({ messages: someMessages(4), unreadDivider: { seq: 2, count: 3 } });
    expect(phone.distanceToEnd()).toBe(0);

    await change({ notices: someNotices(12) });
    expect(phone.topOf("unread")).toBe(0);

    // Só na abertura: quem rolou até o fim continua nele.
    await phone.drag(Infinity);
    await change({ notices: someNotices(14) });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it("numa conversa longa, a faixa das fixadas e os avisos também não escondem a primeira não lida", async () => {
    await open({ messages: someMessages(20), unreadDivider: { seq: 16, count: 5 } });
    await phone.resize(443);
    await change({ notices: someNotices(3, messageOf(17).createdAt) });
    expect(phone.topOf("unread")).toBe(0);
  });

  it("quem abriu na primeira não lida e vê o fim também vê a mensagem que chega e a que envia", async () => {
    await open({ messages: someMessages(4), unreadDivider: { seq: 2, count: 3 } });
    await change({ messages: [...props.messages, { ...messageOf(5), height: 320 }] });
    expect(phone.distanceToEnd()).toBe(0);
    await change({ notices: someNotices(12) });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it("os avisos do histórico não escondem a mensagem que a pessoa já enviou", async () => {
    await open({ messages: someMessages(2), unreadDivider: { seq: 2, count: 1 } });
    await change({ pending: [pendingOf("a")] });
    await change({ notices: someNotices(12) });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it.each([
    ["curta", 4, 2],
    ["longa", 20, 16],
  ])("com o teclado aberto, os avisos não levam a conversa %s de volta à primeira não lida", async (_size, count, seq) => {
    await open({ messages: someMessages(count), unreadDivider: { seq, count: count - seq + 1 } });
    await phone.resize(250);
    await change({ notices: someNotices(12, messageOf(seq + 1).createdAt) });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it.each([
    ["o teclado que abre", () => phone.resize(200)],
    ["a mensagem que chega", () => change({ messages: [...props.messages, { ...messageOf(5), height: 320 }] })],
  ])("depois do aviso que coube na tela, %s não leva de volta à primeira não lida", async (_what, happen) => {
    await open({ messages: someMessages(4), unreadDivider: { seq: 2, count: 3 } });
    await change({ notices: someNotices(1) });
    await happen();
    expect(phone.distanceToEnd()).toBe(0);
  });

  it.each([
    ["sem avisos", 0],
    ["depois de avisos que passaram um pouco da tela", 4],
  ])("%s, a última mensagem que cresce com uma reação continua inteira na tela", async (_when, noticeCount) => {
    await open({ messages: someMessages(4), unreadDivider: { seq: 2, count: 3 } });
    if (noticeCount) await change({ notices: someNotices(noticeCount) });
    await change({ messages: [...props.messages.slice(0, -1), { ...props.messages.at(-1), height: 400 }] });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it("quem rolou até o fim não volta à primeira não lida com os avisos que chegam depois", async () => {
    await open({ messages: someMessages(20), unreadDivider: { seq: 3, count: 18 } });
    expect(phone.topOf("unread")).toBe(0);
    await phone.drag(Infinity);
    await change({ notices: someNotices(12) });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it.each([
    ["quem chegou ao topo", 0, 0],
    ["quem chegou ao topo de um grupo com avisos antigos", 2, 0],
    ["quem já voltou a descer num grupo com muitos avisos antigos", 12, 1200],
  ])("o trecho anterior não tira do lugar %s (FR-007)", async (_who, noticeCount, offset) => {
    const notices = someNotices(noticeCount, "2026-10-01T12:00:00.000Z");
    await open({ messages: someMessages(50).slice(25), notices, hasMoreBefore: true });
    await phone.drag(100);
    await change({ olderStatus: "loading" });
    await phone.drag(offset);
    const reading = phone.topOf("message-msg-26");
    await change({ messages: someMessages(50), olderStatus: "idle" });
    expect(phone.topOf("message-msg-26")).toBe(reading);
  });

  it("a conversa só com avisos também abre no último e acompanha o seguinte", async () => {
    await open({ messages: [], notices: someNotices(20) });
    expect(phone.distanceToEnd()).toBe(0);
    await change({ notices: someNotices(22) });
    expect(phone.distanceToEnd()).toBe(0);
  });

  it("o teclado leva junto quem via o fim, e não tira do lugar quem lia as antigas", async () => {
    await open({ messages: someMessages(20) });
    for (const height of [250, 227, 500]) {
      await phone.resize(height);
      expect(phone.distanceToEnd()).toBe(0);
    }

    await phone.drag(300);
    const reading = phone.topOf("message-msg-7");
    await phone.resize(250);
    expect(phone.topOf("message-msg-7")).toBe(reading);
  });

  it("o fim que reaparece ao fechar o teclado volta a ser acompanhado", async () => {
    await open({ messages: someMessages(9) });
    await phone.resize(250);
    // Com o teclado fechado, esta posição já é o fim.
    await phone.drag(184);
    expect(phone.distanceToEnd()).toBe(250);
    await phone.resize(500);
    expect(phone.distanceToEnd()).toBe(0);

    await change({ messages: [...props.messages, { ...messageOf(10), height: 200 }] });
    expect(phone.distanceToEnd()).toBe(0);
  });
});

describe("tela da conversa abre pelo modo certo (T030)", () => {
  const contextOf = (user) => ({ roles: user.roles, userId: user.id });

  async function settle() {
    for (let round = 0; round < 3; round += 1) {
      await act(async () => {
        await new Promise((resolve) => setTimeout(resolve, 0));
      });
    }
  }

  async function renderScreen(params) {
    mockSession.user = ADMIN;
    Object.keys(mockParams).forEach((key) => delete mockParams[key]);
    Object.assign(mockParams, params);
    realtimeClient.start(contextOf(ADMIN));
    await act(async () => {
      renderer = create(React.createElement(ConversationScreen));
    });
    await settle();
  }

  beforeEach(() => {
    resetChatMock();
    resetUserActivity();
    markUserInteraction();
  });

  afterEach(() => {
    realtimeClient.stop();
  });

  it("da lista, com não lidas, pede `aroundSeq = lastReadSeq + 1` sem esperar a conversa", async () => {
    let releaseConversation;
    const original = chatService.getConversation;
    jest.spyOn(chatService, "getConversation").mockImplementation(
      (...args) =>
        new Promise((resolve) => {
          releaseConversation = () => resolve(original(...args));
        }),
    );
    const listSpy = jest.spyOn(chatService, "listConversationMessages");

    await renderScreen({ id: IDS.direct, open: "unread", lastReadSeq: "2", lastSeq: "3" });

    expect(listSpy).toHaveBeenCalled();
    expect(listSpy.mock.calls[0][1]).toEqual({ aroundSeq: 3 });
    await act(async () => {
      releaseConversation();
    });
    await settle();
    expect(texts()).toContain("1 mensagem não lida");
  });

  it("da lista, sem não lidas, pede as mais recentes", async () => {
    const listSpy = jest.spyOn(chatService, "listConversationMessages");

    await renderScreen({ id: IDS.group, open: "latest" });

    expect(listSpy.mock.calls[0][1]).toEqual({});
    expect(texts().some((text) => typeof text === "string" && text.includes("não lida"))).toBe(false);
  });

  it("por outro caminho, busca a conversa antes e abre na primeira não lida dela", async () => {
    const conversationSpy = jest.spyOn(chatService, "getConversation");
    const listSpy = jest.spyOn(chatService, "listConversationMessages");

    await renderScreen({ id: IDS.direct });

    expect(conversationSpy).toHaveBeenCalled();
    expect(listSpy).toHaveBeenCalledTimes(1);
    expect(listSpy.mock.calls[0][1]).toEqual({ aroundSeq: 3 });
    expect(conversationSpy.mock.invocationCallOrder[0]).toBeLessThan(listSpy.mock.invocationCallOrder[0]);
    expect(texts()).toContain("1 mensagem não lida");
  });

  it("a nova busca da conversa no foco não troca a abertura", async () => {
    const listSpy = jest.spyOn(chatService, "listConversationMessages");

    await renderScreen({ id: IDS.direct });
    // Depois de abrir, a conversa já está lida: `hasUnread` falso na próxima busca.
    await act(async () => {
      renderer.update(React.createElement(ConversationScreen));
    });
    await settle();

    expect(listSpy).toHaveBeenCalledTimes(1);
  });

  it("o espaço do teclado é o último da coluna, com a área das mensagens encolhendo (AJUSTE-039)", async () => {
    await renderScreen({ id: IDS.group, open: "latest" });

    const column = renderer.toJSON().children.map((child) => StyleSheet.flatten(child.props.style));
    expect(column.at(-1)).toMatchObject({ height: 0, flexShrink: 1 });
    expect(column.filter((style) => style?.flex === 1)).toHaveLength(1);
  });

  it("na falha das mensagens, o CHAT 26.11 com 'Tentar novamente', e o campo de escrever continua", async () => {
    jest
      .spyOn(chatService, "listConversationMessages")
      .mockRejectedValueOnce(new ApiRequestError("falha", { status: 500 }));

    await renderScreen({ id: IDS.group, open: "latest" });

    expect(texts()).toContain("Não foi possível carregar as mensagens");
    expect(texts()).toContain("Confira sua internet e tente novamente.");
    expect(renderer.root.findAllByType(Composer)).toHaveLength(1);
  });
});
