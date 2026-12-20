// Leitura do arquivo escolhido no aparelho e no navegador (TASK-ARQ-007): o
// resultado é conferido, e a leitura que falha ou volta vazia é
// `FILE_READ_FAILED`, nunca o texto do erro como se fosse o arquivo.
const mockLocalFiles = new Map();
jest.mock("expo-file-system", () => ({
  File: class {
    constructor(uri) {
      if (uri === "invalida") throw new Error("URI inválida");
      this.entry = mockLocalFiles.get(uri);
      this.exists = Boolean(this.entry);
      this.type = this.entry?.type ?? "";
    }

    async bytes() {
      if (this.entry.readError) throw this.entry.readError;
      return this.entry.bytes;
    }
  },
}));

const nativeFile = require("../files/local-file");
const webFile = require("../files/local-file.web");

beforeEach(() => {
  mockLocalFiles.clear();
});

describe("local-file (Android e iOS)", () => {
  it("devolve os bytes lidos, o tamanho deles e o tipo do sistema", async () => {
    const bytes = new Uint8Array([1, 2, 3, 4]);
    mockLocalFiles.set("file:///foto.jpg", { bytes, type: "image/jpeg" });

    await expect(nativeFile.readLocalFile("file:///foto.jpg")).resolves.toEqual({
      body: bytes,
      size: 4,
      type: "image/jpeg",
    });
    await expect(nativeFile.readLocalFileSize("file:///foto.jpg")).resolves.toBe(4);
  });

  it.each([
    ["arquivo inexistente", "file:///sumiu.jpg", () => {}],
    [
      "arquivo vazio",
      "file:///vazio.jpg",
      () => mockLocalFiles.set("file:///vazio.jpg", { bytes: new Uint8Array(0) }),
    ],
    [
      "erro na leitura",
      "file:///erro.jpg",
      () => mockLocalFiles.set("file:///erro.jpg", { readError: new Error("File not found") }),
    ],
    ["URI inválida", "invalida", () => {}],
  ])("%s é FILE_READ_FAILED", async (_, uri, arrange) => {
    arrange();

    await expect(nativeFile.readLocalFile(uri)).rejects.toMatchObject({
      status: 0,
      code: "FILE_READ_FAILED",
      message: "Não foi possível ler o arquivo.",
    });
    await expect(nativeFile.readLocalFileSize(uri)).resolves.toBeNull();
  });
});

describe("local-file.web", () => {
  const originalFetch = global.fetch;

  afterEach(() => {
    global.fetch = originalFetch;
  });

  it("devolve o Blob lido, o tamanho e o tipo", async () => {
    const blob = { size: 10, type: "image/png" };
    global.fetch = jest.fn(async () => ({ ok: true, status: 200, blob: async () => blob }));

    await expect(webFile.readLocalFile("blob:foto")).resolves.toEqual({
      body: blob,
      size: 10,
      type: "image/png",
    });
  });

  it.each([
    [
      "resposta de erro",
      async () => ({ ok: false, status: 404, blob: async () => ({ size: 14, type: "" }) }),
    ],
    [
      "conteúdo vazio",
      async () => ({ ok: true, status: 200, blob: async () => ({ size: 0, type: "" }) }),
    ],
    [
      "falha do fetch",
      async () => {
        throw new TypeError("Failed to fetch");
      },
    ],
  ])("%s é FILE_READ_FAILED", async (_, fetchImpl) => {
    global.fetch = jest.fn(fetchImpl);

    await expect(webFile.readLocalFile("blob:foto")).rejects.toMatchObject({
      code: "FILE_READ_FAILED",
    });
    await expect(webFile.readLocalFileSize("blob:foto")).resolves.toBeNull();
  });
});
