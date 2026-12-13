// SPEC-014, história 1: ao voltar ao cadastro, o rascunho é oferecido e,
// aceito, volta com os campos e os arquivos.
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");

const SAVED_AT = Date.UTC(2026, 11, 7, 18, 40);

beforeEach(() => {
  env.resetDraftEnv();
  jest.spyOn(Date, "now").mockReturnValue(SAVED_AT);
});

afterEach(async () => {
  await env.unmountAll();
  Date.now.mockRestore();
});

// Campo do nome mostrado no aviso e valores de exemplo de cada frame.
const CASES = [
  ["property", "name", { name: "Hotel Joinville", cnpj: "12.345.678/0001-90" }, "PROP 14.01"],
  ["sector", "name", { name: "Recepção", description: "Atendimento" }, "SET 14.01"],
  ["jobTitle", "name", { name: "Camareira", sector: "s-1" }, "CARG 14.01"],
  ["invitation", "email", { email: "ana.souza@email.com", admission: "2026-12-01" }, "USR 14.01"],
];

async function saveAndLeave(formType, labelField, values, attach) {
  const first = await env.renderHook(useFormDraft, { formType, userId: "u-1", labelField });
  for (const [field, value] of Object.entries(values)) {
    await env.run(() => first.result.current.fieldLeft(field, value));
  }
  if (attach) await env.run(() => first.result.current.attachFiles(attach.field, attach.files));
  await first.unmount();
  return env.renderHook(useFormDraft, { formType, userId: "u-1", labelField });
}

describe.each(CASES)("rascunho de %s", (formType, labelField, values, frame) => {
  it(`cenário 1.3: reabrir abre o formulário vazio com o aviso, sem selo (${frame})`, async () => {
    const { result } = await saveAndLeave(formType, labelField, values);

    expect(result.current.status).toBe("offer");
    expect(result.current.offerLabel).toBe(values[labelField]);
    expect(result.current.offerSavedAt).toBe(SAVED_AT);
    expect(result.current.offerFileCount).toBe(0);
    expect(result.current.savedBadgeVisible).toBe(false);
  });

  it("cenário 1.4: aceitar devolve os campos e liga o selo (D11; PROP 14.03)", async () => {
    const { result } = await saveAndLeave(formType, labelField, values);

    const restored = await env.run(() => result.current.accept());

    expect(restored).toEqual({ values, files: {} });
    expect(result.current.status).toBe("active");
    expect(result.current.savedBadgeVisible).toBe(true);
    expect(result.current.notice).toBeNull();
  });
});

describe("rascunho do envio de arquivo (ARQ 14.01)", () => {
  it("cenário 1.3: o aviso traz a quantidade de arquivos guardados", async () => {
    const files = [env.pickedFile("nota-1.pdf"), env.pickedFile("nota-2.pdf"), env.pickedFile("nota-3.pdf")];

    const { result } = await saveAndLeave("fileUpload", undefined, { description: "Notas" }, {
      field: "files",
      files,
    });

    expect(result.current.status).toBe("offer");
    expect(result.current.offerLabel).toBeNull();
    expect(result.current.offerFileCount).toBe(3);
    expect(result.current.savedBadgeVisible).toBe(false);
  });

  it("cenário 1.4: aceitar devolve os campos e os arquivos escolhidos", async () => {
    const files = [env.pickedFile("nota-1.pdf"), env.pickedFile("nota-2.pdf")];
    const { result } = await saveAndLeave("fileUpload", undefined, { description: "Notas" }, {
      field: "files",
      files,
    });

    const restored = await env.run(() => result.current.accept());

    expect(restored.values).toEqual({ description: "Notas" });
    expect(restored.files.files.map((file) => file.fileName)).toEqual(["nota-1.pdf", "nota-2.pdf"]);
    restored.files.files.forEach((file) => {
      expect(file.uri).toMatch(/^file:\/\/\/cache\/sura-drafts\/u-1\/fileUpload\//);
      expect(env.files.has(file.uri)).toBe(true);
    });
    expect(result.current.savedBadgeVisible).toBe(true);
  });
});

describe("rascunho da propriedade com foto", () => {
  it("cenário 1.6: a foto volta junto com os campos", async () => {
    const photo = env.pickedFile("fachada.jpg", "image/jpeg");
    const { result } = await saveAndLeave("property", "name", { name: "Hotel Joinville" }, {
      field: "photo",
      files: [photo],
    });

    const restored = await env.run(() => result.current.accept());

    expect(restored.values).toEqual({ name: "Hotel Joinville" });
    expect(restored.files.photo).toEqual([
      expect.objectContaining({ fileName: "fachada.jpg", contentType: "image/jpeg" }),
    ]);
    expect(result.current.savedBadgeVisible).toBe(true);
  });
});

describe("rascunho de outro usuário", () => {
  it("cada usuário vê só o próprio rascunho (FR-016)", async () => {
    await saveAndLeave("sector", "name", { name: "Recepção" });

    const other = await env.renderHook(useFormDraft, { formType: "sector", userId: "u-2" });

    expect(other.result.current.status).toBe("active");
    expect(other.result.current.offerLabel).toBeNull();
  });
});
