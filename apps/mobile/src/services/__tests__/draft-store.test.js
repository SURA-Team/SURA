// Armazenamento do rascunho no SecureStore (SPEC-014, D1; data-model.md,
// Rascunho e Índice).
const mockSecureValues = new Map();
const mockCalls = [];

jest.mock("expo-secure-store", () => ({
  WHEN_UNLOCKED_THIS_DEVICE_ONLY: "WHEN_UNLOCKED_THIS_DEVICE_ONLY",
  setItemAsync: jest.fn(async (key, value, options) => {
    mockCalls.push({ op: "set", key, options });
    mockSecureValues.set(key, value);
  }),
  getItemAsync: jest.fn(async (key) => mockSecureValues.get(key) ?? null),
  deleteItemAsync: jest.fn(async (key) => {
    mockCalls.push({ op: "delete", key });
    mockSecureValues.delete(key);
  }),
}));

const store = require("../drafts/draft-store");

const INDEX_KEY = "sura.drafts.index";

function draft(overrides = {}) {
  return {
    version: 1,
    formType: "property",
    userId: "u-1",
    updatedAt: 1_765_000_000_000,
    label: "Hotel Joinville",
    values: { name: "Hotel Joinville" },
    attachments: [],
    ...overrides,
  };
}

let logSpy;

beforeEach(() => {
  mockSecureValues.clear();
  mockCalls.length = 0;
  logSpy = [
    jest.spyOn(console, "log").mockImplementation(() => {}),
    jest.spyOn(console, "warn").mockImplementation(() => {}),
    jest.spyOn(console, "error").mockImplementation(() => {}),
  ];
});

afterEach(() => {
  logSpy.forEach((spy) => spy.mockRestore());
});

function loggedText() {
  return logSpy.flatMap((spy) => spy.mock.calls).flat().map(String).join(" ");
}

describe("draft-store (Android e iOS)", () => {
  it("grava, com WHEN_UNLOCKED_THIS_DEVICE_ONLY, e lê de volta", async () => {
    await store.writeDraft(draft());

    await expect(store.readDraft("u-1", "property")).resolves.toEqual(draft());
    mockCalls
      .filter((call) => call.op === "set")
      .forEach((call) =>
        expect(call.options).toEqual({
          keychainAccessible: "WHEN_UNLOCKED_THIS_DEVICE_ONLY",
        }),
      );
  });

  it("divide o rascunho grande em partes e grava o índice depois delas", async () => {
    const big = draft({ values: { description: "descrição ".repeat(600) } });

    await store.writeDraft(big);

    const sets = mockCalls.filter((call) => call.op === "set").map((call) => call.key);
    expect(sets.length).toBeGreaterThan(2);
    expect(sets[sets.length - 1]).toBe(INDEX_KEY);
    expect(sets.slice(0, -1)).toEqual(
      sets.slice(0, -1).map((_, part) => `sura.draft.u-1.property.${part}`),
    );
    await expect(store.listDrafts()).resolves.toEqual([
      { userId: "u-1", formType: "property", parts: sets.length - 1, updatedAt: big.updatedAt },
    ]);
    await expect(store.readDraft("u-1", "property")).resolves.toEqual(big);
  });

  it("apaga as partes que sobraram de uma gravação maior", async () => {
    await store.writeDraft(draft({ values: { description: "x".repeat(5000) } }));
    await store.writeDraft(draft());

    expect(mockSecureValues.has("sura.draft.u-1.property.1")).toBe(false);
    await expect(store.readDraft("u-1", "property")).resolves.toEqual(draft());
  });

  it("guarda um rascunho por usuário e por tipo", async () => {
    await store.writeDraft(draft());
    await store.writeDraft(draft({ formType: "sector", values: { name: "Recepção" } }));
    await store.writeDraft(draft({ userId: "u-2" }));

    await expect(store.listDrafts()).resolves.toHaveLength(3);
    await expect(store.readDraft("u-1", "sector")).resolves.toMatchObject({
      values: { name: "Recepção" },
    });
  });

  it("sem rascunho, devolve null", async () => {
    await expect(store.readDraft("u-1", "property")).resolves.toBeNull();
  });

  it.each([
    [
      "parte faltando",
      async () => {
        await store.writeDraft(draft({ values: { description: "y".repeat(5000) } }));
        mockSecureValues.delete("sura.draft.u-1.property.1");
      },
    ],
    [
      "JSON inválido",
      async () => {
        await store.writeDraft(draft());
        mockSecureValues.set("sura.draft.u-1.property.0", "{quebrado");
      },
    ],
    [
      "versão desconhecida",
      async () => {
        await store.writeDraft(draft());
        mockSecureValues.set(
          "sura.draft.u-1.property.0",
          JSON.stringify({ ...draft(), version: 99 }),
        );
      },
    ],
    [
      "usuário diferente da chave",
      async () => {
        await store.writeDraft(draft());
        mockSecureValues.set(
          "sura.draft.u-1.property.0",
          JSON.stringify(draft({ userId: "u-2" })),
        );
      },
    ],
    [
      "tipo diferente da chave",
      async () => {
        await store.writeDraft(draft());
        mockSecureValues.set(
          "sura.draft.u-1.property.0",
          JSON.stringify(draft({ formType: "sector" })),
        );
      },
    ],
  ])("%s: trata como inexistente e apaga", async (_, arrange) => {
    await arrange();

    await expect(store.readDraft("u-1", "property")).resolves.toBeNull();
    await expect(store.listDrafts()).resolves.toEqual([]);
    expect(mockSecureValues.has("sura.draft.u-1.property.0")).toBe(false);
  });

  it("apaga atualizando o índice antes das partes", async () => {
    await store.writeDraft(draft());
    mockCalls.length = 0;

    await store.deleteDraft("u-1", "property");

    expect(mockCalls.map((call) => `${call.op}:${call.key}`)).toEqual([
      `set:${INDEX_KEY}`,
      "delete:sura.draft.u-1.property.0",
    ]);
    await expect(store.readDraft("u-1", "property")).resolves.toBeNull();
  });

  it("não registra os valores do rascunho em log", async () => {
    await store.writeDraft(draft({ values: { email: "ana.souza@email.com" } }));
    mockSecureValues.set("sura.draft.u-1.property.0", "{quebrado ana.souza@email.com");
    await store.readDraft("u-1", "property");

    expect(loggedText()).not.toContain("ana.souza@email.com");
  });
});
