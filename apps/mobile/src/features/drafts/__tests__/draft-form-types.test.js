// SPEC-014, história 4 (FR-004, FR-012, FR-013, FR-015; SC-005; D12; DEC-104):
// um mecanismo para os cinco cadastros, com um rascunho por tipo.
let mockConfig;
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock("../../../services/drafts/draft-config", () => ({
  // Até o primeiro beforeEach, vale a configuração com os cinco tipos ligados.
  get DRAFT_CONFIG() {
    return mockConfig ?? require("../__fixtures__/draft-test-env").enabledConfigMock.DRAFT_CONFIG;
  },
}));

const { act } = require("react-test-renderer");
const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");
const { DRAFT_FORM_TYPES } = require("../draft-form-types");
const { clearAllDrafts, sweepExpiredDrafts } = require("../../../services/drafts/draft-cleanup");

const REAL_CONFIG = jest.requireActual("../../../services/drafts/draft-config").DRAFT_CONFIG;
const FORM_TYPES = ["property", "sector", "jobTitle", "fileUpload", "invitation"];
const DAY = 24 * 60 * 60 * 1000;

beforeEach(() => {
  env.resetDraftEnv();
  mockConfig = env.enabledConfigMock.DRAFT_CONFIG;
});

afterEach(() => env.unmountAll());

function open(formType) {
  return env.renderHook(useFormDraft, { formType, userId: "u-1", labelField: "name" });
}

async function saveIn(formType, value = "valor") {
  const hook = await open(formType);
  await env.run(() => hook.result.current.fieldLeft("name", value));
  await env.run(() => hook.result.current.attachFiles("files", [env.pickedFile(`${formType}.pdf`)]));
  await hook.unmount();
}

function others(formType) {
  return FORM_TYPES.filter((type) => type !== formType);
}

describe("tipos de cadastro", () => {
  it("DRAFT_FORM_TYPES tem só os cinco tipos (FR-015)", () => {
    expect(Object.values(DRAFT_FORM_TYPES).sort()).toEqual([...FORM_TYPES].sort());
  });

  it.each(["registration", "selfRegistration", "propertyEdit", "", undefined])(
    "o gancho recusa o tipo %p, inclusive o do autocadastro (DEC-074 q4)",
    async (formType) => {
      jest.spyOn(console, "error").mockImplementation(() => {});
      await expect(open(formType)).rejects.toThrow("Tipo de cadastro sem rascunho");
      console.error.mockRestore();
    },
  );
});

describe.each(FORM_TYPES)("mesma bateria para %s (SC-005)", (formType) => {
  beforeEach(async () => {
    for (const type of FORM_TYPES) await saveIn(type, `valor de ${type}`);
  });

  it("há um rascunho por tipo, na chave sura.draft.<userId>.<formType> (FR-004)", () => {
    expect(env.secureValues.has(`sura.draft.u-1.${formType}.0`)).toBe(true);
    expect(env.storedDraft("u-1", formType).values).toEqual({ name: `valor de ${formType}` });
  });

  it("oferecer e aceitar devolve só o rascunho do tipo", async () => {
    const { result } = await open(formType);
    expect(result.current.status).toBe("offer");

    let restored;
    await act(async () => {
      restored = await result.current.accept();
    });

    expect(restored.values).toEqual({ name: `valor de ${formType}` });
    expect(restored.files.files).toEqual([expect.objectContaining({ fileName: `${formType}.pdf` })]);
  });

  it("descartar não afeta os outros tipos (FR-012)", async () => {
    const { result } = await open(formType);
    await act(async () => result.current.fieldChanged("name", "novo"));
    await env.flush();

    expect(env.storedDraft("u-1", formType)).toBeNull();
    others(formType).forEach((type) => expect(env.storedDraft("u-1", type)).not.toBeNull());
  });

  it("apagar depois do envio não afeta os outros tipos", async () => {
    const { result } = await open(formType);
    await env.run(() => result.current.clearAfterSuccess());

    expect(env.storedDraft("u-1", formType)).toBeNull();
    others(formType).forEach((type) => expect(env.storedDraft("u-1", type)).not.toBeNull());
    const otherCopies = others(formType).map(
      (type) => env.storedDraft("u-1", type).attachments[0].localUri,
    );
    otherCopies.forEach((uri) => expect(env.files.has(uri)).toBe(true));
  });
});

describe("configuração real (FR-013; D12; DEC-104 q1)", () => {
  beforeEach(() => {
    mockConfig = REAL_CONFIG;
  });

  it("enabledFormTypes tem só a propriedade (DEC-127 e DEC-129), com 7 dias e cópia ligada", () => {
    expect(REAL_CONFIG.enabledFormTypes).toEqual(["property"]);
    expect(REAL_CONFIG.validityDays).toBe(7);
    expect(REAL_CONFIG.keepFileCopies).toBe(true);
    expect(Object.isFrozen(REAL_CONFIG)).toBe(true);
  });

  // A propriedade foi ligada pela DEC-129 (SPEC-041); os demais continuam
  // desligados até o parecer do Jurídico.
  it.each(FORM_TYPES.filter((formType) => formType !== "property"))("%s: o gancho não lê, não grava nem oferece rascunho", async (formType) => {
    env.writeStoredDraft({
      formType,
      userId: "u-1",
      updatedAt: Date.now(),
      label: null,
      values: { name: "guardado antes" },
      attachments: [],
    });

    const { result } = await open(formType);
    await env.run(() => result.current.fieldLeft("name", "novo"));
    await env.run(() => result.current.attachFiles("files", [env.pickedFile("a.pdf")]));

    expect(result.current.status).toBe("active");
    expect(result.current.savedBadgeVisible).toBe(false);
    expect(result.current.notice).toBeNull();
    expect(env.storedDraft("u-1", formType).values).toEqual({ name: "guardado antes" });
    expect([...env.files.keys()].some((uri) => uri.includes("/sura-drafts/"))).toBe(false);
  });

  it("a limpeza e a varredura continuam rodando", async () => {
    env.writeStoredDraft({
      formType: "property", userId: "u-1", updatedAt: Date.now() - 8 * DAY,
      label: null, values: { name: "x" }, attachments: [],
    });
    env.writeStoredDraft({
      formType: "sector", userId: "u-1", updatedAt: Date.now(),
      label: null, values: { name: "x" }, attachments: [],
    });

    await sweepExpiredDrafts();
    expect(env.storedDraft("u-1", "property")).toBeNull();
    expect(env.storedDraft("u-1", "sector")).not.toBeNull();

    await clearAllDrafts();
    expect(env.storedDraft("u-1", "sector")).toBeNull();
  });
});
