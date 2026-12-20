// SPEC-014, história 3 (FR-009, FR-011; D10): o rascunho vence depois de 7 dias
// sem alteração.
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");

const DAY = 24 * 60 * 60 * 1000;
const START = Date.UTC(2026, 11, 1, 12, 0, 0);
let now;

beforeEach(() => {
  env.resetDraftEnv();
  now = START;
  jest.spyOn(Date, "now").mockImplementation(() => now);
});

afterEach(async () => {
  await env.unmountAll();
  Date.now.mockRestore();
});

async function saveDraft() {
  const hook = await env.renderHook(useFormDraft, {
    formType: "property",
    userId: "u-1",
    labelField: "name",
  });
  await env.run(() => hook.result.current.fieldLeft("name", "Hotel"));
  await env.run(() =>
    hook.result.current.attachFiles("photo", [env.pickedFile("fachada.jpg", "image/jpeg")]),
  );
  return hook;
}

function open() {
  return env.renderHook(useFormDraft, { formType: "property", userId: "u-1", labelField: "name" });
}

describe("validade de 7 dias", () => {
  it("cenários 3.1 e 3.2: depois de 7 dias não oferece, abre vazio e apaga os valores e as cópias", async () => {
    const { unmount } = await saveDraft();
    const copy = env.storedDraft("u-1", "property").attachments[0].localUri;
    await unmount();

    now = START + 7 * DAY + 1;
    const { result } = await open();

    expect(result.current.status).toBe("active");
    expect(result.current.notice).toBeNull();
    expect(env.storedDraft("u-1", "property")).toBeNull();
    expect(env.files.has(copy)).toBe(false);
  });

  it("até 7 dias exatos o rascunho ainda é oferecido", async () => {
    const { unmount } = await saveDraft();
    await unmount();

    now = START + 7 * DAY;
    const { result } = await open();

    expect(result.current.status).toBe("offer");
  });

  it("cada gravação recomeça a contagem (caso de borda)", async () => {
    const { result, unmount } = await saveDraft();
    now = START + 6 * DAY;
    await env.run(() => result.current.fieldLeft("city", "Joinville"));
    await unmount();

    now = START + 12 * DAY;
    const reopened = await open();

    expect(reopened.result.current.status).toBe("offer");
  });

  it("data mais de 24 h no futuro conta como vencida (relógio alterado, D10)", async () => {
    const { unmount } = await saveDraft();
    await unmount();

    now = START - 2 * DAY;
    const { result } = await open();

    expect(result.current.status).toBe("active");
    expect(env.storedDraft("u-1", "property")).toBeNull();
  });
});
