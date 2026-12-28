// SPEC-014, história 2, cenário 2.1: começar de novo descarta o rascunho
// anterior (FR-007, D7; DEC-071 q1; PROP 14.04).
jest.mock("expo-secure-store", () => require("../__fixtures__/draft-test-env").secureStoreMock);
jest.mock("expo-file-system", () => require("../__fixtures__/draft-test-env").fileSystemMock);
jest.mock("expo-crypto", () => require("../__fixtures__/draft-test-env").cryptoMock);
jest.mock(
  "../../../services/drafts/draft-config",
  () => require("../__fixtures__/draft-test-env").enabledConfigMock,
);

const { act } = require("react-test-renderer");
const env = require("../__fixtures__/draft-test-env");
const { useFormDraft } = require("../useFormDraft");
const { DISCARDED } = require("../draft-messages");

beforeEach(() => env.resetDraftEnv());

afterEach(() => env.unmountAll());

afterEach(() => jest.useRealTimers());

async function openWithDraft() {
  const first = await env.renderHook(useFormDraft, {
    formType: "property",
    userId: "u-1",
    labelField: "name",
  });
  await env.run(() => first.result.current.fieldLeft("name", "Hotel Joinville"));
  await env.run(() =>
    first.result.current.attachFiles("photo", [env.pickedFile("fachada.jpg", "image/jpeg")]),
  );
  await first.unmount();

  const copy = env.storedDraft("u-1", "property").attachments[0].localUri;
  const opened = await env.renderHook(useFormDraft, {
    formType: "property",
    userId: "u-1",
    labelField: "name",
  });
  expect(opened.result.current.status).toBe("offer");
  return { ...opened, copy };
}

describe("começar de novo", () => {
  it("cenário 2.1: a primeira mudança com valor apaga o rascunho e as cópias e liga o aviso", async () => {
    const { result, copy } = await openWithDraft();
    jest.useFakeTimers();

    await act(async () => result.current.fieldChanged("name", "H"));
    jest.useRealTimers();
    await env.flush();

    expect(result.current.status).toBe("active");
    expect(result.current.notice).toEqual({ kind: "discarded", message: DISCARDED });
    expect(env.storedDraft("u-1", "property")).toBeNull();
    expect(env.files.has(copy)).toBe(false);
  });

  it("o aviso some sozinho depois de 5 segundos (FR-020)", async () => {
    const { result } = await openWithDraft();
    jest.useFakeTimers();

    await act(async () => result.current.fieldChanged("name", "H"));
    await act(async () => jest.advanceTimersByTime(4999));
    expect(result.current.notice?.kind).toBe("discarded");
    await act(async () => jest.advanceTimersByTime(1));

    expect(result.current.notice).toBeNull();
  });

  it("o novo rascunho e o selo só aparecem na saída do campo, não durante a digitação (FR-002, FR-003)", async () => {
    const { result } = await openWithDraft();

    await act(async () => result.current.fieldChanged("name", "Hotel Blu"));
    await env.flush();
    expect(result.current.savedBadgeVisible).toBe(false);
    expect(env.storedDraft("u-1", "property")).toBeNull();

    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));

    expect(result.current.savedBadgeVisible).toBe(true);
    expect(env.storedDraft("u-1", "property")).toMatchObject({
      label: "Hotel Blumenau",
      values: { name: "Hotel Blumenau" },
      attachments: [],
    });
  });

  it("tocar sem escrever não descarta (D7)", async () => {
    const { result } = await openWithDraft();

    await act(async () => result.current.fieldChanged("name", ""));
    await env.run(() => result.current.fieldLeft("name", ""));

    expect(result.current.status).toBe("offer");
    expect(env.storedDraft("u-1", "property")).not.toBeNull();
  });

  it("escolher um arquivo com o aviso aberto também descarta (D7)", async () => {
    const { result, copy } = await openWithDraft();

    await env.run(() =>
      result.current.attachFiles("photo", [env.pickedFile("outra.jpg", "image/jpeg")]),
    );

    expect(result.current.status).toBe("active");
    expect(env.files.has(copy)).toBe(false);
    expect(env.storedDraft("u-1", "property").attachments).toEqual([
      expect.objectContaining({ fileName: "outra.jpg" }),
    ]);
  });
});
