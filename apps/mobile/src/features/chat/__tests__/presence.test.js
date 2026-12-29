// Presença dos colegas no aplicativo (SPEC-027; T019, T032, T033, T035 a T037
// e T043), sobre o mock de cliente do Chat e o mock da conexão em tempo real
// (ADR-021; T017).
//
// - Armazenamento e gancho: só a tela que assinou por último cancela a
//   assinatura; `hidden` e a conexão fora de `open` dão "sem indicador".
// - Conversa 1 pra 1: "Online" e "Ausente" no cabeçalho, com a troca sem
//   atualizar a tela (cenários 1.1 a 1.3; CHAT 27.01 e 27.02); colega
//   inativado sem indicador (cenário 1.5; CHAT 27.06); sem conexão, "Sem
//   internet" sem indicador (CHAT 27.07).
// - Busca de colegas: presença em cada resultado e, com pessoa de perfil
//   restrito na página, nenhum indicador nela e o aviso (CHAT 27.03).
// - Detalhe do grupo: presença por participante, inclusive "Você" (cenário
//   2.1; CHAT 27.04). Detalhe do canal: nenhum indicador, o texto do frame e
//   nenhuma assinatura (cenário 2.2; FR-005b; CHAT 27.05).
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
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { act, create } = require("react-test-renderer");
const { StyleSheet, Text } = require("react-native");
const InlineAlert = require("@/components/ui/InlineAlert").default;
const ColleagueRow = require("@/features/chat/components/ColleagueRow").default;
const ConversationHeader = require("@/features/chat/components/ConversationHeader").default;
const ParticipantRow = require("@/features/chat/components/ParticipantRow").default;
const PresenceIndicator = require("@/features/chat/components/PresenceIndicator").default;
const { AvatarPresenceDot } = require("@/features/chat/components/PresenceIndicator");
const { createPresenceStore, presenceStore } = require("@/features/chat/presence-store");
const usePresence = require("@/features/chat/usePresence").default;
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { REALTIME_STATUS, realtimeClient } = require("@/services/chat/realtime/realtime-client");
const realtimeMock = require("@/services/chat/realtime/realtime-client.mock");
const { markUserInteraction, resetUserActivity } = require("@/services/chat/realtime/user-activity");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;
const DetailsScreen = require("../../../app/chat/[id]/details").default;
const { CHANNEL_PRESENCE_CAPTION } = require("../../../app/chat/[id]/details");
const NewConversationScreen = require("../../../app/chat/new").default;
const { RESTRICTED_PRESENCE_NOTICE } = require("@/features/chat/components/ColleagueList");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ id: ADMIN_ACCOUNT.id, roles: [...ADMIN_ACCOUNT.roles] });
// Carlos Menezes: colaborador sem a permissão de ver perfis restritos.
const CARLOS = Object.freeze({ id: "user-2", roles: ["employee"] });
// Camila Barbosa (`user-11`): perfil restrito nas fixtures do Chat (SPEC-023).
const CAMILA_ID = "user-11";

let renderers = [];

