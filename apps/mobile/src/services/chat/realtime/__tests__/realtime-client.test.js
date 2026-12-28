// Cliente em tempo real do Chat (SPEC-024, T059; ADR-043, itens 3 a 5;
// pesquisa, R6 e R15): ticket, conexão, `ping` a cada 5 minutos, reconexão com
// espera crescente depois de uma queda, reconexão no `connectionExpiresAt` pelo
// fluxo de 401 e renovação do ADR-005, regra de interação e `userInactivated`.
//
// O `WebSocket` é trocado por um socket falso, e o tempo, pelos temporizadores
// falsos do Jest. No teste do vencimento, o pedido do ticket passa pelo cliente
// HTTP de verdade, com o `fetch` falso, para conferir o fluxo do ADR-005.
jest.mock("../../../storage/token-storage", () => ({
  getAccessToken: jest.fn(),
}));
jest.mock("../../../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

process.env.EXPO_PUBLIC_API_BASE_URL = "https://api.sura.test";

const { getAccessToken } = require("../../../storage/token-storage");
const { setAuthenticationRecoveryHandler } = require("../../../http/client");
const chat = require("../../chat-service");
const {
  createRealtimeClient,
  PING_INTERVAL_MS,
  REALTIME_STATUS,
  reconnectDelayMs,
} = require("../realtime-client");

const CONTEXT = Object.freeze({ roles: ["admin"], userId: "user-1" });

class FakeSocket {
  static instances = [];

  constructor(url) {
    this.url = url;
    this.readyState = 0;
    this.sent = [];
    this.closedByClient = null;
    FakeSocket.instances.push(this);
  }

  send(data) {
    this.sent.push(JSON.parse(data));
  }

  close(code = 1000) {
    this.closedByClient = code;
    this.readyState = 3;
    this.onclose?.({ code, reason: "", wasClean: true });
  }

  // --- Lado do servidor ---------------------------------------------------

  open() {
    this.readyState = 1;
    this.onopen?.({});
  }

  receive(event) {
    this.onmessage?.({ data: JSON.stringify(event) });
  }

  closeWith(reason) {
    this.receive({
      type: "connection.closing",
      eventId: "00000000-0000-4000-8000-000000000099",
      occurredAt: new Date().toISOString(),
      data: { reason },
    });
    this.readyState = 3;
    this.onclose?.({ code: 1000, reason, wasClean: true });
  }

  drop() {
    this.readyState = 3;
    this.onclose?.({ code: 1006, reason: "", wasClean: false });
  }

  refuse() {
    this.readyState = 3;
    this.onerror?.({});
    this.onclose?.({ code: 1006, reason: "", wasClean: false });
  }
}

const lastSocket = () => FakeSocket.instances[FakeSocket.instances.length - 1];

function ticketFor(number, { ttlMs = 15 * 60 * 1000 } = {}) {
  const now = Date.now();

  return {
    ticket: `t${number}`,
    url: `wss://api.sura.test/api/v1/chat/realtime?ticket=t${number}`,
    expiresAt: new Date(now + 60 * 1000).toISOString(),
    connectionExpiresAt: new Date(now + ttlMs).toISOString(),
  };
}

/** Deixa as promessas pendentes andarem, sem avançar o relógio. */
async function settle() {
  await jest.advanceTimersByTimeAsync(0);
}

function buildClient(overrides = {}) {
  let ticketNumber = 0;
  const interaction = { recent: true, listeners: new Set() };
  const network = { listeners: new Set() };
  const appState = { listeners: new Set() };

  const deps = {
    requestTicket: jest.fn(async () => {
      ticketNumber += 1;
      return ticketFor(ticketNumber);
    }),
    createSocket: (url) => new FakeSocket(url),
    hasRecentInteraction: () => interaction.recent,
    subscribeInteraction: (listener) => {
      interaction.listeners.add(listener);
      return () => interaction.listeners.delete(listener);
    },
    subscribeNetwork: (listener) => {
      network.listeners.add(listener);
      return () => network.listeners.delete(listener);
    },
    subscribeAppState: (listener) => {
      appState.listeners.add(listener);
      return () => appState.listeners.delete(listener);
    },
    random: () => 1,
    ...overrides,
  };
  const client = createRealtimeClient(deps);

  return {
    client,
    deps,
    interact() {
      interaction.recent = true;
      for (const listener of [...interaction.listeners]) listener();
    },
    goIdle() {
      interaction.recent = false;
    },
    setNetwork(isConnected) {
      for (const listener of [...network.listeners]) listener(isConnected);
    },
    setAppState(state) {
      for (const listener of [...appState.listeners]) listener(state);
    },
  };
}

beforeEach(() => {
  jest.useFakeTimers();
  FakeSocket.instances = [];
});

afterEach(() => {
  jest.useRealTimers();
  delete global.fetch;
});

describe("espera da reconexão", () => {
  it("cresce 1, 2, 4, 8, 16 e fica em no máximo 30 segundos", () => {
    const max = () => 1;

    expect([0, 1, 2, 3, 4, 5, 6, 10].map((attempt) => reconnectDelayMs(attempt, max))).toEqual([
      1000, 2000, 4000, 8000, 16000, 30000, 30000, 30000,
    ]);
  });

  it("é aleatória, entre a metade e o valor da tentativa", () => {
    expect(reconnectDelayMs(0, () => 0)).toBe(500);
    expect(reconnectDelayMs(5, () => 0)).toBe(15000);
    expect(reconnectDelayMs(3, () => 0.5)).toBe(6000);
  });
});

describe("conexão", () => {
  it("pede o ticket, abre o WebSocket na url devolvida e expõe o estado", async () => {
    const { client, deps } = buildClient();
    const statuses = [];
    client.subscribeStatus(() => statuses.push(client.getSnapshot().status));

    client.start(CONTEXT);
    await settle();

    expect(deps.requestTicket).toHaveBeenCalledWith(CONTEXT);
    expect(lastSocket().url).toBe("wss://api.sura.test/api/v1/chat/realtime?ticket=t1");
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.CONNECTING);

    lastSocket().open();

    expect(client.getSnapshot()).toMatchObject({ status: REALTIME_STATUS.OPEN, closedSince: null });
    expect(statuses).toEqual([REALTIME_STATUS.CONNECTING, REALTIME_STATUS.OPEN]);
    client.stop();
  });

  it("manda ping a cada 5 minutos e não repassa o pong às telas", async () => {
    const { client } = buildClient();
    const events = [];
    client.subscribeEvents((event) => events.push(event));
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    await jest.advanceTimersByTimeAsync(PING_INTERVAL_MS - 1);
    expect(lastSocket().sent).toEqual([]);

    await jest.advanceTimersByTimeAsync(1);
    expect(lastSocket().sent).toEqual([{ action: "ping" }]);
    lastSocket().receive({ type: "pong" });

    await jest.advanceTimersByTimeAsync(PING_INTERVAL_MS);
    expect(lastSocket().sent).toEqual([{ action: "ping" }, { action: "ping" }]);
    expect(events).toEqual([]);
    expect(PING_INTERVAL_MS).toBe(5 * 60 * 1000);
    client.stop();
  });

  it("entrega message.created às telas", async () => {
    const { client } = buildClient();
    const events = [];
    client.subscribeEvents((event) => events.push(event));
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    const event = {
      type: "message.created",
      eventId: "00000000-0000-4000-8000-000000000001",
      occurredAt: "2026-12-04T12:00:00Z",
      data: { message: { id: "msg-1", conversationId: "conv-1", seq: 1 } },
    };
    lastSocket().receive(event);

    expect(events).toEqual([event]);
    client.stop();
  });

  it("stop fecha a conexão e não reconecta", async () => {
    const { client, deps } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    client.stop();
    await jest.advanceTimersByTimeAsync(60 * 1000);

    expect(lastSocket().closedByClient).toBe(1000);
    expect(deps.requestTicket).toHaveBeenCalledTimes(1);
  });
});

