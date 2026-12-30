// O silêncio na conversa aberta com o React Compiler, como no celular (AJUSTE-041). O
// compilador guarda a conta do silêncio: sem compilar aqui, a faixa que não some no fim do
// prazo não aparece.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.setTimeout(20000);

let mockCompiled;
const mockSession = { user: null };
const mockParams = {};

jest.mock("@/features/chat/useConversationMute", () => ({
  __esModule: true,
  default: (...args) => mockCompiled.exports.default(...args),
}));
jest.mock("expo-router", () => ({
  router: { push: jest.fn(), replace: jest.fn(), back: jest.fn(), setParams: jest.fn(), canGoBack: () => false },
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
  useLocalSearchParams: () => mockParams,
}));
jest.mock("@/hooks/useHardwareBack", () => () => {});
jest.mock("@/hooks/useAuth", () => () => ({
  user: mockSession.user,
  session: { sessionInactivityTimeout: 1800 },
}));
jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));
jest.mock("react-native-safe-area-context", () => ({
  ...jest.requireActual("react-native-safe-area-context"),
  useSafeAreaInsets: () => ({ top: 0, right: 0, bottom: 0, left: 0 }),
}));
jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({ isConnected: true, isInternetReachable: true })),
  addNetworkStateListener: jest.fn(() => ({ remove: jest.fn() })),
}));

const React = require("react");
const { AppState } = require("react-native");
const { act, create } = require("react-test-renderer");
const loadCompiled = require("@/__fixtures__/load-compiled");
const MutedBanner = require("@/features/chat/components/MutedBanner").default;
const chatService = require("@/services/chat/chat-service");
const { resetChatMock } = require("@/services/chat/chat-service.mock");
const { MUTE_DURATION } = require("@/services/chat/chat-types");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");
const ConversationScreen = require("../../../app/chat/[id]/index").default;

const VIEWER = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const SECOND = 1000;
const MINUTE = 60 * SECOND;

let tree;
let appStateListeners;

// Fora do teste: a frio, compilar passa do limite dele.
beforeAll(() => {
  mockCompiled = loadCompiled("features/chat/useConversationMute.js");
}, 120000);

beforeEach(() => {
  jest.useFakeTimers({ doNotFake: ["nextTick", "setImmediate", "queueMicrotask"] });
  resetChatMock();
  mockSession.user = { id: VIEWER.id, roles: [...VIEWER.roles] };
  mockParams.id = IDS.group;
  appStateListeners = new Set();
  jest.spyOn(AppState, "addEventListener").mockImplementation((_event, listener) => {
    appStateListeners.add(listener);
    return { remove: () => appStateListeners.delete(listener) };
  });
});

afterEach(() => {
  act(() => tree?.unmount());
  jest.restoreAllMocks();
  jest.useRealTimers();
});

const pass = (ms) => act(async () => jest.advanceTimersByTimeAsync(ms));

/** Silencia por 8 horas e abre a conversa quando falta `left` para o fim do prazo. */
async function openMuted(left) {
  const { until } = await chatService.muteConversation(
    IDS.group,
    { duration: MUTE_DURATION.EIGHT_HOURS },
    { userId: VIEWER.id, roles: VIEWER.roles },
  );
  jest.setSystemTime(Date.parse(until) - left);
  await act(async () => {
    tree = create(React.createElement(ConversationScreen));
  });
  await pass(0);
}

/** O que mostra o silêncio na tela: a faixa e o sino ao lado do nome. */
const signs = () => ({
  banner: tree.root.findAllByType(MutedBanner).length > 0,
  bell: tree.root.findAllByProps({ accessibilityLabel: "Silenciada" }).length > 0,
});
const MUTED = { banner: true, bell: true };
const NOT_MUTED = { banner: false, bell: false };

async function press(props) {
  await act(async () => {
    tree.root.findAllByProps(props).find((node) => typeof node.props.onPress === "function").props.onPress();
  });
  await pass(0);
}

describe("silêncio na conversa aberta com o React Compiler (AJUSTE-041)", () => {
  // Sem isto, os outros passariam mesmo com o compilador desligado.
  it("compila o gancho com o React Compiler", () => {
    expect(mockCompiled.code).toContain("react/compiler-runtime");
  });

  it("no fim do prazo, a faixa e o sino somem, e silenciar de novo funciona", async () => {
    await openMuted(10 * MINUTE);
    await pass(10 * MINUTE - SECOND);
    expect(signs()).toEqual(MUTED);
    await pass(SECOND);
    expect(signs()).toEqual(NOT_MUTED);

    await press({ accessibilityLabel: "Mais opções" });
    await press({ accessibilityLabel: "Silenciar conversa", accessibilityRole: "menuitem" });
    await press({ accessibilityLabel: "Silenciar" });
    expect(signs()).toEqual(MUTED);
  });

  it("se o celular dormiu, a volta ao aplicativo confere o prazo", async () => {
    await openMuted(30 * MINUTE);

    // No Android, a hora anda com o celular dormindo, e os temporizadores, não.
    jest.setSystemTime(Date.now() + 20 * MINUTE);
    await act(async () => {
      for (const listener of appStateListeners) listener("active");
    });
    expect(signs()).toEqual(MUTED);

    await pass(10 * MINUTE);
    expect(signs()).toEqual(NOT_MUTED);
  });
});
