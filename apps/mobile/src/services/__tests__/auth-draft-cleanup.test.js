// SPEC-014, cenário 2.4 (FR-016; T13 e D5): o fim da sessão apaga os
// rascunhos dos formulários; a troca de usuário apaga os do usuário anterior.
jest.mock("expo-secure-store", () =>
  require("../../features/drafts/__fixtures__/draft-test-env").secureStoreMock,
);
jest.mock("expo-file-system", () =>
  require("../../features/drafts/__fixtures__/draft-test-env").fileSystemMock,
);
jest.mock("expo-crypto", () =>
  require("../../features/drafts/__fixtures__/draft-test-env").cryptoMock,
);
jest.mock("expo-router", () => ({ router: { replace: jest.fn() } }));
jest.mock("@/services/auth/auth-service", () => ({ login: jest.fn() }));
jest.mock("@/services/storage/token-storage", () => ({
  clearSession: jest.fn(async () => {}),
  restoreSession: jest.fn(async () => null),
  saveSession: jest.fn(async () => {}),
}));
jest.mock("@/services/storage/install-marker", () => ({
  ensureFreshInstallState: jest.fn(async () => {}),
}));
jest.mock("@/services/auth/session-resume", () => {
  const actual = jest.requireActual("@/services/auth/session-resume");
  return { ...actual, attemptSessionResume: jest.fn() };
});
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

const React = require("react");
const { act, create } = require("react-test-renderer");
const env = require("../../features/drafts/__fixtures__/draft-test-env");
const AuthProvider = require("@/providers/AuthProvider").default;
const { AuthContext } = require("@/providers/AuthProvider");
const { login } = require("@/services/auth/auth-service");
const { restoreSession } = require("@/services/storage/token-storage");
const { attemptSessionResume, RESUME_OUTCOMES } = require("@/services/auth/session-resume");
const searchOrigin = require("@/features/chat/search-origin");
const { setSessionEndedHandler } = require("@/services/http/client");

const FORM_TYPES = ["property", "sector", "jobTitle", "fileUpload", "invitation"];

function session(userId, extra = {}) {
  return { accessToken: "a", refreshToken: "r", user: { id: userId }, ...extra };
}

// Rascunhos dos cinco tipos para cada usuário, com uma cópia de arquivo cada.
function seedDrafts(userIds) {
  userIds.forEach((userId) =>
    FORM_TYPES.forEach((formType) => {
      const localUri = `file:///cache/sura-drafts/${userId}/${formType}/c.pdf`;
      env.files.set(localUri, "bytes");
      env.writeStoredDraft({
        formType,
        userId,
        updatedAt: Date.now(),
        label: null,
        values: { name: "x" },
        attachments: [{ field: "f", localUri, fileName: "c.pdf", contentType: "application/pdf", sizeBytes: 1 }],
      });
    }),
  );
}

function draftsOf(userId) {
  return FORM_TYPES.filter((formType) => env.storedDraft(userId, formType));
}

function copiesOf(userId) {
  return [...env.files.keys()].filter((uri) => uri.includes(`/sura-drafts/${userId}/`));
}

async function mountProvider() {
  const context = { current: null };
  function Probe() {
    context.current = React.useContext(AuthContext);
    return null;
  }
  let renderer;
  await act(async () => {
    renderer = create(React.createElement(AuthProvider, null, React.createElement(Probe)));
  });
  await env.flush();
  return { context, renderer };
}

let mountedRenderer;

beforeEach(() => {
  env.resetDraftEnv();
  jest.clearAllMocks();
  restoreSession.mockResolvedValue(null);
});

afterEach(async () => {
  if (mountedRenderer) await act(async () => mountedRenderer.unmount());
  mountedRenderer = null;
});

async function signedIn(userId = "u-1") {
  const mounted = await mountProvider();
  mountedRenderer = mounted.renderer;
  login.mockResolvedValueOnce(session(userId));
  await act(async () => {
    await mounted.context.current.signIn({ email: "a@b.c", password: "x" });
  });
  return mounted;
}

