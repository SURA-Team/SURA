jest.mock("expo-router", () => ({ router: { replace: jest.fn() } }));
jest.mock("@/services/auth/auth-service", () => ({ login: jest.fn() }));
jest.mock("@/services/storage/token-storage", () => ({
  clearSession: jest.fn(),
  restoreSession: jest.fn(),
  saveSession: jest.fn(),
}));
jest.mock("@/services/storage/install-marker", () => ({
  ensureFreshInstallState: jest.fn(async () => {}),
}));
jest.mock("@/services/auth/session-resume", () => {
  const actual = jest.requireActual("@/services/auth/session-resume");
  return { ...actual, attemptSessionResume: jest.fn() };
});
// A etapa do primeiro acesso tem testes próprios; aqui o acesso já está liberado.
jest.mock("@/services/auth/access-stage", () => {
  const actual = jest.requireActual("@/services/auth/access-stage");
  return { ...actual, resolveAccessStage: jest.fn(async () => actual.ACCESS_STAGE.READY) };
});
jest.mock("@/services/auth/session-logout", () => ({
  revokeServerSession: jest.fn(async () => {}),
}));
jest.mock("@/services/http/client", () => ({
  ...jest.requireActual("@/services/http/client"),
  setAuthenticationRecoveryHandler: jest.fn(() => () => {}),
  setSessionEndedHandler: jest.fn(() => () => {}),
}));
jest.mock("@/features/auth/components/AuthFlow", () => "AuthFlow");
jest.mock("@/features/landing/components/BrandHeader", () => "BrandHeader");
jest.mock("@/features/landing/components/HeroContent", () => "HeroContent");
jest.mock("@/components/layout/ScreenBackground", () => "ScreenBackground");
jest.mock("@/components/ui/AppModal", () => "AppModal");
jest.mock("@/components/layout/AppHeader", () => "AppHeader");

const React = require("react");
const { ScrollView, StyleSheet } = require("react-native");
const { act, create } = require("react-test-renderer");
const { router } = require("expo-router");
const LandingScreen = require("@/app/index").default;
const HomeScreen = require("@/app/home").default;
const AuthProvider = require("@/providers/AuthProvider").default;
const { AuthContext } = require("@/providers/AuthProvider");
const { rememberedTask, rememberTask } = require("@/features/tasks/task-cache");
const { login } = require("@/services/auth/auth-service");
const {
  attemptSessionResume,
  RESUME_MESSAGES,
  RESUME_OUTCOMES,
} = require("@/services/auth/session-resume");
const { ACCESS_STAGE, resolveAccessStage } = require("@/services/auth/access-stage");
const { ensureFreshInstallState } = require("@/services/storage/install-marker");
const {
  setAuthenticationRecoveryHandler,
  setSessionEndedHandler,
} = require("@/services/http/client");
const { revokeServerSession } = require("@/services/auth/session-logout");
const { ApiRequestError } = require("@/services/http/errors");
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
  await act(async () => {
    renderer.root.findByType("HeroContent").props.onContinue();
  });
}

function SessionState() {
  const auth = React.useContext(AuthContext);
  return React.createElement("SessionState", auth);
}

beforeEach(() => {
  jest.clearAllMocks();
  restoreSession.mockResolvedValue(null);
  login.mockResolvedValue(SESSION);
  saveSession.mockResolvedValue(undefined);
  clearSession.mockResolvedValue(undefined);
  attemptSessionResume.mockResolvedValue({
    outcome: RESUME_OUTCOMES.LOGIN_REQUIRED,
  });
});

afterEach(() => {
  act(() => renderer?.unmount());
});