describe("queda e reconexão", () => {
  it("reconecta com espera crescente (1, 2, 4, 8, 16, até 30 segundos) depois da queda", async () => {
    const { client, deps } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    lastSocket().drop();
    expect(client.getSnapshot()).toMatchObject({
      status: REALTIME_STATUS.OFFLINE,
      closedSince: Date.now(),
    });

    const waits = [];
    for (let attempt = 0; attempt < 7; attempt += 1) {
      const calls = deps.requestTicket.mock.calls.length;
      let waited = 0;
      while (deps.requestTicket.mock.calls.length === calls) {
        await jest.advanceTimersByTimeAsync(500);
        waited += 500;
      }
      waits.push(waited);
      // O servidor recusa a abertura (*handshake* com 401).
      lastSocket().refuse();
    }

    expect(waits).toEqual([1000, 2000, 4000, 8000, 16000, 30000, 30000]);

    // Depois de abrir, a espera volta ao começo.
    await jest.advanceTimersByTimeAsync(30000);
    lastSocket().open();
    lastSocket().drop();
    const calls = deps.requestTicket.mock.calls.length;
    await jest.advanceTimersByTimeAsync(999);
    expect(deps.requestTicket).toHaveBeenCalledTimes(calls);
    await jest.advanceTimersByTimeAsync(1);
    expect(deps.requestTicket).toHaveBeenCalledTimes(calls + 1);
    client.stop();
  });

  it("falha no pedido do ticket também espera e tenta de novo", async () => {
    const requestTicket = jest
      .fn()
      .mockRejectedValueOnce(Object.assign(new Error("sem rede"), { status: 0, code: "NETWORK_ERROR" }))
      .mockResolvedValueOnce(ticketFor(2));
    const { client } = buildClient({ requestTicket });

    client.start(CONTEXT);
    await settle();
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OFFLINE);

    await jest.advanceTimersByTimeAsync(1000);
    expect(requestTicket).toHaveBeenCalledTimes(2);
    lastSocket().open();
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OPEN);
    client.stop();
  });

  it("quando a rede volta, reconecta na hora, sem esperar a espera crescente", async () => {
    const { client, deps, setNetwork } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    setNetwork(false);
    lastSocket().drop();
    expect(client.getSnapshot().isNetworkConnected).toBe(false);

    setNetwork(true);
    await settle();

    expect(deps.requestTicket).toHaveBeenCalledTimes(2);
    expect(client.getSnapshot().isNetworkConnected).toBe(true);
    client.stop();
  });

  it("avisa as telas para recuperar o que perderam ao reabrir e ao voltar ao primeiro plano", async () => {
    const { client, setAppState } = buildClient();
    const resyncs = jest.fn();
    client.subscribeResync(resyncs);
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    // A primeira abertura não tem o que recuperar: as telas acabaram de carregar.
    expect(resyncs).not.toHaveBeenCalled();

    lastSocket().drop();
    await jest.advanceTimersByTimeAsync(1000);
    lastSocket().open();
    expect(resyncs).toHaveBeenCalledTimes(1);

    // `inactive` (iOS) não fecha a conexão; a volta ao primeiro plano recupera.
    setAppState("inactive");
    setAppState("active");
    expect(resyncs).toHaveBeenCalledTimes(2);

    // SPEC-027: no segundo plano a conexão fecha; ao voltar, reabre e recupera.
    setAppState("background");
    setAppState("active");
    await settle();
    lastSocket().open();
    expect(resyncs).toHaveBeenCalledTimes(3);
    client.stop();
  });
});

