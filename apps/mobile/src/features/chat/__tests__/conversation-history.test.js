// Histórico e rolagem da conversa no aplicativo (SPEC-026, T018 a T023, só a
// lógica): a janela de `createConversationMessagesStore` e as funções puras de
// `message-model.js`, sobre um servidor de teste com a semântica da pesquisa R2
// (`messageWindowOf`, a mesma do mock de cliente).
//
// O que depende do desenho dos CHAT 26.01 a 26.13 (textos, botões,
// `FlatList` com `maintainVisibleContentPosition`) fica para os testes de tela
// de T029, depois da conferência com o Figma (T032).
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "uuid-1") }));

const { REALTIME_EVENT } = require("@/services/chat/chat-service");
const { messageWindowOf, readMessageWindowMode } = require("@/services/chat/chat-message-window.mock");
const {
  buildTimeline,
  openingPointOf,
  unreadDividerOf,
  withUnreadDivider,
} = require("@/features/chat/message-model");
const {
  createConversationMessagesStore,
  LOAD_STATUS,
  PAGE_STATUS,
} = require("@/features/chat/useConversationMessages");

const CONVERSATION_ID = "conv-1";
const VIEWER = "user-1";
const OTHER = "user-2";
const LIMIT = 50;

function messageOf(seq, { author = OTHER, createdAt } = {}) {
  return {
    id: `msg-${seq}`,
    conversationId: CONVERSATION_ID,
    seq,
    body: `Mensagem ${seq}`,
    author: { id: author, name: author },
    createdAt: createdAt ?? new Date(Date.UTC(2026, 10, 1, 12, 0, seq % 60)).toISOString(),
  };
}

/** Servidor de teste: `total` mensagens visíveis e a janela de R2. */
function createServer(total) {
  const server = {
    messages: Array.from({ length: total }, (_, index) => messageOf(index + 1)),
    calls: [],
    failNext: null,
    listMessages: jest.fn(async (conversationId, params = {}) => {
      server.calls.push({ ...params });
      if (server.failNext) {
        const error = server.failNext;
        server.failNext = null;
        throw error;
      }
      const { mode, point, invalidField } = readMessageWindowMode(params);
      if (invalidField) throw Object.assign(new Error("400"), { status: 400 });

      return messageWindowOf(server.messages, { mode, point, limit: LIMIT });
    }),
    add(message) {
      server.messages.push(message);
      return message;
    },
  };

  return server;
}

function createHarness(server, { openAt, offline = false } = {}) {
  let emit = () => {};
  const realtime = { status: "open", isOffline: offline };
  const store = createConversationMessagesStore(
    CONVERSATION_ID,
    { userId: VIEWER, roles: [] },
    {
      openAt,
      deps: {
        listMessages: server.listMessages,
        sendMessage: jest.fn(async () => {
          throw new Error("não usado");
        }),
        markRead: jest.fn(async () => undefined),
        randomUUID: () => "uuid-1",
        hasRecentInteraction: () => true,
        markInteraction: () => {},
        subscribeInteraction: () => () => {},
        subscribeEvents: (listener) => {
          emit = listener;
          return () => {};
        },
        subscribeResync: () => () => {},
        subscribeRealtimeStatus: () => () => {},
        getRealtimeSnapshot: () => realtime,
      },
    },
  );

  return {
    store,
    realtime,
    state: () => store.getSnapshot(),
    seqs: () => store.getSnapshot().messages.map((item) => item.seq),
    deliver: (message) =>
      emit({ type: REALTIME_EVENT.MESSAGE_CREATED, data: { message } }),
  };
}

const flush = () => new Promise((resolve) => setTimeout(resolve, 0));

async function open(server, options) {
  const harness = createHarness(server, options);
  harness.store.start();
  await flush();
  return harness;
}

const range = (from, to) => Array.from({ length: to - from + 1 }, (_, index) => from + index);