describe("login e home integrada", () => {
  it("abre na landing com o login fechado; Continuar abre o login", async () => {
    await render(LandingScreen);
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(false);

    await act(async () => {
      renderer.root.findByType("HeroContent").props.onContinue();
    });
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(true);
    expect(renderer.root.findByType("AuthFlow").props.notice).toBeUndefined();
    expect(router.replace).not.toHaveBeenCalled();
  });

  // AJUSTE-032: o painel do login para logo abaixo da marca, seja qual for a altura dela.
  it("troca o fundo com o login e passa ao painel a altura medida da marca", async () => {
    await render(LandingScreen);
    expect(renderer.root.findByType("ScreenBackground").props.hasPanel).toBe(false);
    expect(renderer.root.findByType("AuthFlow").props.brandHeight).toBe(49);

    await act(async () => {
      renderer.root.findByType("BrandHeader").props.onLayout({ nativeEvent: { layout: { height: 98 } } });
      renderer.root.findByType("HeroContent").props.onContinue();
    });
    expect(renderer.root.findByType("ScreenBackground").props.hasPanel).toBe(true);
    expect(renderer.root.findByType("AuthFlow").props.brandHeight).toBe(98);

    await act(async () => renderer.root.findByType("AuthFlow").props.onClose());
    expect(renderer.root.findByType("ScreenBackground").props.hasPanel).toBe(false);
  });

  it("com a letra grande, o texto da Entrada fica todo atrás do painel, sem sobrar abaixo da marca", async () => {
    await render(LandingScreen);

    // O painel começa a 36 da marca: o texto nunca pode começar antes disso.
    const content = renderer.root.findByType("HeroContent").parent;
    expect(StyleSheet.flatten(content.props.style)).toMatchObject({
      justifyContent: "space-between",
      gap: 36,
    });
  });

  it("ao abrir o login, a Entrada volta ao topo e para de rolar", async () => {
    const scrollTo = jest.spyOn(ScrollView.prototype, "scrollTo").mockImplementation(() => {});
    await render(LandingScreen);
    expect(scrollTo).not.toHaveBeenCalled();
    expect(renderer.root.findByType(ScrollView).props.scrollEnabled).toBe(true);

    await act(async () => {
      renderer.root.findByType("HeroContent").props.onContinue();
    });
    expect(scrollTo).toHaveBeenCalledWith(expect.objectContaining({ y: 0 }));
    expect(renderer.root.findByType(ScrollView).props.scrollEnabled).toBe(false);
    scrollTo.mockRestore();
  });

  it("mantém a landing durante a retomada e abre o login com a orientação se ela falhar", async () => {
    restoreSession.mockResolvedValue(SESSION);
    const resume = deferred();
    attemptSessionResume.mockReturnValue(resume.promise);
    await render(LandingScreen);
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(false);

    await act(async () => {
      resume.resolve({ outcome: RESUME_OUTCOMES.LOGIN_REQUIRED });
    });
    const authFlow = renderer.root.findByType("AuthFlow");
    expect(authFlow.props.visible).toBe(true);
    expect(authFlow.props.notice).toBe(RESUME_MESSAGES.LOGIN_REQUIRED);
  });

  it("sem sessão salva, não tenta retomar o acesso", async () => {
    await render(SessionState);

    expect(attemptSessionResume).not.toHaveBeenCalled();
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(false);
  });

  it("com sessão salva, retoma o acesso pelo desbloqueio e abre a home (ADR-005)", async () => {
    restoreSession.mockResolvedValue(SESSION);
    attemptSessionResume.mockResolvedValue({
      outcome: RESUME_OUTCOMES.RESUMED,
      session: SESSION,
    });
    await render(SessionState);

    expect(attemptSessionResume).toHaveBeenCalledTimes(1);
    expect(attemptSessionResume.mock.calls[0][0]).toMatchObject({ requireUnlock: true });
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(true);
    expect(router.replace).toHaveBeenCalledWith("/home");
  });

  it("na retomada com o autocadastro pendente, volta ao autocadastro (FEAT-USER-013)", async () => {
    restoreSession.mockResolvedValue(SESSION);
    resolveAccessStage.mockResolvedValueOnce(ACCESS_STAGE.REGISTRATION);
    attemptSessionResume.mockResolvedValue({
      outcome: RESUME_OUTCOMES.RESUMED,
      session: SESSION,
    });
    await render(SessionState);

    const state = renderer.root.findByType("SessionState").props;
    expect(state.isAuthenticated).toBe(true);
    expect(state.accessStage).toBe(ACCESS_STAGE.REGISTRATION);
    expect(router.replace).toHaveBeenCalledWith("/first-access/registration");
  });

  it("na retomada de sessão restrita, apaga e revoga os tokens e pede o login (FEAT-AUTH-009)", async () => {
    const restricted = { ...SESSION, refreshToken: "restrito", passwordChangeRequired: true };
    restoreSession.mockResolvedValue(restricted);
    attemptSessionResume.mockResolvedValue({ outcome: RESUME_OUTCOMES.RESUMED, session: restricted });
    await render(SessionState);

    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(false);
    expect(clearSession).toHaveBeenCalled();
    expect(revokeServerSession).toHaveBeenCalledWith({
      accessToken: restricted.accessToken,
      refreshToken: "restrito",
    });
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("HTTP 401 durante a troca da senha temporária segue com o token renovado (RN-AUTH-38)", async () => {
    const restricted = { ...SESSION, passwordChangeRequired: true };
    login.mockResolvedValue(restricted);
    resolveAccessStage.mockResolvedValueOnce(ACCESS_STAGE.PASSWORD_CHANGE);
    await render(SessionState);
    await act(async () => {
      await renderer.root.findByType("SessionState").props.signIn({
        email: "convidado@sura.test",
        password: "Convite@2026",
      });
    });

    const renewed = { ...restricted, accessToken: "renovado" };
    attemptSessionResume.mockResolvedValue({ outcome: RESUME_OUTCOMES.RESUMED, session: renewed });
    const recover = setAuthenticationRecoveryHandler.mock.calls.at(-1)[0];
    let recovered;
    await act(async () => {
      recovered = await recover();
    });

    const state = renderer.root.findByType("SessionState").props;
    expect(recovered).toBe(true);
    expect(state.isAuthenticated).toBe(true);
    expect(state.session.accessToken).toBe("renovado");
    expect(state.accessStage).toBe(ACCESS_STAGE.PASSWORD_CHANGE);
    expect(revokeServerSession).not.toHaveBeenCalled();
  });

  it("se a verificação da reinstalação falhar, não retoma a sessão guardada", async () => {
    ensureFreshInstallState.mockRejectedValueOnce(new Error("Falha de I/O"));
    restoreSession.mockResolvedValue(SESSION);
    await render(SessionState);

    const state = renderer.root.findByType("SessionState").props;
    expect(restoreSession).not.toHaveBeenCalled();
    expect(attemptSessionResume).not.toHaveBeenCalled();
    expect(state.isRestoringSession).toBe(false);
    expect(state.isAuthenticated).toBe(false);
  });

  it("espera a abertura terminar antes de pedir o desbloqueio", async () => {
    restoreSession.mockResolvedValue(SESSION);
    await act(async () => {
      renderer = create(
        React.createElement(
          AuthProvider,
          { isReadyToResume: false },
          React.createElement(SessionState),
        ),
      );
    });
    expect(attemptSessionResume).not.toHaveBeenCalled();

    await act(async () => {
      renderer.update(
        React.createElement(
          AuthProvider,
          { isReadyToResume: true },
          React.createElement(SessionState),
        ),
      );
    });
    expect(attemptSessionResume).toHaveBeenCalledTimes(1);
  });

  it("retomada que não pode ser concluída abre o login com a orientação neutra", async () => {
    restoreSession.mockResolvedValue(SESSION);
    await render(SessionState);

    const state = renderer.root.findByType("SessionState").props;
    expect(state.isAuthenticated).toBe(false);
    expect(state.resumeStatus).toBeNull();
    expect(state.loginNotice?.message).toBe(RESUME_MESSAGES.LOGIN_REQUIRED);
    expect(router.replace).not.toHaveBeenCalled();
  });

  it("sem conexão antes da renovação, espera Tentar novamente e recomeça pelo desbloqueio", async () => {
    restoreSession.mockResolvedValue(SESSION);
    attemptSessionResume
      .mockResolvedValueOnce({ outcome: RESUME_OUTCOMES.OFFLINE })
      .mockResolvedValueOnce({ outcome: RESUME_OUTCOMES.RESUMED, session: SESSION });
    await render(SessionState);

    expect(renderer.root.findByType("SessionState").props.resumeStatus).toBe("offline");
    expect(attemptSessionResume).toHaveBeenCalledTimes(1);

    await act(async () => {
      renderer.root.findByType("SessionState").props.onResumeAction();
    });
    expect(attemptSessionResume).toHaveBeenCalledTimes(2);
    expect(attemptSessionResume.mock.calls[1][0]).toMatchObject({ requireUnlock: true });
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(true);
  });

  it("conexão perdida durante a renovação só vai ao login por Ir para o login", async () => {
    restoreSession.mockResolvedValue(SESSION);
    attemptSessionResume.mockResolvedValue({ outcome: RESUME_OUTCOMES.CONNECTION_LOST });
    await render(SessionState);

    expect(renderer.root.findByType("SessionState").props.resumeStatus).toBe("connection-lost");

    await act(async () => {
      renderer.root.findByType("SessionState").props.onResumeAction();
    });
    const state = renderer.root.findByType("SessionState").props;
    expect(attemptSessionResume).toHaveBeenCalledTimes(1);
    expect(state.resumeStatus).toBeNull();
    expect(state.loginNotice?.message).toBe(RESUME_MESSAGES.LOGIN_REQUIRED);
  });

  it("bloqueia tentativas inválidas e entra depois de autenticar", async () => {
    await render(SessionState);
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(false);

    login.mockRejectedValueOnce(new Error("Credenciais inválidas"));
    await act(async () => {
      await expect(renderer.root.findByType("SessionState").props.signIn(CREDENTIALS)).rejects.toThrow("Credenciais inválidas");
    });
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(false);

    await act(async () => {
      await renderer.root.findByType("SessionState").props.signIn(CREDENTIALS);
    });
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(true);

    await act(async () => {
      await renderer.root.findByType("SessionState").props.signOut();
    });
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(false);
  });

  it("Sair apaga a sessão do aparelho e encerra a do servidor com os tokens guardados", async () => {
    await render(SessionState);
    login.mockResolvedValueOnce({
      ...SESSION,
      accessToken: "access-guardado",
      refreshToken: "refresh-guardado",
    });
    await act(async () => {
      await renderer.root.findByType("SessionState").props.signIn(CREDENTIALS);
    });

    await act(async () => {
      await renderer.root.findByType("SessionState").props.signOut();
    });

    expect(clearSession).toHaveBeenCalled();
    expect(renderer.root.findByType("SessionState").props.isAuthenticated).toBe(false);
    expect(revokeServerSession).toHaveBeenCalledWith({
      accessToken: "access-guardado",
      refreshToken: "refresh-guardado",
    });
    expect(clearSession.mock.invocationCallOrder[0]).toBeLessThan(
      revokeServerSession.mock.invocationCallOrder[0],
    );
  });

  it("Sair descarta os últimos dados das tarefas (SPEC-037, TAR 37.06)", async () => {
    await render(SessionState);
    login.mockResolvedValueOnce(SESSION);
    await act(async () => {
      await renderer.root.findByType("SessionState").props.signIn(CREDENTIALS);
    });
    rememberTask("user-1", { id: "tarefa-1", title: "Repor o frigobar" });
    expect(rememberedTask("user-1", "tarefa-1")).not.toBeNull();

    await act(async () => {
      await renderer.root.findByType("SessionState").props.signOut();
    });

    expect(rememberedTask("user-1", "tarefa-1")).toBeNull();
  });

  it("logout durante a renovação silenciosa não autentica o usuário de novo", async () => {
    await render(SessionState);
    await act(async () => {
      await renderer.root.findByType("SessionState").props.signIn(CREDENTIALS);
    });
    const renewal = deferred();
    attemptSessionResume.mockReturnValue(renewal.promise);
    const recoverAuthentication = setAuthenticationRecoveryHandler.mock.calls.at(-1)[0];

    let recovery;
    await act(async () => {
      recovery = recoverAuthentication();
    });
    await act(async () => {
      await renderer.root.findByType("SessionState").props.signOut();
    });
    const clearsAfterSignOut = clearSession.mock.calls.length;
    await act(async () => {
      renewal.resolve({
        outcome: RESUME_OUTCOMES.RESUMED,
        session: { ...SESSION, accessToken: "renovado" },
      });
    });

    await expect(recovery).resolves.toBe(false);
    const state = renderer.root.findByType("SessionState").props;
    expect(state.isAuthenticated).toBe(false);
    expect(state.loginNotice).toBeNull();
    // A renovação pode ter gravado tokens depois do logout: limpa de novo.
    expect(clearSession.mock.calls.length).toBe(clearsAfterSignOut + 1);
  });

  it("401 na chamada repetida encerra a sessão e abre o login com a orientação neutra", async () => {
    await render(SessionState);
    await act(async () => {
      await renderer.root.findByType("SessionState").props.signIn(CREDENTIALS);
    });
    const endSession = setSessionEndedHandler.mock.calls.at(-1)[0];

    await act(async () => {
      await endSession();
    });

    const state = renderer.root.findByType("SessionState").props;
    expect(clearSession).toHaveBeenCalled();
    expect(state.isAuthenticated).toBe(false);
    expect(state.loginNotice?.message).toBe(RESUME_MESSAGES.LOGIN_REQUIRED);
  });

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
    expect(renderer.root.findByType("AppModal").props).toMatchObject({
      iconName: "error-bold",
      visible: true,
    });
    // 403 é a conta sem acesso: reage como a senha errada, para não se revelar.
    expect(result.fieldErrors).toEqual(
      status === 500
        ? null
        : { email: "Confira seu e-mail.", password: "Confira sua senha." },
    );
  });

  // AJUSTE-012: cada causa tem o seu aviso, e só a falta de resposta fala em conexão.
  it.each([
    [
      "credencial errada",
      { status: 401, code: "AUTH_LOGIN_FAILED" },
      "Não foi possível entrar",
      "Confira seu e-mail e sua senha.",
    ],
    [
      "sem internet",
      { status: 0, code: "NETWORK_ERROR" },
      "Não foi possível conectar",
      "Verifique sua internet e tente novamente.",
    ],
    [
      "servidor fora do ar",
      { status: 503, code: "SERVICE_UNAVAILABLE" },
      "Não foi possível entrar agora",
      "Tente novamente em alguns instantes.",
    ],
    [
      "limite de tentativas",
      { status: 429, code: "AUTH_RATE_LIMIT_EXCEEDED" },
      "Muitas tentativas",
      "Aguarde alguns minutos e tente novamente.",
    ],
  ])("mostra no pop-up o aviso de %s", async (_cause, failure, title, description) => {
    login.mockRejectedValue(new ApiRequestError("Texto do servidor.", failure));
    await openLogin();
    await act(async () => {
      await renderer.root.findByType("AuthFlow").props.onLogin(CREDENTIALS);
    });

    expect(renderer.root.findByType("AppModal").props).toMatchObject({
      visible: true,
      title,
      description,
    });
  });

  it("não abre a home se a sessão não puder ser salva", async () => {
    saveSession.mockRejectedValue(new Error("Armazenamento indisponível"));
    await openLogin();
    await act(async () => {
      await renderer.root.findByType("AuthFlow").props.onLogin(CREDENTIALS);
    });

    expect(router.replace).not.toHaveBeenCalled();
    expect(renderer.root.findByType("AuthFlow").props.visible).toBe(true);
    expect(renderer.root.findByType("AppModal").props).toMatchObject({
      iconName: "error-bold",
      visible: true,
    });
  });

  it("entrega o usuário autenticado ao cabeçalho da home e aguarda a limpeza da sessão ao sair", async () => {
    restoreSession.mockResolvedValue(SESSION);
    attemptSessionResume.mockResolvedValue({
      outcome: RESUME_OUTCOMES.RESUMED,
      session: SESSION,
    });
    const clearing = deferred();
    clearSession.mockReturnValue(clearing.promise);
    await render(HomeScreen);
    router.replace.mockClear();
    expect(renderer.root.findByType("AppHeader").props.user).toEqual(SESSION.user);

    let logout;
    act(() => { logout = renderer.root.findByType("AppHeader").props.onLogout(); });
    expect(clearSession).toHaveBeenCalledTimes(1);
    expect(router.replace).not.toHaveBeenCalled();

    await act(async () => {
      clearing.resolve();
      await logout;
    });
    expect(router.replace).toHaveBeenCalledWith("/");
    expect(renderer.root.findByType("AppHeader").props.user).toBeNull();
  });
});
