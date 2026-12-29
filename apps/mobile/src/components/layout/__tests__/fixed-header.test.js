/* global __dirname */
// Cabeçalho fixo depois do login (AJUSTE-037), com o roteador de verdade e todas as rotas de
// `src/app`: a raiz e os layouts são os do app, e só as telas ficam vazias. Um módulo novo
// fora do cabeçalho, ou com um cabeçalho próprio, faz este teste falhar.
require("expo-router/build/testing-library/mocks");

let mockAuth;
const mockAuthListeners = new Set();
let mockHeaderCount = 0;

jest.mock("expo-font", () => ({ useFonts: () => [true, null] }));
jest.mock("expo-splash-screen", () => ({
  preventAutoHideAsync: jest.fn(),
  hideAsync: jest.fn(async () => {}),
}));
jest.mock("expo-status-bar", () => ({ StatusBar: () => null }));
jest.mock("@/hooks/useAuth", () => () =>
  require("react").useSyncExternalStore(
    (listener) => {
      mockAuthListeners.add(listener);
      return () => mockAuthListeners.delete(listener);
    },
    () => mockAuth,
  ),
);
jest.mock("@/providers/AuthProvider", () => ({ children }) => children);
jest.mock("@/providers/NotificationsProvider", () => ({ children }) => children);
jest.mock("@/components/ui/AppOpening", () => () => null);
jest.mock("@/features/auth/components/SessionResumeOverlay", () => () => null);
jest.mock("@/features/chat/components/ChatInAppNotice", () => () => null);
jest.mock("@/features/chat/useRealtimeConnection", () => () => {});
jest.mock("@/features/first-access/components/RejectedPhotoNoticeHost", () => () => null);
jest.mock("@/features/notifications/useNotificationResponseRouting", () => () => {});
jest.mock("@/features/tasks/components/TaskNoticeHost", () => () => null);
// Cada cabeçalho montado recebe um número: o mesmo número é o mesmo cabeçalho.
jest.mock("@/components/layout/AppHeader", () => function AppHeader() {
  const React = require("react");
  const [number] = React.useState(() => {
    mockHeaderCount += 1;
    return mockHeaderCount;
  });
  return React.createElement("AppHeader", { number });
});

const fs = require("fs");
const path = require("path");
const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const { ExpoRoot } = require("expo-router/build/ExpoRoot");
const {
  getRouteInfoFromState,
} = require("expo-router/build/global-state/getRouteInfoFromState");
const { navigationRef } = require("expo-router/build/global-state/navigationRef");
const { inMemoryContext } = require("expo-router/build/testing-library/context-stubs");
const { ACCESS_STAGE } = require("@/services/auth/access-stage");

const APP_FOLDER = path.resolve(__dirname, "../../../app");
const EMPTY_SCREEN = () => null;

function routesIn(folder, prefix = "") {
  return fs.readdirSync(folder, { withFileTypes: true }).flatMap((entry) => {
    const name = prefix + entry.name.replace(/\.jsx$/, "");
    const file = path.join(folder, entry.name);
    if (entry.isDirectory()) return routesIn(file, `${name}/`);
    return [[name, entry.name === "_layout.jsx" ? require(file).default : EMPTY_SCREEN]];
  });
}

const ROUTES = Object.fromEntries(routesIn(APP_FOLDER));
const MODULES = [...new Set(Object.keys(ROUTES).map((name) => name.split("/")[0]))].filter(
  (name) => !["_layout", "index", "first-access"].includes(name),
);

const SIGNED_OUT = { isAuthenticated: false, accessStage: ACCESS_STAGE.READY, user: null };
const SIGNED_IN = {
  isAuthenticated: true,
  accessStage: ACCESS_STAGE.READY,
  user: { id: "user-1" },
};
const FIRST_ACCESS = { ...SIGNED_IN, accessStage: ACCESS_STAGE.PASSWORD_CHANGE };

let renderer;

/** O número de cada cabeçalho na tela. */
const headers = () => renderer.root.findAllByType("AppHeader").map((node) => node.props.number);
const pathname = () => getRouteInfoFromState(navigationRef.getRootState()).pathname;

async function openApp(auth) {
  mockAuth = auth;
  await act(async () => {
    renderer = create(
      React.createElement(ExpoRoot, { context: inMemoryContext(ROUTES), location: "/" }),
    );
  });
}

async function changeAuth(auth) {
  await act(async () => {
    mockAuth = auth;
    for (const listener of mockAuthListeners) listener();
  });
}

async function go(move, expectedPathname) {
  await act(async () => move());
  expect(pathname()).toBe(expectedPathname);
}

beforeEach(() => {
  mockHeaderCount = 0;
});

afterEach(() => {
  act(() => renderer.unmount());
});

it("é o mesmo cabeçalho em todos os módulos, abertos pelo menu", async () => {
  await openApp(SIGNED_IN);
  expect(pathname()).toBe("/home");
  expect(headers()).toEqual([1]);

  expect(MODULES).toEqual(expect.arrayContaining(["home", "chat", "tasks", "notifications"]));
  for (const name of MODULES) {
    await go(() => router.replace(`/${name}`), `/${name}`);
    expect([name, headers()]).toEqual([name, [1]]);
  }
});

it("continua o mesmo ao abrir uma tela por cima de outro módulo e ao voltar", async () => {
  await openApp(SIGNED_IN);
  await go(() => router.replace("/properties"), "/properties");

  // O sino e o aviso de tarefa abrem por cima; dentro do módulo, a tela também.
  for (const path of ["/notifications", "/tasks/task-1", "/chat/conversation-1", "/chat/new"]) {
    await go(() => router.push(path), path);
    expect(headers()).toEqual([1]);
  }
  await go(() => router.back(), "/chat/conversation-1");
  await go(() => router.back(), "/tasks/task-1");
  await go(() => router.back(), "/notifications");
  await go(() => router.back(), "/properties");
  expect(headers()).toEqual([1]);
});

it("fica fora das telas, e nenhum módulo entra deslizando", async () => {
  await openApp(SIGNED_IN);
  for (const name of MODULES) await act(async () => router.push(`/${name}`));

  const isScreen = (node) => node.type === "RNSScreen";
  for (let node = renderer.root.findByType("AppHeader"); node; node = node.parent) {
    expect(isScreen(node)).toBe(false);
  }

  // As telas da raiz são as que não estão dentro de outra.
  const insideScreen = (node) => {
    for (let parent = node.parent; parent; parent = parent.parent) {
      if (isScreen(parent)) return true;
    }
    return false;
  };
  const rootScreens = renderer.root.findAll((node) => isScreen(node) && !insideScreen(node));
  expect(rootScreens.length).toBeGreaterThanOrEqual(MODULES.length);
  for (const screen of rootScreens) expect(screen.props.stackAnimation).toBe("none");
});

it("aparece com o login e some ao sair; a entrada e o primeiro acesso não o têm", async () => {
  await openApp(SIGNED_OUT);
  expect(pathname()).toBe("/");
  expect(headers()).toEqual([]);

  await changeAuth(FIRST_ACCESS);
  await go(() => router.replace("/first-access/password"), "/first-access/password");
  expect(headers()).toEqual([]);

  await changeAuth(SIGNED_IN);
  await go(() => router.replace("/home"), "/home");
  expect(headers()).toEqual([1]);

  await changeAuth(SIGNED_OUT);
  expect(pathname()).toBe("/");
  expect(headers()).toEqual([]);
});