describe("prazo da conexão (ADR-043, itens 3 e 4)", () => {
  let accessToken;
  let renewals;
  let ticketCalls;

  function serveTickets({ ttlMs = 15 * 60 * 1000 } = {}) {
    global.fetch = jest.fn(async (_url, init) => {
      const token = init.headers.Authorization;
      ticketCalls.push(token);
      const expired = token === "Bearer access-1" && renewals.mock.calls.length === 0 && ticketCalls.length > 1;
      const body = expired
        ? { success: false, error: { code: "AUTH_TOKEN_EXPIRED", message: "Token vencido." } }
        : { success: true, data: ticketFor(ticketCalls.length, { ttlMs }) };

      return {
        ok: !expired,
        status: expired ? 401 : 201,
        text: async () => JSON.stringify(body),
      };
    });
  }

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    accessToken = "access-1";
    ticketCalls = [];
    getAccessToken.mockImplementation(async () => accessToken);
    renewals = jest.fn(async () => {
      accessToken = "access-2";
      return true;
    });
    setAuthenticationRecoveryHandler(renewals);
  });

  afterEach(() => {
    setAuthenticationRecoveryHandler(null);
  });

  function buildWithApi() {
    return buildClient({ requestTicket: (context) => chat.createRealtimeTicket(context) });
  }

  it("com interação recente, o ticket recebe 401, o token é renovado e a conexão reabre", async () => {
    serveTickets();
    const { client } = buildWithApi();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    // Nenhuma renovação antes do `exp`, mesmo com os `ping`.
    await jest.advanceTimersByTimeAsync(15 * 60 * 1000 - 1);
    expect(renewals).not.toHaveBeenCalled();
    expect(lastSocket().sent.length).toBeGreaterThan(0);

    lastSocket().closeWith("expired");
    await settle();

    expect(renewals).toHaveBeenCalledTimes(1);
    expect(ticketCalls).toEqual(["Bearer access-1", "Bearer access-1", "Bearer access-2"]);
    expect(FakeSocket.instances).toHaveLength(2);
    expect(lastSocket().url).toContain("ticket=t3");

    lastSocket().open();
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OPEN);
    client.stop();
  });

  it("ticket pedido com o token perto do exp gera conexão curta, tratada pelo mesmo fluxo", async () => {
    serveTickets({ ttlMs: 5000 });
    const { client } = buildWithApi();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    await jest.advanceTimersByTimeAsync(5000);
    lastSocket().closeWith("expired");
    await settle();

    expect(renewals).toHaveBeenCalledTimes(1);
    expect(FakeSocket.instances).toHaveLength(2);
    client.stop();
  });

  it("sem o aviso do servidor, o aparelho fecha a conexão vencida e segue o mesmo fluxo", async () => {
    serveTickets();
    const { client } = buildWithApi();
    client.start(CONTEXT);
    await settle();
    const first = lastSocket();
    first.open();

    await jest.advanceTimersByTimeAsync(15 * 60 * 1000 + 30 * 1000);

    expect(first.closedByClient).toBe(1000);
    expect(renewals).toHaveBeenCalledTimes(1);
    expect(FakeSocket.instances).toHaveLength(2);
    client.stop();
  });
});

