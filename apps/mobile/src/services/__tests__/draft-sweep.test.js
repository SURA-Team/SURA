// SPEC-014, história 3 (D4, D10): a varredura apaga os rascunhos vencidos de
// todos os tipos e usuários e roda na abertura e na volta ao primeiro plano.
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
jest.mock("@/services/auth/session-logout", () => ({
  revokeServerSession: jest.fn(async () => {}),
}));
jest.mock("@/services/http/client", () => ({
  ...jest.requireActual("@/services/http/client"),
  setAuthenticationRecoveryHandler: jest.fn(() => () => {}),
  setSessionEndedHandler: jest.fn(() => () => {}),
}));

const React = require("react");
const { AppState } = require("react-native");
const { act, create } = require("react-test-renderer");
const env = require("../../features/drafts/__fixtures__/draft-test-env");
const { sweepExpiredDrafts } = require("../drafts/draft-cleanup");
const AuthProvider = require("@/providers/AuthProvider").default;

const DAY = 24 * 60 * 60 * 1000;
const NOW = Date.UTC(2026, 11, 13, 12, 0, 0);
const FORM_TYPES = ["property", "sector", "jobTitle", "fileUpload", "invitation"];

function seed(userId, formType, updatedAt) {
  const localUri = `file:///cache/sura-drafts/${userId}/${formType}/c.pdf`;
  env.files.set(localUri, "bytes");
  env.writeStoredDraft({
    formType,
    userId,
    updatedAt,
    label: null,
    values: { name: "x" },
    attachments: [{ field: "f", localUri, fileName: "c.pdf", contentType: "application/pdf", sizeBytes: 1 }],
  });
  return localUri;
}

beforeEach(() => {
  env.resetDraftEnv();
  jest.spyOn(Date, "now").mockImplementation(() => NOW);
});

afterEach(() => {
  Date.now.mockRestore();
  jest.restoreAllMocks();
});

describe("sweepExpiredDrafts", () => {
  it("apaga os vencidos de todos os tipos e usuários, com as cópias, e mantém os válidos", async () => {
    const expired = FORM_TYPES.map((formType) => seed("u-1", formType, NOW - 8 * DAY));
    const valid = FORM_TYPES.map((formType) => seed("u-2", formType, NOW - DAY));

    await sweepExpiredDrafts(NOW);

    FORM_TYPES.forEach((formType) => {
      expect(env.storedDraft("u-1", formType)).toBeNull();
      expect(env.storedDraft("u-2", formType)).not.toBeNull();
    });
    expired.forEach((uri) => expect(env.files.has(uri)).toBe(false));
    valid.forEach((uri) => expect(env.files.has(uri)).toBe(true));
  });

  it("não lança erro com o índice ilegível", async () => {
    env.secureValues.set("sura.drafts.index", "{");

    await expect(sweepExpiredDrafts(NOW)).resolves.toBeUndefined();
  });
});

describe("quando a varredura roda (D4)", () => {
  let renderer;
  let appStateListener;

  beforeEach(() => {
    jest.spyOn(AppState, "addEventListener").mockImplementation((_event, listener) => {
      appStateListener = listener;
      return { remove: jest.fn() };
    });
  });

  afterEach(async () => {
    if (renderer) await act(async () => renderer.unmount());
    renderer = null;
  });

  async function mount() {
    await act(async () => {
      renderer = create(React.createElement(AuthProvider, null, null));
    });
    await env.flush();
  }

  it("na abertura do app", async () => {
    seed("u-1", "property", NOW - 8 * DAY);

    await mount();

    expect(env.storedDraft("u-1", "property")).toBeNull();
  });

  it("quando o AppState volta a active, e não em background", async () => {
    await mount();
    seed("u-1", "sector", NOW - 8 * DAY);

    await act(async () => appStateListener("background"));
    await env.flush();
    expect(env.storedDraft("u-1", "sector")).not.toBeNull();

    await act(async () => appStateListener("active"));
    await env.flush();
    expect(env.storedDraft("u-1", "sector")).toBeNull();
  });
});
