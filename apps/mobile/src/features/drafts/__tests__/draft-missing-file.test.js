// SPEC-014, FR-018 (DEC-071 q2, DEC-103 q1 e q2; D8 e D11): a cópia que
// sumiu do aparelho sai do rascunho, os demais campos voltam e aparece o aviso.
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");
const {
  MISSING_FILE,
  MISSING_FILES_MANY,
  MISSING_FILES_ONE,
} = require("../draft-messages");

beforeEach(() => env.resetDraftEnv());

afterEach(() => env.unmountAll());

async function saveWithFiles(formType, field, names, values = { description: "Notas" }) {
  const first = await env.renderHook(useFormDraft, { formType, userId: "u-1", labelField: "name" });
  for (const [key, value] of Object.entries(values)) {
    await env.run(() => first.result.current.fieldLeft(key, value));
  }
  const picked = names.map((name) => env.pickedFile(name));
  await env.run(() => first.result.current.attachFiles(field, picked));
  await first.unmount();
  return env.storedDraft("u-1", formType).attachments;
}

async function reopen(formType) {
  return env.renderHook(useFormDraft, { formType, userId: "u-1", labelField: "name" });
}

describe("envio de arquivo (ARQ 14.02)", () => {
  it("1 sumiu e outros voltaram: só ele sai, com MISSING_FILES_ONE e count 1", async () => {
    const attachments = await saveWithFiles("fileUpload", "files", ["a.pdf", "b.pdf", "c.pdf"]);
    env.removeCopies(attachments, ["b.pdf"]);
    const { result } = await reopen("fileUpload");

    const restored = await env.run(() => result.current.accept());

    expect(restored.values).toEqual({ description: "Notas" });
    expect(restored.files.files.map((file) => file.fileName)).toEqual(["a.pdf", "c.pdf"]);
    expect(result.current.notice).toEqual({
      kind: "missingFile",
      message: MISSING_FILES_ONE,
      count: 1,
    });
    expect(env.storedDraft("u-1", "fileUpload").attachments.map((a) => a.fileName)).toEqual([
      "a.pdf",
      "c.pdf",
    ]);
  });

  it("2 ou mais sumiram e outros voltaram: MISSING_FILES_MANY com o número", async () => {
    const attachments = await saveWithFiles("fileUpload", "files", ["a.pdf", "b.pdf", "c.pdf", "d.pdf"]);
    env.removeCopies(attachments, ["b.pdf", "d.pdf"]);
    const { result } = await reopen("fileUpload");

    const restored = await env.run(() => result.current.accept());

    expect(restored.files.files).toHaveLength(2);
    expect(result.current.notice).toEqual({
      kind: "missingFile",
      message: MISSING_FILES_MANY(2),
      count: 2,
    });
    expect(MISSING_FILES_MANY(2)).toBe(
      "2 arquivos escolhidos antes não estão mais no aparelho. Escolha de novo.",
    );
  });

  it("todos sumiram: MISSING_FILE, campo vazio e demais campos de volta", async () => {
    const attachments = await saveWithFiles("fileUpload", "files", ["a.pdf", "b.pdf"]);
    env.removeCopies(attachments, ["a.pdf", "b.pdf"]);
    const { result } = await reopen("fileUpload");

    const restored = await env.run(() => result.current.accept());

    expect(restored).toEqual({ values: { description: "Notas" }, files: {} });
    expect(result.current.notice).toEqual({ kind: "missingFile", message: MISSING_FILE, count: 2 });
  });

  it("com arquivo que sumiu, o selo fica desligado ao restaurar e liga na próxima alteração (DEC-103 q2)", async () => {
    const attachments = await saveWithFiles("fileUpload", "files", ["a.pdf", "b.pdf"]);
    env.removeCopies(attachments, ["a.pdf"]);
    const { result } = await reopen("fileUpload");

    await env.run(() => result.current.accept());
    expect(result.current.savedBadgeVisible).toBe(false);

    await env.run(() => result.current.fieldLeft("description", "Notas de dezembro"));
    expect(result.current.savedBadgeVisible).toBe(true);
  });

  it("o aviso some quando attachFiles recebe arquivos para o mesmo campo (FR-020)", async () => {
    const attachments = await saveWithFiles("fileUpload", "files", ["a.pdf", "b.pdf"]);
    env.removeCopies(attachments, ["a.pdf"]);
    const { result } = await reopen("fileUpload");
    const restored = await env.run(() => result.current.accept());
    expect(result.current.notice?.kind).toBe("missingFile");

    await env.run(() =>
      result.current.attachFiles("files", [...restored.files.files, env.pickedFile("a-de-novo.pdf")]),
    );

    expect(result.current.notice).toBeNull();
    expect(result.current.savedBadgeVisible).toBe(true);
  });
});

describe("cadastro de propriedade (PROP 14.11)", () => {
  it("foto perdida: campo da foto vazio, campos de volta, aviso e selo ligado", async () => {
    const attachments = await saveWithFiles("property", "photo", ["fachada.jpg"], {
      name: "Hotel Joinville",
    });
    env.removeCopies(attachments, ["fachada.jpg"]);
    const { result } = await reopen("property");

    const restored = await env.run(() => result.current.accept());

    expect(restored).toEqual({ values: { name: "Hotel Joinville" }, files: {} });
    expect(result.current.notice).toEqual({ kind: "missingFile", message: MISSING_FILE, count: 1 });
    expect(result.current.savedBadgeVisible).toBe(true);
    expect(env.storedDraft("u-1", "property").attachments).toEqual([]);
  });
});
