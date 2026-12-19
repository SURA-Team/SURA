// SPEC-014: estados do rascunho no formulário (PROP 14.02, 14.09 e 14.10;
// FR-019 e FR-020; D9).
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const React = require("react");
const { act, create } = require("react-test-renderer");
const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");
const {
  FILE_SAVE_FAILED_FILES,
  FILE_SAVE_FAILED_PHOTO,
  SAVE_FAILED,
} = require("../draft-messages");

beforeEach(() => env.resetDraftEnv());

afterEach(() => env.unmountAll());

describe("carregando (PROP 14.02)", () => {
  it("fica em loading, sem aviso, enquanto a leitura não termina", async () => {
    env.writeStoredDraft({
      formType: "sector",
      userId: "u-1",
      updatedAt: Date.now(),
      label: "Recepção",
      values: { name: "Recepção" },
      attachments: [],
    });
    let release;
    env.secureStoreMock.getItemAsync.mockImplementationOnce(
      (key) =>
        new Promise((resolve) => {
          release = () => resolve(env.secureValues.get(key) ?? null);
        }),
    );
    const result = { current: null };
    function Probe() {
      result.current = useFormDraft({ formType: "sector", userId: "u-1" });
      return null;
    }

    await act(async () => {
      create(React.createElement(Probe));
    });

    expect(result.current.status).toBe("loading");
    expect(result.current.offerLabel).toBeNull();

    await act(async () => release());
    await env.flush();
    expect(result.current.status).toBe("offer");
  });
});

describe("sem conexão (PROP 14.10)", () => {
  it("grava e restaura sem nenhuma chamada de rede", async () => {
    const fetchSpy = jest.fn(() => Promise.reject(new Error("sem rede")));
    const originalFetch = globalThis.fetch;
    globalThis.fetch = fetchSpy;

    const first = await env.renderHook(useFormDraft, { formType: "sector", userId: "u-1" });
    await env.run(() => first.result.current.fieldLeft("name", "Recepção"));
    await first.unmount();
    const second = await env.renderHook(useFormDraft, { formType: "sector", userId: "u-1" });
    const restored = await env.run(() => second.result.current.accept());

    expect(restored.values).toEqual({ name: "Recepção" });
    expect(fetchSpy).not.toHaveBeenCalled();
    globalThis.fetch = originalFetch;
  });
});

describe("falha ao guardar os valores (PROP 14.09; D9)", () => {
  it("liga saveFailed, mantém os valores em memória e tenta de novo na próxima saída de campo", async () => {
    const { result } = await env.renderHook(useFormDraft, { formType: "property", userId: "u-1" });
    env.flags.failWrites = true;

    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));

    expect(result.current.notice).toEqual({ kind: "saveFailed", message: SAVE_FAILED });
    expect(result.current.savedBadgeVisible).toBe(false);
    expect(env.storedDraft("u-1", "property")).toBeNull();

    env.flags.failWrites = false;
    await env.run(() => result.current.fieldLeft("city", "Blumenau"));

    expect(result.current.notice).toBeNull();
    expect(result.current.savedBadgeVisible).toBe(true);
    expect(env.storedDraft("u-1", "property").values).toEqual({
      name: "Hotel Blumenau",
      city: "Blumenau",
    });
  });
});

describe("falha só na cópia do arquivo (FR-019; D9)", () => {
  it("propriedade: mantém os campos e o selo e liga fileSaveFailed com o texto da foto", async () => {
    const { result } = await env.renderHook(useFormDraft, { formType: "property", userId: "u-1" });
    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));
    env.flags.failCopy = true;

    await env.run(() =>
      result.current.attachFiles("photo", [env.pickedFile("fachada.jpg", "image/jpeg")]),
    );

    expect(result.current.notice).toEqual({
      kind: "fileSaveFailed",
      message: FILE_SAVE_FAILED_PHOTO,
    });
    expect(result.current.savedBadgeVisible).toBe(true);
    expect(env.storedDraft("u-1", "property")).toMatchObject({
      values: { name: "Hotel Blumenau" },
      attachments: [],
    });
  });

  it("envio de arquivo: usa o texto dos arquivos", async () => {
    const { result } = await env.renderHook(useFormDraft, { formType: "fileUpload", userId: "u-1" });
    env.flags.failCopy = true;

    await env.run(() => result.current.attachFiles("files", [env.pickedFile("nota.pdf")]));

    expect(result.current.notice).toEqual({
      kind: "fileSaveFailed",
      message: FILE_SAVE_FAILED_FILES,
    });
  });

  it("continua quando outro campo é gravado e a cópia falha de novo, e some quando a cópia dá certo (FR-020)", async () => {
    const { result } = await env.renderHook(useFormDraft, { formType: "property", userId: "u-1" });
    env.flags.failCopy = true;
    await env.run(() =>
      result.current.attachFiles("photo", [env.pickedFile("fachada.jpg", "image/jpeg")]),
    );

    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));
    expect(result.current.notice?.kind).toBe("fileSaveFailed");

    env.flags.failCopy = false;
    await env.run(() => result.current.fieldLeft("city", "Blumenau"));

    expect(result.current.notice).toBeNull();
    expect(env.storedDraft("u-1", "property").attachments).toEqual([
      expect.objectContaining({ field: "photo", fileName: "fachada.jpg" }),
    ]);
  });

  it("some quando o arquivo sai do campo (FR-020)", async () => {
    const { result } = await env.renderHook(useFormDraft, { formType: "property", userId: "u-1" });
    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));
    env.flags.failCopy = true;
    await env.run(() =>
      result.current.attachFiles("photo", [env.pickedFile("fachada.jpg", "image/jpeg")]),
    );

    await env.run(() => result.current.attachFiles("photo", []));

    expect(result.current.notice).toBeNull();
  });
});

describe("aviso de descartado (FR-020)", () => {
  it("começar de novo descarta o rascunho e o aviso some em 5 segundos", async () => {
    const first = await env.renderHook(useFormDraft, { formType: "sector", userId: "u-1" });
    await env.run(() => first.result.current.fieldLeft("name", "Recepção"));
    await first.unmount();
    const { result } = await env.renderHook(useFormDraft, { formType: "sector", userId: "u-1" });
    jest.useFakeTimers();

    await act(async () => result.current.fieldChanged("name", "C"));

    expect(result.current.status).toBe("active");
    expect(result.current.notice?.kind).toBe("discarded");
    await act(async () => jest.advanceTimersByTime(4999));
    expect(result.current.notice?.kind).toBe("discarded");
    await act(async () => jest.advanceTimersByTime(1));
    expect(result.current.notice).toBeNull();
    jest.useRealTimers();
  });
});