describe("abrir a conversa (cenário 1.1, T018)", () => {
  it("sem não lidas, abre pelas mais recentes, com a última no fim", async () => {
    const server = createServer(120);
    const harness = await open(server, { openAt: openingPointOf({ hasUnread: false }) });

    expect(server.calls).toEqual([{}]);
    expect(harness.state().status).toBe(LOAD_STATUS.READY);
    expect(harness.seqs()).toEqual(range(71, 120));
    expect(harness.state()).toMatchObject({ hasMoreBefore: true, hasMoreAfter: false });
  });

  it("começa carregando (CHAT 26.02) e, sem mensagens, fica pronta e vazia (CHAT 26.06)", async () => {
    const server = createServer(0);
    const harness = createHarness(server);
    harness.store.start();

    expect(harness.state().status).toBe(LOAD_STATUS.LOADING);
    await flush();
    expect(harness.state()).toMatchObject({
      status: LOAD_STATUS.READY,
      messages: [],
      hasMoreBefore: false,
      hasMoreAfter: false,
    });
  });

  it("na falha, fica em erro (CHAT 26.11) e 'Tentar novamente' pede de novo pelo mesmo ponto", async () => {
    const server = createServer(120);
    server.failNext = Object.assign(new Error("500"), { status: 500 });
    const harness = await open(server, { openAt: { aroundSeq: 100 } });

    expect(harness.state().status).toBe(LOAD_STATUS.ERROR);
    harness.store.load();
    await flush();
    expect(server.calls).toEqual([{ aroundSeq: 100 }, { aroundSeq: 100 }]);
    expect(harness.state().status).toBe(LOAD_STATUS.READY);
  });
});

describe("abrir na primeira não lida (cenário 1.2, T019)", () => {
  const conversation = { hasUnread: true, lastSeq: 120, viewer: { lastReadSeq: 97 } };

  it("com `hasUnread`, abre com `aroundSeq = lastReadSeq + 1`", () => {
    expect(openingPointOf(conversation)).toEqual({ aroundSeq: 98 });
    expect(openingPointOf({ ...conversation, hasUnread: false })).toEqual({});
    // Sem a posição de leitura no `viewer`, abre pelas mais recentes.
    expect(openingPointOf({ hasUnread: true, viewer: {} })).toEqual({});
    expect(openingPointOf(null)).toEqual({});
  });

  it("carrega 25 antes da primeira não lida e até 25 a partir dela", async () => {
    const server = createServer(120);
    const harness = await open(server, { openAt: openingPointOf(conversation) });

    expect(server.calls).toEqual([{ aroundSeq: 98 }]);
    expect(harness.seqs()).toEqual(range(73, 120));
    expect(harness.state()).toMatchObject({ hasMoreBefore: true, hasMoreAfter: false });
  });

  it("a divisão de não lidas fica antes da primeira não lida, com N = lastSeq - lastReadSeq", () => {
    const messages = range(95, 100).map((seq) => messageOf(seq));
    const divider = unreadDividerOf(messages, { lastReadSeq: 97, lastSeq: 100 });

    expect(divider).toEqual({ seq: 98, count: 3 });
    expect(unreadDividerOf(messages, { lastReadSeq: 100, lastSeq: 100 })).toBeNull();
    expect(unreadDividerOf([], { lastReadSeq: 97, lastSeq: 100 })).toBeNull();
    expect(unreadDividerOf(messages, {})).toBeNull();
  });

  it("a divisão entra no grupo da data da primeira não lida, sem tirar as divisões por data", () => {
    const now = new Date("2026-11-20T12:00:00Z");
    const messages = [
      messageOf(1, { createdAt: "2026-11-10T12:00:00Z" }),
      messageOf(2, { createdAt: "2026-11-10T13:00:00Z" }),
      messageOf(3, { createdAt: "2026-11-11T09:00:00Z" }),
      messageOf(4, { createdAt: "2026-11-11T10:00:00Z" }),
    ];
    const timeline = buildTimeline({ messages }, now);
    const marked = withUnreadDivider(
      timeline,
      unreadDividerOf(messages, { lastReadSeq: 2, lastSeq: 4 }),
    );

    expect(marked.map((group) => group.day)).toEqual(timeline.map((group) => group.day));
    expect(marked).toHaveLength(2);
    expect(marked[0].entries.map((entry) => entry.kind)).toEqual(["message", "message"]);
    expect(marked[1].entries.map((entry) => entry.kind)).toEqual(["unread", "message", "message"]);
    expect(marked[1].entries[0].count).toBe(2);
    expect(withUnreadDivider(timeline, null)).toBe(timeline);
  });
});