async function settle() {
  for (let round = 0; round < 4; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

async function render(user, Screen, params = {}) {
  mockSession.user = user;
  Object.assign(mockParams, { id: undefined }, params);
  realtimeClient.start({ roles: user.roles, userId: user.id });
  let renderer;
  await act(async () => {
    renderer = create(React.createElement(Screen));
  });
  renderers.push(renderer);
  await settle();

  return renderer;
}

const textsOf = (renderer) => renderer.root.findAllByType(Text).map((node) => node.props.children);
const headerOf = (renderer) => renderer.root.findByType(ConversationHeader);
const avatarDotsOf = (renderer) =>
  renderer.root.findAllByType(AvatarPresenceDot).filter((dot) => dot.props.presence);

// A bolinha na foto (CHAT 27.03 e 27.04): 12, com a borda branca de 2.
const DOT = { width: 12, height: 12, borderWidth: 2, borderColor: "#FFFFFF" };
const PHOTO_DOT = {
  online: { ...DOT, backgroundColor: "#43B75D" },
  away: { ...DOT, backgroundColor: "#9EA2AE" },
};
const photoDotsOf = (root) =>
  root
    .findAll(
      (node) =>
        typeof node.type === "string" && String(node.props.testID).startsWith("presenca-avatar-"),
    )
    .map((node) => {
      const { width, height, borderWidth, borderColor, backgroundColor } = StyleSheet.flatten(
        node.props.style,
      );
      return { width, height, borderWidth, borderColor, backgroundColor };
    });

beforeEach(() => {
  resetChatMock();
  resetUserActivity();
  markUserInteraction();
});

afterEach(() => {
  jest.restoreAllMocks();
  for (const renderer of renderers) act(() => renderer.unmount());
  renderers = [];
  realtimeClient.stop();
});

describe("armazenamento da presença (T019)", () => {
  function fakeClient() {
    const statusListeners = new Set();
    const presenceListeners = new Set();
    const client = {
      status: REALTIME_STATUS.OPEN,
      subscribePresence: jest.fn(),
      getSnapshot: () => ({ status: client.status }),
      subscribeStatus: (listener) => statusListeners.add(listener),
      subscribePresenceUpdated: (listener) => presenceListeners.add(listener),
      push: (presences) => presenceListeners.forEach((listener) => listener(presences)),
      setStatus(status) {
        client.status = status;
        statusListeners.forEach((listener) => listener());
      },
    };
    return client;
  }

  it("guarda o último estado e limpa quando a conexão sai de open", () => {
    const client = fakeClient();
    const store = createPresenceStore(client);
    client.push([
      { userId: "u-1", status: "online" },
      { userId: "u-2", status: "hidden" },
    ]);
    expect(store.getSnapshot()).toMatchObject({ open: true });
    expect(store.getSnapshot().statuses.get("u-1")).toBe("online");

    client.setStatus(REALTIME_STATUS.OFFLINE);
    expect(store.getSnapshot()).toMatchObject({ open: false });
    expect(store.getSnapshot().statuses.size).toBe(0);
  });

  it("só a tela que assinou por último cancela a assinatura", () => {
    const client = fakeClient();
    const store = createPresenceStore(client);
    const first = Symbol("a");
    const second = Symbol("b");

    store.claim(first, ["u-1"]);
    store.claim(second, ["u-2"]);
    store.release(first);
    expect(client.subscribePresence).toHaveBeenLastCalledWith(["u-2"]);

    store.release(second);
    expect(client.subscribePresence).toHaveBeenLastCalledWith([]);
  });
});

describe("conversa 1 pra 1 (T032)", () => {
  it("colega conectado aparece online e troca para ausente sem atualizar a tela", async () => {
    const screen = await render(ADMIN, ConversationScreen, { id: IDS.direct });

    // Cenário 1.1 (CHAT 27.01): Carlos está online no mock.
    expect(headerOf(screen).props.presence).toBe("online");
    expect(textsOf(screen)).toContain("Online");
    expect(avatarDotsOf(screen)).toHaveLength(1);

    // Cenários 1.2 e 1.3 (CHAT 27.02): ficou ausente.
    act(() => realtimeMock.setMockPresence(CARLOS.id, "away"));
    await settle();
    expect(headerOf(screen).props.presence).toBe("away");
    expect(textsOf(screen)).toContain("Ausente");

    act(() => realtimeMock.setMockPresence(CARLOS.id, "online"));
    await settle();
    expect(headerOf(screen).props.presence).toBe("online");
  });

  it("colega inativado fica sem indicador (cenário 1.5; CHAT 27.06)", async () => {
    const screen = await render(ADMIN, ConversationScreen, { id: IDS.directInactive });

    expect(headerOf(screen).props.presence).toBeNull();
    expect(avatarDotsOf(screen)).toHaveLength(0);
    expect(textsOf(screen)).toContain("Colaborador inativado");
    expect(textsOf(screen)).not.toContain("Online");
    expect(textsOf(screen)).not.toContain("Ausente");
  });

  it("sem conexão, a presença some e volta com a conexão (CHAT 27.07)", async () => {
    const screen = await render(ADMIN, ConversationScreen, { id: IDS.direct });
    expect(headerOf(screen).props.presence).toBe("online");

    // A queda tira a conexão de `open`: sem indicador até reabrir. O texto
    // "Sem internet" do cabeçalho é o da SPEC-024 (offline-and-retry.test.js).
    act(() => realtimeMock.simulateMockRealtimeDrop());
    await settle();
    expect(realtimeClient.getSnapshot().status).not.toBe(REALTIME_STATUS.OPEN);
    expect(headerOf(screen).props.presence).toBeNull();
    expect(avatarDotsOf(screen)).toHaveLength(0);
    expect(textsOf(screen)).not.toContain("Online");

    // Reconecta depois da espera (até 1 segundo) e assina de novo.
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 1100));
    });
    await settle();
    expect(headerOf(screen).props.presence).toBe("online");
  });
});