describe("regra de interação (ADR-043, item 4)", () => {
  it("sem interação dentro da janela, a conexão vence sem reconectar; reconecta na próxima interação", async () => {
    const { client, deps, goIdle, interact } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    goIdle();
    lastSocket().receive({
      type: "message.created",
      eventId: "00000000-0000-4000-8000-000000000001",
      occurredAt: "2026-12-04T12:00:00Z",
      data: { message: { id: "msg-1", conversationId: "conv-1", seq: 1 } },
    });
    lastSocket().closeWith("expired");
    await jest.advanceTimersByTimeAsync(10 * 60 * 1000);

    // Nenhuma chamada REST: nem ticket novo, nem por causa do evento recebido.
    expect(deps.requestTicket).toHaveBeenCalledTimes(1);
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OFFLINE);

    interact();
    await settle();

    expect(deps.requestTicket).toHaveBeenCalledTimes(2);
    lastSocket().open();
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OPEN);
    client.stop();
  });

  it("sem interação, a queda também espera a próxima interação para reconectar", async () => {
    const { client, deps, goIdle, interact } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    goIdle();
    lastSocket().drop();
    await jest.advanceTimersByTimeAsync(5 * 60 * 1000);
    expect(deps.requestTicket).toHaveBeenCalledTimes(1);

    interact();
    await settle();
    expect(deps.requestTicket).toHaveBeenCalledTimes(2);
    client.stop();
  });

  it("com userInactivated, não reconecta, nem com interação", async () => {
    const { client, deps, interact, setNetwork, setAppState } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    lastSocket().closeWith("userInactivated");
    interact();
    setNetwork(true);
    setAppState("active");
    await jest.advanceTimersByTimeAsync(5 * 60 * 1000);

    expect(deps.requestTicket).toHaveBeenCalledTimes(1);
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OFFLINE);
    client.stop();
  });
});

// SPEC-034 (T014): `conversation.pinnedMessagesUpdated` entregue a quem assinou
// as fixadas da conversa.
describe("fixadas da conversa (SPEC-034)", () => {
  const pinnedEvent = (conversationId, pinnedMessages) => ({
    type: "conversation.pinnedMessagesUpdated",
    eventId: "00000000-0000-4000-8000-000000000034",
    occurredAt: "2026-12-14T12:00:00Z",
    data: { conversationId, pinnedMessages },
  });
  const pinned = {
    message: { id: "msg-1", conversationId: "conv-1", seq: 1 },
    duration: "always",
    pinnedAt: "2026-12-14T12:00:00Z",
  };

  it("entrega a lista só a quem assinou aquela conversa, e para depois de cancelar", async () => {
    const { client } = buildClient();
    const fromConv1 = [];
    const fromConv2 = [];
    const unsubscribe = client.subscribePinnedMessages("conv-1", (items) => fromConv1.push(items));
    client.subscribePinnedMessages("conv-2", (items) => fromConv2.push(items));
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    lastSocket().receive(pinnedEvent("conv-1", [pinned]));
    lastSocket().receive(pinnedEvent("conv-1", []));
    expect(fromConv1).toEqual([[pinned], []]);
    expect(fromConv2).toEqual([]);

    unsubscribe();
    lastSocket().receive(pinnedEvent("conv-1", [pinned]));
    expect(fromConv1).toHaveLength(2);
    client.stop();
  });

  it("ignora outros eventos e o evento sem a lista, e segue entregando o evento às telas", async () => {
    const { client } = buildClient();
    const lists = [];
    const events = [];
    client.subscribePinnedMessages("conv-1", (items) => lists.push(items));
    client.subscribeEvents((event) => events.push(event.type));
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    lastSocket().receive({
      type: "message.created",
      eventId: "00000000-0000-4000-8000-000000000001",
      occurredAt: "2026-12-14T12:00:00Z",
      data: { message: { id: "msg-2", conversationId: "conv-1", seq: 2 } },
    });
    lastSocket().receive({ ...pinnedEvent("conv-1", null) });

    expect(lists).toEqual([]);
    expect(events).toEqual(["message.created", "conversation.pinnedMessagesUpdated"]);
    client.stop();
  });
});