describe("fim da sessão apaga os rascunhos", () => {
  it("cenário 2.4: signOut apaga os rascunhos dos cinco tipos e as cópias", async () => {
    const { context } = await signedIn("u-1");
    seedDrafts(["u-1"]);

    await act(async () => context.current.signOut());

    expect(draftsOf("u-1")).toEqual([]);
    expect(copiesOf("u-1")).toEqual([]);
    expect(env.secureValues.get("sura.drafts.index")).toBe("[]");
  });

  it("HTTP 401 depois da renovação (setSessionEndedHandler) apaga tudo", async () => {
    await signedIn("u-1");
    seedDrafts(["u-1"]);
    const handler = setSessionEndedHandler.mock.calls.at(-1)[0];

    await act(async () => handler());

    expect(draftsOf("u-1")).toEqual([]);
    expect(copiesOf("u-1")).toEqual([]);
  });

  it("renovação recusada pelo servidor na retomada (sessionEnded) apaga tudo", async () => {
    seedDrafts(["u-1"]);
    restoreSession.mockResolvedValue(session("u-1"));
    attemptSessionResume.mockResolvedValueOnce({
      outcome: RESUME_OUTCOMES.LOGIN_REQUIRED,
      sessionEnded: true,
    });

    mountedRenderer = (await mountProvider()).renderer;

    expect(draftsOf("u-1")).toEqual([]);
    expect(copiesOf("u-1")).toEqual([]);
  });

  it("sessão restrita descartada sem a senha temporária apaga tudo", async () => {
    seedDrafts(["u-1"]);
    restoreSession.mockResolvedValue(session("u-1"));
    attemptSessionResume.mockResolvedValueOnce({
      outcome: RESUME_OUTCOMES.RESUMED,
      session: session("u-1", { passwordChangeRequired: true }),
    });

    mountedRenderer = (await mountProvider()).renderer;

    expect(draftsOf("u-1")).toEqual([]);
  });
});

describe("fim da sessão esquece a busca de mensagens (AJUSTE-038)", () => {
  // No navegador, outra pessoa pode entrar na mesma aba e voltar até a busca.
  it.each([
    ["signOut", ({ context }) => context.current.signOut()],
    ["HTTP 401 depois da renovação", () => setSessionEndedHandler.mock.calls.at(-1)[0]()],
  ])("%s: some o texto e o nome da conversa", async (_, end) => {
    const mounted = await signedIn("u-1");
    searchOrigin.setSearchText("Marina");
    searchOrigin.setSearchOrigin({ id: "c-1", title: "Marina Souza" });

    await act(async () => end(mounted));

    expect(searchOrigin.searchTextFromList()).toBe("");
    expect(searchOrigin.searchOriginOf("c-1")).toBeNull();
  });
});

describe("o que não apaga (D5)", () => {
  it("desbloqueio cancelado: a retomada pede login sem sessionEnded, e os rascunhos ficam", async () => {
    seedDrafts(["u-1"]);
    restoreSession.mockResolvedValue(session("u-1"));
    attemptSessionResume.mockResolvedValueOnce({ outcome: RESUME_OUTCOMES.LOGIN_REQUIRED });

    mountedRenderer = (await mountProvider()).renderer;

    expect(draftsOf("u-1")).toEqual(FORM_TYPES);
  });

  it("sem conexão e falha de rede na renovação: os rascunhos ficam", async () => {
    seedDrafts(["u-1"]);
    restoreSession.mockResolvedValue(session("u-1"));
    attemptSessionResume
      .mockResolvedValueOnce({ outcome: RESUME_OUTCOMES.OFFLINE })
      .mockResolvedValueOnce({ outcome: RESUME_OUTCOMES.CONNECTION_LOST });

    const { context, renderer } = await mountProvider();
    mountedRenderer = renderer;
    await act(async () => context.current.onResumeAction());
    await env.flush();
    await act(async () => context.current.onResumeAction());
    await env.flush();

    expect(attemptSessionResume).toHaveBeenCalledTimes(2);
    expect(draftsOf("u-1")).toEqual(FORM_TYPES);
    expect(copiesOf("u-1")).toHaveLength(FORM_TYPES.length);
  });
});

describe("troca de usuário", () => {
  it("o login de outro usuário apaga só os rascunhos que não são dele", async () => {
    seedDrafts(["u-1", "u-2"]);

    await signedIn("u-2");

    expect(draftsOf("u-1")).toEqual([]);
    expect(copiesOf("u-1")).toEqual([]);
    expect(draftsOf("u-2")).toEqual(FORM_TYPES);
    expect(copiesOf("u-2")).toHaveLength(FORM_TYPES.length);
  });
});