describe("sem visto por último (T025; cenário 1.4, FR-002)", () => {
  const LAST_SEEN = /visto|última vez|ultima vez|há \d+ min|online há/i;
  const allTexts = (renderer) => textsOf(renderer).flat(Infinity).filter((text) => typeof text === "string");

  it("nenhuma tela de presença mostra a hora em que o colega esteve online", async () => {
    const screens = [
      await render(ADMIN, ConversationScreen, { id: IDS.direct }),
      await render(ADMIN, NewConversationScreen),
      await render(ADMIN, DetailsScreen, { id: IDS.group }),
    ];
    act(() => realtimeMock.setMockPresence(CARLOS.id, "away"));
    await settle();

    for (const screen of screens) {
      expect(allTexts(screen).filter((text) => LAST_SEEN.test(text))).toEqual([]);
    }
  });
});

describe("busca de colegas (T033 e T043; CHAT 27.03)", () => {
  it("mostra a presença em cada resultado", async () => {
    const screen = await render(ADMIN, NewConversationScreen);
    const rows = screen.root.findAllByType(ColleagueRow);
    const carlos = rows.find((row) => row.props.profile.id === CARLOS.id);

    expect(carlos.props.presence).toBe("online");
    expect(rows.some((row) => row.props.presence === "away")).toBe(true);
    expect(screen.root.findAllByType(PresenceIndicator).length).toBeGreaterThan(0);
  });

  it("a foto tem a bolinha verde ou cinza de cada estado (AJUSTE-033)", async () => {
    const screen = await render(ADMIN, NewConversationScreen);
    const rows = screen.root.findAllByType(ColleagueRow);

    for (const presence of ["online", "away"]) {
      const row = rows.find((candidate) => candidate.props.presence === presence);
      expect(photoDotsOf(row)).toEqual([PHOTO_DOT[presence]]);
    }
  });

  it("sem presença, com aviso, etiqueta ou caixa de escolha, a foto não tem bolinha", () => {
    const profile = { id: "user-3", name: "Fernanda Rocha" };
    const cases = [
      { presence: null },
      { presence: "online", note: "Já participa do grupo" },
      { presence: "online", tag: "Contato pela liderança" },
      { presence: "online", selected: false },
    ];
    for (const props of cases) {
      let tree;
      act(() => {
        tree = create(React.createElement(ColleagueRow, { profile, ...props }));
      });
      renderers.push(tree);
      expect(photoDotsOf(tree.root)).toEqual([]);
    }
  });

  it("perfil restrito sem a permissão: sem indicador e com o aviso", async () => {
    const screen = await render(CARLOS, NewConversationScreen);
    const rows = screen.root.findAllByType(ColleagueRow);
    const camila = rows.find((row) => row.props.profile.id === CAMILA_ID);

    expect(camila).toBeDefined();
    expect(camila.props.presence).toBeNull();
    expect(camila.findAllByType(PresenceIndicator).filter((node) => node.props.presence)).toHaveLength(0);
    const notices = screen.root.findAllByType(InlineAlert).map((alert) => alert.props.description);
    expect(notices).toContain(RESTRICTED_PRESENCE_NOTICE);
  });

  it("com a permissão, o perfil restrito aparece com presença e sem o aviso", async () => {
    const screen = await render(ADMIN, NewConversationScreen);
    const camila = screen.root
      .findAllByType(ColleagueRow)
      .find((row) => row.props.profile.id === CAMILA_ID);

    expect(["online", "away"]).toContain(camila?.props.presence);
    const notices = screen.root.findAllByType(InlineAlert).map((alert) => alert.props.description);
    expect(notices).not.toContain(RESTRICTED_PRESENCE_NOTICE);
  });
});