describe("presença (SPEC-027, T018 e T031)", () => {
  const presenceUpdated = (presences) => ({
    type: "presence.updated",
    eventId: "00000000-0000-4000-8000-000000000027",
    occurredAt: new Date().toISOString(),
    data: { presences },
  });
  const subscriptions = (socket) => socket.sent.filter((message) => message.action === "presence.subscribe");

  it("guarda a assinatura, manda com a conexão aberta e de novo a cada abertura", async () => {
    const { client } = buildClient();
    client.subscribePresence(["u-2", "u-3", "u-2", ""]);
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    expect(subscriptions(lastSocket())).toEqual([{ action: "presence.subscribe", userIds: ["u-2", "u-3"] }]);

    client.subscribePresence(["u-4"]);
    client.subscribePresence(["u-4"]);
    expect(subscriptions(lastSocket())).toHaveLength(2);

    lastSocket().drop();
    await jest.advanceTimersByTimeAsync(1000);
    lastSocket().open();
    expect(subscriptions(lastSocket())).toEqual([{ action: "presence.subscribe", userIds: ["u-4"] }]);
    client.stop();
  });

  it("manda no máximo 100 colegas e a lista vazia cancela", async () => {
    const { client } = buildClient();
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    client.subscribePresence(Array.from({ length: 120 }, (_, index) => `u-${index}`));
    client.subscribePresence([]);
    const [first, second] = subscriptions(lastSocket());
    expect(first.userIds).toHaveLength(100);
    expect(second).toEqual({ action: "presence.subscribe", userIds: [] });
    client.stop();
  });

  it("entrega presence.updated a quem ouve a presença", async () => {
    const { client } = buildClient();
    const received = [];
    client.subscribePresenceUpdated((presences) => received.push(presences));
    client.start(CONTEXT);
    await settle();
    lastSocket().open();

    lastSocket().receive(presenceUpdated([{ userId: "u-2", status: "online" }]));
    lastSocket().receive({ type: "message.created", data: {} });

    expect(received).toEqual([[{ userId: "u-2", status: "online" }]]);
    client.stop();
  });

  it("no segundo plano fecha a conexão sem reconectar nem avisar; ao voltar, reconecta", async () => {
    const { client, deps, setAppState, setNetwork } = buildClient();
    client.subscribePresence(["u-2"]);
    client.start(CONTEXT);
    await settle();
    const first = lastSocket();
    first.open();

    setAppState("background");
    expect(first.closedByClient).toBe(1000);
    expect(client.getSnapshot()).toMatchObject({ status: REALTIME_STATUS.OFFLINE, isOffline: false });

    // Nem a espera, nem a rede de volta, nem o aviso de sem conexão.
    setNetwork(false);
    setNetwork(true);
    await jest.advanceTimersByTimeAsync(60 * 1000);
    expect(deps.requestTicket).toHaveBeenCalledTimes(1);
    expect(FakeSocket.instances).toHaveLength(1);
    expect(client.getSnapshot().isOffline).toBe(false);

    setAppState("active");
    await settle();
    lastSocket().open();
    expect(deps.requestTicket).toHaveBeenCalledTimes(2);
    expect(subscriptions(lastSocket())).toEqual([{ action: "presence.subscribe", userIds: ["u-2"] }]);
    client.stop();
  });

  it("o ticket que chega já no segundo plano não abre a conexão", async () => {
    const { client, setAppState } = buildClient();
    client.start(CONTEXT);
    setAppState("background");
    await settle();

    expect(FakeSocket.instances).toHaveLength(0);
    expect(client.getSnapshot().status).toBe(REALTIME_STATUS.OFFLINE);
    client.stop();
  });
});
