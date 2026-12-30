// O aviso do acesso de emergência com o React Compiler, como no celular (AJUSTE-041). O
// compilador guarda a conta da situação: sem compilar aqui, o tempo parado não aparece.
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

jest.setTimeout(20000);

const mockAuth = { user: null };
const mockParams = {};

jest.mock("expo-router", () => ({
  router: { back: jest.fn(), canGoBack: () => true, push: jest.fn(), replace: jest.fn() },
  useFocusEffect: (effect) => require("react").useEffect(effect, [effect]),
  useLocalSearchParams: () => mockParams,
}));
jest.mock("@/hooks/useAuth", () => () => mockAuth);

const React = require("react");
const { Text } = require("react-native");
const { act, create } = require("react-test-renderer");
const loadCompiled = require("@/__fixtures__/load-compiled");
const foldersMock = require("@/services/files/folders-service.mock");
const { MOCK_FOLDER_IDS, MOCK_FOLDER_USERS } = require("@/services/mocks/fixtures/folders-fixtures");
const { ROLES } = require("@/services/permissions/roles");

const ADMIN = { roles: [ROLES.ADMIN], userId: MOCK_FOLDER_USERS.ADMIN };
const SECOND = 1000;
const MINUTE = 60 * SECOND;

let compiled;
let renderer;

// Fora do teste: a frio, compilar e carregar a tela passa do limite dele.
beforeAll(() => {
  compiled = loadCompiled("app/files/folders/[id]/emergency-detail.jsx");
}, 120000);

beforeEach(() => jest.useFakeTimers());

afterEach(() => {
  act(() => renderer?.unmount());
  jest.useRealTimers();
});

const pass = (ms) => act(async () => jest.advanceTimersByTime(ms));

function status() {
  const texts = renderer.root.findAllByType(Text).map((node) => String(node.props.children));
  return texts.find((text) => /^(Aberto · |Encerrado$)/.test(text));
}

/**
 * O administrador abre o acesso, e o responsável pela pasta abre o aviso 10 segundos depois:
 * assim, uma leitura da hora só a cada 30 segundos passaria do prazo e falharia aqui.
 */
async function openNotice() {
  const access = await foldersMock.openFolderEmergencyAccess(
    MOCK_FOLDER_IDS.CONTRACTS,
    { reason: "Arquivo corrompido" },
    ADMIN,
  );
  mockAuth.user = { id: MOCK_FOLDER_USERS.FINANCE_MANAGER, roles: [ROLES.MANAGER] };
  Object.assign(mockParams, { id: MOCK_FOLDER_IDS.CONTRACTS, emergencyAccessId: access.id });
  jest.advanceTimersByTime(10 * SECOND);
  await act(async () => {
    renderer = create(React.createElement(compiled.exports.default));
  });

  return Date.parse(access.expiresAt);
}

describe("aviso do acesso de emergência com o React Compiler (AJUSTE-041)", () => {
  // Sem isto, o outro teste passaria mesmo com o compilador desligado.
  it("compila a tela com o React Compiler", () => {
    expect(compiled.code).toContain("react/compiler-runtime");
  });

  it("com a tela aberta, os minutos diminuem e, no fim do prazo, o acesso vira \"Encerrado\"", async () => {
    const end = await openNotice();
    expect(status()).toBe("Aberto · faltam 60 min");

    await pass(2 * MINUTE);
    expect(status()).toBe("Aberto · faltam 58 min");

    await pass(end - Date.now() - SECOND);
    expect(status()).toBe("Aberto · faltam 1 min");
    await pass(2 * SECOND);
    expect(status()).toBe("Encerrado");
  });
});