describe("lista de conversas (AJUSTE-009)", () => {
  it("os mesmos colegas em outra ordem não refazem a assinatura", () => {
    const claim = jest.spyOn(presenceStore, "claim");
    const Probe = ({ ids }) => {
      usePresence(ids);
      return null;
    };
    let tree;
    act(() => {
      tree = create(React.createElement(Probe, { ids: ["u-2", "u-1"] }));
    });
    act(() => tree.update(React.createElement(Probe, { ids: ["u-1", "u-2"] })));
    expect(claim).toHaveBeenCalledTimes(1);

    act(() => tree.update(React.createElement(Probe, { ids: ["u-1", "u-3"] })));
    expect(claim).toHaveBeenCalledTimes(2);
    act(() => tree.unmount());
  });
});

describe("detalhe do grupo e do canal (T035 a T037)", () => {
  it("no grupo, cada participante mostra online ou ausente, inclusive Você (cenário 2.1)", async () => {
    const screen = await render(ADMIN, DetailsScreen, { id: IDS.group });
    const rows = screen.root.findAllByType(ParticipantRow);

    expect(rows.length).toBeGreaterThan(1);
    for (const row of rows) expect(["online", "away"]).toContain(row.props.presence);
    // Quem vê está conectado: aparece online.
    const viewer = rows.find((row) => row.props.participant.profile.id === ADMIN.id);
    expect(viewer.props.presence).toBe("online");
    // CHAT 27.04 (AJUSTE-033): a bolinha na foto acompanha o texto.
    for (const row of rows) expect(photoDotsOf(row)).toEqual([PHOTO_DOT[row.props.presence]]);
    expect(textsOf(screen)).not.toContain(CHANNEL_PRESENCE_CAPTION);
    // DEC-097 (T038): o resumo do grupo não leva a contagem "· N online".
    const summary = textsOf(screen).flat(Infinity).filter((text) => typeof text === "string");
    expect(summary.filter((text) => /\d+\s*online/i.test(text))).toEqual([]);
  });

  it("no canal, nenhum indicador, o texto do frame e nenhuma assinatura (cenário 2.2)", async () => {
    const subscribe = jest.spyOn(realtimeClient, "subscribePresence");
    const screen = await render(ADMIN, DetailsScreen, { id: IDS.manualChannel });
    const rows = screen.root.findAllByType(ParticipantRow);

    expect(rows.length).toBeGreaterThan(0);
    for (const row of rows) expect(row.props.presence).toBeNull();
    expect(photoDotsOf(screen.root)).toEqual([]);
    expect(textsOf(screen)).toContain(CHANNEL_PRESENCE_CAPTION);
    expect(subscribe.mock.calls.filter(([ids]) => ids.length > 0)).toHaveLength(0);
  });

  it("no canal automático, também o texto do frame, sem assinatura", async () => {
    const subscribe = jest.spyOn(realtimeClient, "subscribePresence");
    const screen = await render(ADMIN, DetailsScreen, { id: IDS.general });

    expect(textsOf(screen)).toContain(CHANNEL_PRESENCE_CAPTION);
    expect(subscribe.mock.calls.filter(([ids]) => ids.length > 0)).toHaveLength(0);
  });
});
