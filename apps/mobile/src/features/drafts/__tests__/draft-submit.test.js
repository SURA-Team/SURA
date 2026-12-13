// SPEC-014, história 2, cenários 2.2 e 2.3 (FR-010; PROP 14.07 e 14.08): o
// rascunho só sai quando o servidor confirma o cadastro.
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");

beforeEach(() => env.resetDraftEnv());

afterEach(() => env.unmountAll());

async function filledForm() {
  const hook = await env.renderHook(useFormDraft, {
    formType: "fileUpload",
    userId: "u-1",
  });
  await env.run(() => hook.result.current.fieldLeft("description", "Notas"));
  await env.run(() => hook.result.current.attachFiles("files", [env.pickedFile("nota.pdf")]));
  return hook;
}

describe("envio do cadastro", () => {
  it("cenário 2.2: clearAfterSuccess apaga o rascunho e as cópias, e reabrir não oferece nada", async () => {
    const { result, unmount } = await filledForm();
    const copy = env.storedDraft("u-1", "fileUpload").attachments[0].localUri;

    await env.run(() => result.current.clearAfterSuccess());
    await unmount();

    expect(env.storedDraft("u-1", "fileUpload")).toBeNull();
    expect(env.files.has(copy)).toBe(false);
    const reopened = await env.renderHook(useFormDraft, { formType: "fileUpload", userId: "u-1" });
    expect(reopened.result.current.status).toBe("active");
  });

  it("cenário 2.3: envio que falha, sem clearAfterSuccess, mantém o rascunho e o oferece de novo (PROP 14.08)", async () => {
    const { unmount } = await filledForm();
    await unmount();

    const reopened = await env.renderHook(useFormDraft, { formType: "fileUpload", userId: "u-1" });

    expect(reopened.result.current.status).toBe("offer");
    expect(reopened.result.current.offerFileCount).toBe(1);
  });

  it("o selo continua ligado durante o envio (PROP 14.07)", async () => {
    const { result } = await filledForm();

    // O formulário envia: nada no gancho muda até a resposta do servidor.
    expect(result.current.savedBadgeVisible).toBe(true);
  });
});