describe("rolar para as antigas (cenário 1.3, T020)", () => {
  it("no topo, pede `beforeSeq` com o primeiro `seq` e acrescenta acima sem trocar os itens mostrados", async () => {
    const server = createServer(120);
    const harness = await open(server);
    const shown = harness.state().messages;

    harness.store.loadBefore();
    expect(harness.state().olderStatus).toBe(PAGE_STATUS.LOADING);
    await flush();

    expect(server.calls[1]).toEqual({ beforeSeq: 71 });
    expect(harness.seqs()).toEqual(range(21, 120));
    // Os itens já mostrados continuam os mesmos objetos, no fim da lista.
    expect(harness.state().messages.slice(50)).toEqual(shown);
    shown.forEach((item, index) => expect(harness.state().messages[50 + index]).toBe(item));
    expect(harness.state().olderStatus).toBe(PAGE_STATUS.IDLE);
  });

  it("uma carga por vez: o segundo pedido durante a carga não chama de novo", async () => {
    const server = createServer(120);
    const harness = await open(server);

    harness.store.loadBefore();
    harness.store.loadBefore();
    await flush();

    expect(server.calls).toEqual([{}, { beforeSeq: 71 }]);
  });

  it("na falha, fica em erro (CHAT 26.13) com as mensagens na tela, e 'Tentar novamente' carrega", async () => {
    const server = createServer(120);
    const harness = await open(server);
    server.failNext = Object.assign(new Error("rede"), { status: 0 });

    harness.store.loadBefore();
    await flush();
    expect(harness.state()).toMatchObject({ olderStatus: PAGE_STATUS.ERROR, hasMoreBefore: true });
    expect(harness.state().olderError).toBeTruthy();
    expect(harness.seqs()).toEqual(range(71, 120));

    harness.store.loadBefore();
    await flush();
    expect(harness.state()).toMatchObject({ olderStatus: PAGE_STATUS.IDLE, olderError: null });
    expect(harness.seqs()).toEqual(range(21, 120));
  });
});

describe("início da conversa (cenário 1.4, T021)", () => {
  it("com 500 mensagens, rola até a primeira sem faltar nem repetir e depois não chama mais nada", async () => {
    const server = createServer(500);
    const harness = await open(server);

    while (harness.state().hasMoreBefore) {
      harness.store.loadBefore();
      await flush();
    }

    expect(harness.seqs()).toEqual(range(1, 500));
    expect(new Set(harness.state().messages.map((item) => item.id)).size).toBe(500);
    const calls = server.calls.length;

    harness.store.loadBefore();
    await flush();
    expect(server.calls).toHaveLength(calls);
  });
});

