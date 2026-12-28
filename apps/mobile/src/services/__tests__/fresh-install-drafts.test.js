// SPEC-014 (D5): a reinstalação, sem o arquivo marcador, apaga os rascunhos e
// as cópias junto com os tokens.
jest.mock("expo-secure-store", () =>
  require("../../features/drafts/__fixtures__/draft-test-env").secureStoreMock,
);
jest.mock("expo-file-system", () =>
  require("../../features/drafts/__fixtures__/draft-test-env").fileSystemMock,
);
jest.mock("expo-crypto", () =>
  require("../../features/drafts/__fixtures__/draft-test-env").cryptoMock,
);
jest.mock("../storage/token-storage", () => ({ clearSession: jest.fn(async () => {}) }));
jest.mock("../storage/device-identifier", () => ({
  deleteDeviceIdentifier: jest.fn(async () => {}),
}));

const env = require("../../features/drafts/__fixtures__/draft-test-env");
const { ensureFreshInstallState } = require("../storage/install-marker");
const { clearSession } = require("../storage/token-storage");

const MARKER = "file:///document/sura-install-marker";

function seedDraft() {
  const localUri = "file:///cache/sura-drafts/u-1/property/c.jpg";
  env.files.set(localUri, "bytes");
  env.writeStoredDraft({
    formType: "property",
    userId: "u-1",
    updatedAt: Date.now(),
    label: "Hotel",
    values: { name: "Hotel" },
    attachments: [{ field: "photo", localUri, fileName: "c.jpg", contentType: "image/jpeg", sizeBytes: 1 }],
  });
  return localUri;
}

beforeEach(() => {
  env.resetDraftEnv();
  jest.clearAllMocks();
});

describe("reinstalação", () => {
  it("sem o marcador, apaga os rascunhos e as cópias junto com os tokens", async () => {
    const copy = seedDraft();

    await ensureFreshInstallState();

    expect(clearSession).toHaveBeenCalled();
    expect(env.storedDraft("u-1", "property")).toBeNull();
    expect(env.files.has(copy)).toBe(false);
    expect(env.files.has(MARKER)).toBe(true);
  });

  it("com o marcador, não apaga nada", async () => {
    const copy = seedDraft();
    env.files.set(MARKER, "1");

    await ensureFreshInstallState();

    expect(clearSession).not.toHaveBeenCalled();
    expect(env.storedDraft("u-1", "property")).not.toBeNull();
    expect(env.files.has(copy)).toBe(true);
  });
});
