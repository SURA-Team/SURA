// SPEC-014, história 1: o rascunho é salvo ao sair de cada campo preenchido.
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

describe("salvar ao sair do campo", () => {
  it("cenário 1.1: sair de um campo preenchido grava o valor e liga o selo (FR-002, FR-003; PROP 14.06)", async () => {
    const { result } = await env.renderHook(useFormDraft, {
      formType: "property",
      userId: "u-1",
      labelField: "name",
    });
    expect(result.current.status).toBe("active");
    expect(result.current.savedBadgeVisible).toBe(false);

    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));

    expect(result.current.savedBadgeVisible).toBe(true);
    expect(env.storedDraft("u-1", "property")).toMatchObject({
      formType: "property",
      userId: "u-1",
      label: "Hotel Blumenau",
      values: { name: "Hotel Blumenau" },
      attachments: [],
    });
  });

  it("cenário 1.2: tocar e sair de campos vazios não grava nada nem liga o selo (PROP 14.05)", async () => {
    const { result } = await env.renderHook(useFormDraft, {
      formType: "property",
      userId: "u-1",
    });

    await env.run(() => result.current.fieldLeft("name", ""));
    await env.run(() => result.current.fieldLeft("cnpj", "   "));

    expect(result.current.savedBadgeVisible).toBe(false);
    expect(env.storedDraft("u-1", "property")).toBeNull();
  });

  it("guarda o valor como está, sem validação: CNPJ incompleto (FR-014)", async () => {
    const { result } = await env.renderHook(useFormDraft, {
      formType: "property",
      userId: "u-1",
    });

    await env.run(() => result.current.fieldLeft("cnpj", "12.345"));

    expect(env.storedDraft("u-1", "property").values).toEqual({ cnpj: "12.345" });
  });

  it("cada saída de campo atualiza a data da última alteração (FR-009)", async () => {
    const now = jest.spyOn(Date, "now").mockReturnValue(1_000);
    const { result } = await env.renderHook(useFormDraft, {
      formType: "sector",
      userId: "u-1",
    });

    await env.run(() => result.current.fieldLeft("name", "Recepção"));
    expect(env.storedDraft("u-1", "sector").updatedAt).toBe(1_000);

    now.mockReturnValue(2_000);
    await env.run(() => result.current.fieldLeft("description", "Atendimento"));
    expect(env.storedDraft("u-1", "sector")).toMatchObject({
      updatedAt: 2_000,
      values: { name: "Recepção", description: "Atendimento" },
    });
    now.mockRestore();
  });

  it("sem usuário, o gancho fica inerte (D12)", async () => {
    const { result } = await env.renderHook(useFormDraft, {
      formType: "property",
      userId: null,
    });

    await env.run(() => result.current.fieldLeft("name", "Hotel Blumenau"));

    expect(result.current.status).toBe("active");
    expect(result.current.savedBadgeVisible).toBe(false);
    expect(env.secureValues.size).toBe(0);
  });

  it("tipo fora da lista é erro de programação", async () => {
    jest.spyOn(console, "error").mockImplementation(() => {});

    await expect(
      env.renderHook(useFormDraft, { formType: "selfRegistration", userId: "u-1" }),
    ).rejects.toThrow("Tipo de cadastro sem rascunho");

    console.error.mockRestore();
  });
});
