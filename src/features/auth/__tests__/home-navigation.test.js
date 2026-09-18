jest.mock("expo-router", () => ({ router: { replace: jest.fn() } }));
jest.mock("@/services/auth/auth-service", () => ({ login: jest.fn() }));
jest.mock("@/services/storage/token-storage", () => ({
  clearSession: jest.fn(),
  restoreSession: jest.fn(),
  saveSession: jest.fn(),
}));
jest.mock("@/features/auth/components/AuthFlow", () => "AuthFlow");
jest.mock("@/features/landing/components/BrandHeader", () => "BrandHeader");
jest.mock("@/features/landing/components/HeroContent", () => "HeroContent");
jest.mock("@/components/layout/ScreenBackground", () => "ScreenBackground");
jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("@/components/DashboardScreen", () => "DashboardScreen");

const React = require("react");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const LandingScreen = require("@/app/index").default;
const HomeScreen = require("@/app/home").default;
const AuthProvider = require("@/providers/AuthProvider").default;
const { login } = require("@/services/auth/auth-service");
const {
  clearSession,
  restoreSession,
  saveSession,
} = require("@/services/storage/token-storage");

const SESSION = {
  accessToken: "test-access-token",
  user: { id: "test-user", email: "admin@sura.test", roles: ["admin"] },
};
const CREDENTIALS = { email: "admin@sura.test", password: "123456" };
let renderer;

function deferred() {
  let resolve;
  const promise = new Promise((done) => { resolve = done; });
  return { promise, resolve };
}

async function render(Screen) {
  await act(async () => {
    renderer = create(
      React.createElement(AuthProvider, null, React.createElement(Screen)),
    );
  });
}

async function openLogin() {
  await render(LandingScreen);
  act(() => renderer.root.findByType("HeroContent").props.onContinue());
}

beforeEach(() => {
  jest.clearAllMocks();
  restoreSession.mockResolvedValue(null);
  login.mockResolvedValue(SESSION);
  saveSession.mockResolvedValue(undefined);
  clearSession.mockResolvedValue(undefined);
});

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("login e home integrada", () => {
  it("abre a home somente depois de autenticar e persistir a sessão", async () => {
    const authentication = deferred();
    const persistence = deferred();
    login.mockReturnValue(authentication.promise);
    saveSession.mockReturnValue(persistence.promise);
    await openLogin();

    let submission;
    act(() => {
      submission = renderer.root.findByType("AuthFlow").props.onLogin(CREDENTIALS);
    });
    expect(login).toHaveBeenCalledWith(CREDENTIALS);
    expect(router.replace).not.toHaveBeenCalled();
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(true);

    await act(async () => { authentication.resolve(SESSION); });
    expect(saveSession).toHaveBeenCalledWith(SESSION);
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () => {
      persistence.resolve();
      await submission;
    });
    expect(router.replace).toHaveBeenCalledWith("/home");
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(false);
  });

  it.each([401, 403, 500])("mantém o login aberto quando a autenticação falha (%s)", async (status) => {
    login.mockRejectedValue(Object.assign(new Error("Falha de login"), { status }));
    await openLogin();

    let result;
    await act(async () => {
      result = await renderer.root.findByType("AuthFlow").props.onLogin(CREDENTIALS);
    });

    expect(router.replace).not.toHaveBeenCalled();
    expect(saveSession).not.toHaveBeenCalled();
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(true);
    expect(renderer.root.findByType("AppModal").props.visible).toBe(true);
    if (status === 401) {
      expect(result.fieldErrors).toEqual({
        email: "Confira seu e-mail.",
        password: "Confira sua senha.",
      });
    }
  });

  it("não abre a home se a sessão não puder ser salva", async () => {
    saveSession.mockRejectedValue(new Error("Armazenamento indisponível"));
    await openLogin();
    await act(async () => {
      await renderer.root.findByType("AuthFlow").props.onLogin(CREDENTIALS);
    });

    expect(router.replace).not.toHaveBeenCalled();
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(true);
    expect(renderer.root.findByType("AppModal").props.visible).toBe(true);
  });

  it("entrega o usuário autenticado ao painel e aguarda a limpeza da sessão ao sair", async () => {
    restoreSession.mockResolvedValue(SESSION);
    const clearing = deferred();
    clearSession.mockReturnValue(clearing.promise);
    await render(HomeScreen);
    expect(renderer.root.findByType("DashboardScreen").props.user).toEqual(SESSION.user);

    let logout;
    act(() => { logout = renderer.root.findByType("DashboardScreen").props.onExit(); });
    expect(clearSession).toHaveBeenCalledTimes(1);
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () => {
      clearing.resolve();
      await logout;
    });
    expect(router.replace).toHaveBeenCalledWith("/");
    expect(renderer.root.findByType("DashboardScreen").props.user).toBeNull();
  });
});