describe("mensagem nova durante a leitura (cenário 1.5, T022)", () => {
  it("com a janela longe do fim, não entra, conta como nova e a ida ao fim recarrega as mais recentes", async () => {
    const server = createServer(200);
    const harness = await open(server, { openAt: { aroundSeq: 50 } });
    const before = harness.seqs();
    expect(harness.state().hasMoreAfter).toBe(true);

    const incoming = server.add(messageOf(201));
    harness.deliver(incoming);
    harness.deliver(incoming);
    await flush();

    expect(harness.seqs()).toEqual(before);
    expect(harness.state().newCount).toBe(1);
    // A recuperação de lacuna não roda fora do fim.
    expect(server.calls).toEqual([{ aroundSeq: 50 }]);

    harness.store.goToEnd();
    await flush();
    expect(server.calls[1]).toEqual({});
    expect(harness.seqs()).toEqual(range(152, 201));
    expect(harness.state()).toMatchObject({ newCount: 0, hasMoreAfter: false });
  });

  it("no fim, com a pessoa rolada para cima, entra sem a tela pular e conta como nova", async () => {
    const server = createServer(60);
    const harness = await open(server);
    harness.store.setFollowing(false);

    harness.deliver(server.add(messageOf(61)));
    await flush();

    expect(harness.seqs()).toEqual(range(11, 61));
    expect(harness.state().newCount).toBe(1);
    // Ir ao fim com a janela no fim não pede nada: só zera a contagem.
    harness.store.goToEnd();
    await flush();
    expect(server.calls).toEqual([{}]);
    expect(harness.state().newCount).toBe(0);
  });

  it("no fim e vendo o fim, entra como na SPEC-024, sem contar como nova", async () => {
    const server = createServer(60);
    const harness = await open(server);

    harness.deliver(server.add(messageOf(61)));
    await flush();

    expect(harness.seqs()).toContain(61);
    expect(harness.state().newCount).toBe(0);
  });

  it("voltar a ver o fim zera a contagem", async () => {
    const server = createServer(60);
    const harness = await open(server);
    harness.store.setFollowing(false);
    harness.deliver(server.add(messageOf(61)));
    await flush();

    harness.store.setFollowing(true);
    expect(harness.state().newCount).toBe(0);
  });

  it("a recuperação de lacuna da SPEC-024 roda com a janela no fim", async () => {
    const server = createServer(60);
    const harness = await open(server);
    server.add(messageOf(61));
    const skipped = server.add(messageOf(62));

    harness.deliver(skipped);
    await flush();

    expect(server.calls).toEqual([{}, { afterSeq: 60 }]);
    expect(harness.seqs().slice(-2)).toEqual([61, 62]);
  });

  it("ao rolar para baixo, pede `afterSeq` com o último `seq` até chegar ao fim", async () => {
    const server = createServer(200);
    const harness = await open(server, { openAt: { aroundSeq: 50 } });

    while (harness.state().hasMoreAfter) {
      harness.store.loadAfter();
      await flush();
    }

    expect(server.calls[1]).toEqual({ afterSeq: 74 });
    expect(harness.seqs()).toEqual(range(25, 200));
    // No fim, a mensagem nova volta a entrar.
    harness.deliver(server.add(messageOf(201)));
    await flush();
    expect(harness.seqs().at(-1)).toBe(201);
  });

  it("a mensagem que chega durante a carga que alcança o fim não se perde", async () => {
    const server = createServer(100);
    const harness = await open(server, { openAt: { aroundSeq: 50 } });

    // O servidor já leu até 100 quando a 101 é gravada e o evento chega,
    // ainda com a janela longe do fim.
    harness.store.loadAfter();
    harness.deliver(server.add(messageOf(101)));
    await flush();
    await flush();

    expect(harness.state().hasMoreAfter).toBe(false);
    expect(harness.seqs()).toEqual(range(25, 101));
  });
});

describe("sem conexão (caso de borda, DEC-017 q4, T023)", () => {
  it("fica só o que já está na tela, sem pedir trechos antes nem depois", async () => {
    const server = createServer(200);
    const harness = await open(server, { openAt: { aroundSeq: 100 } });
    harness.realtime.isOffline = true;

    harness.store.loadBefore();
    harness.store.loadAfter();
    await flush();

    expect(server.calls).toEqual([{ aroundSeq: 100 }]);
    expect(harness.seqs()).toEqual(range(75, 124));
    expect(harness.state()).toMatchObject({
      olderStatus: PAGE_STATUS.IDLE,
      newerStatus: PAGE_STATUS.IDLE,
    });

    // Com a conexão de volta, a carga segue.
    harness.realtime.isOffline = false;
    harness.store.loadBefore();
    await flush();
    expect(server.calls[1]).toEqual({ beforeSeq: 75 });
  });
});
