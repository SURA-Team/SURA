// Armazenamento do rascunho na web (SPEC-014, D3): `sessionStorage`, mesma
// interface do celular, e anexos só com os metadados.
const store = require("../drafts/draft-store.web");

class MemoryStorage {
  constructor() {
    this.values = new Map();
  }

  getItem(key) {
    return this.values.has(key) ? this.values.get(key) : null;
  }

  setItem(key, value) {
    this.values.set(key, String(value));
  }

  removeItem(key) {
    this.values.delete(key);
  }
}

const originalStorage = Object.getOwnPropertyDescriptor(globalThis, "sessionStorage");
let storage;

beforeEach(() => {
  storage = new MemoryStorage();
  Object.defineProperty(globalThis, "sessionStorage", {
    value: storage,
    configurable: true,
  });
});

afterAll(() => {
  if (originalStorage) {
    Object.defineProperty(globalThis, "sessionStorage", originalStorage);
  } else {
    delete globalThis.sessionStorage;
  }
});

function draft(overrides = {}) {
  return {
    version: 1,
    formType: "fileUpload",
    userId: "u-1",
    updatedAt: 1_765_000_000_000,
    label: null,
    values: { description: "Notas fiscais" },
    attachments: [
      {
        field: "files",
        localUri: "file:///cache/nao-deveria.pdf",
        fileName: "nota.pdf",
        contentType: "application/pdf",
        sizeBytes: 1200,
      },
    ],
    ...overrides,
  };
}

describe("draft-store (web)", () => {
  it("grava e lê de volta, com os anexos só com os metadados", async () => {
    await store.writeDraft(draft());

    const read = await store.readDraft("u-1", "fileUpload");
    expect(read.values).toEqual({ description: "Notas fiscais" });
    expect(read.attachments).toEqual([
      {
        field: "files",
        localUri: null,
        fileName: "nota.pdf",
        contentType: "application/pdf",
        sizeBytes: 1200,
      },
    ]);
    await expect(store.listDrafts()).resolves.toEqual([
      { userId: "u-1", formType: "fileUpload", parts: 1, updatedAt: 1_765_000_000_000 },
    ]);
  });

  it("guarda no sessionStorage", async () => {
    await store.writeDraft(draft());

    expect(storage.getItem("sura.draft.u-1.fileUpload.0")).not.toBeNull();
  });

  it("JSON inválido ou usuário diferente: trata como inexistente e apaga", async () => {
    await store.writeDraft(draft());
    storage.setItem("sura.draft.u-1.fileUpload.0", "{quebrado");

    await expect(store.readDraft("u-1", "fileUpload")).resolves.toBeNull();
    await expect(store.listDrafts()).resolves.toEqual([]);

    await store.writeDraft(draft());
    storage.setItem("sura.draft.u-1.fileUpload.0", JSON.stringify(draft({ userId: "u-2" })));
    await expect(store.readDraft("u-1", "fileUpload")).resolves.toBeNull();
  });

  it("apaga o rascunho", async () => {
    await store.writeDraft(draft());

    await store.deleteDraft("u-1", "fileUpload");

    await expect(store.readDraft("u-1", "fileUpload")).resolves.toBeNull();
    await expect(store.listDrafts()).resolves.toEqual([]);
  });
});
