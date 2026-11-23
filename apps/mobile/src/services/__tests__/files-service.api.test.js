// Envio pela API real do Serviço de Arquivos (`createFile`, ADR-015): o tipo vai
// na grafia de `FileContentType` ou nem sai do aparelho, e o que vai ao
// armazenamento é o conteúdo realmente lido, com o tamanho e o `Content-Type`
// declarados no `createFile` (TASK-ARQ-007).
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

// Arquivos locais do aparelho, lidos pelo `expo-file-system`.
const mockLocalFiles = new Map();
jest.mock("expo-file-system", () => ({
  File: class {
    constructor(uri) {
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

const { apiRequest } = require("../http/client");
const {
  UPLOAD_TIMEOUT_MS,
  readFileContent,
  searchFiles,
  uploadFileContent,
  uploadImage,
} = require("../files/files-service.api");
const { normalizeImageContentType } = require("../files/file-rules");

const UPLOAD_URL = "https://armazenamento/1";
const URI = "file:///foto.jpg";

function mockLocalFile({ type = "", size = 2048 } = {}) {
  const bytes = new Uint8Array(size).fill(7);
  mockLocalFiles.set(URI, { type, bytes });
  return bytes;
}

beforeEach(() => {
  mockLocalFiles.clear();
  apiRequest.mockReset();
  apiRequest.mockResolvedValue({ fileId: "file-1", uploadUrl: UPLOAD_URL });
  global.fetch = jest.fn(() => Promise.resolve({ ok: true, status: 200 }));
});

describe("files-service.api uploadImage", () => {
  it.each([
    ["image/jpg", "image/jpeg"],
    ["IMAGE/PNG", "image/png"],
    [" image/webp ", "image/webp"],
  ])("normaliza %s para %s", (informed, expected) => {
    expect(normalizeImageContentType(informed)).toBe(expected);
  });

  it("envia o tipo normalizado no `POST /files` e no binário", async () => {
    mockLocalFile();

    await expect(
      uploadImage({ uri: URI, contentType: "image/jpg", sizeBytes: 2048 }),
    ).resolves.toEqual({ fileId: "file-1" });

    expect(apiRequest).toHaveBeenCalledWith(
      "/files",
      expect.objectContaining({
        body: expect.objectContaining({ contentType: "image/jpeg" }),
      }),
    );
    expect(global.fetch).toHaveBeenLastCalledWith(
      UPLOAD_URL,
      expect.objectContaining({ headers: { "Content-Type": "image/jpeg" } }),
    );
  });

  it("usa purpose general por padrão e repassa o profilePhoto da foto de perfil", async () => {
    mockLocalFile();

    await uploadImage({ uri: URI, contentType: "image/jpeg" });
    await uploadImage({ uri: URI, contentType: "image/jpeg", purpose: "profilePhoto" });

    expect(apiRequest.mock.calls.map(([, options]) => options.body.purpose)).toEqual([
      "general",
      "profilePhoto",
    ]);
  });

  it("declara o tamanho lido e envia os mesmos bytes, não o tamanho do seletor", async () => {
    const bytes = mockLocalFile({ size: 3210 });

    await uploadImage({ uri: URI, contentType: "image/jpeg", sizeBytes: 14 });

    expect(apiRequest.mock.calls[0][1].body.sizeBytes).toBe(3210);
    expect(global.fetch).toHaveBeenCalledTimes(1);
    expect(global.fetch).toHaveBeenCalledWith(UPLOAD_URL, {
      method: "PUT",
      headers: { "Content-Type": "image/jpeg" },
      body: bytes,
      signal: expect.any(Object),
    });
  });

  it("usa o tipo do próprio arquivo quando o seletor informa vazio", async () => {
    mockLocalFile({ type: "image/png" });

    await uploadImage({ uri: URI, contentType: "", sizeBytes: 2048 });

    expect(apiRequest.mock.calls[0][1].body.contentType).toBe("image/png");
    expect(global.fetch.mock.calls[0][1].headers).toEqual({ "Content-Type": "image/png" });
  });

  it("recusa tipo vazio ou não aceito sem criar o registro", async () => {
    mockLocalFile({ type: "" });

    await expect(uploadImage({ uri: URI, sizeBytes: 2048 })).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "contentType" },
    });
    expect(apiRequest).not.toHaveBeenCalled();
  });

  it.each([
    ["inexistente", () => {}],
    ["vazio", () => mockLocalFile({ size: 0 })],
    [
      "com erro na leitura",
      () => mockLocalFiles.set(URI, { type: "image/jpeg", readError: new Error("File not found") }),
    ],
  ])(
    "com arquivo %s, recusa com FILE_READ_FAILED sem `POST /files` nem envio",
    async (_, arrange) => {
      arrange();

      await expect(
        uploadImage({ uri: URI, contentType: "image/jpeg", sizeBytes: 2048 }),
      ).rejects.toMatchObject({ status: 0, code: "FILE_READ_FAILED" });
      expect(apiRequest).not.toHaveBeenCalled();
      expect(global.fetch).not.toHaveBeenCalled();
    },
  );

  it("armazenamento que não responde vira REQUEST_TIMEOUT depois do limite", async () => {
    jest.useFakeTimers();
    try {
      mockLocalFile();
      global.fetch.mockImplementationOnce(
        (_, { signal }) =>
          new Promise((_resolve, reject) => {
            signal.addEventListener("abort", () => {
              const abort = new Error("Aborted");
              abort.name = "AbortError";
              reject(abort);
            });
          }),
      );

      const upload = uploadImage({ uri: URI, contentType: "image/jpeg" });
      const assertion = expect(upload).rejects.toMatchObject({
        status: 0,
        code: "REQUEST_TIMEOUT",
      });
      await jest.advanceTimersByTimeAsync(UPLOAD_TIMEOUT_MS);
      await assertion;
    } finally {
      jest.useRealTimers();
    }
  });

  it("recusa do armazenamento vira FILE_UPLOAD_FAILED", async () => {
    mockLocalFile();
    global.fetch.mockResolvedValueOnce({ ok: false, status: 403 });

    await expect(uploadImage({ uri: URI, contentType: "image/jpeg" })).rejects.toMatchObject({
      status: 403,
      code: "FILE_UPLOAD_FAILED",
    });
  });
});

describe("files-service.api envio pelas telas de Arquivos", () => {
  it("o tamanho declarado é o dos bytes lidos, não o do seletor", async () => {
    const bytes = mockLocalFile({ size: 5000 });

    await expect(readFileContent({ uri: URI, sizeBytes: 14 })).resolves.toEqual({
      content: { body: bytes, size: 5000, type: "" },
      sizeBytes: 5000,
    });
  });

  it("envia o conteúdo lido com o `Content-Type` informado", async () => {
    const bytes = mockLocalFile();
    const { content } = await readFileContent({ uri: URI });

    await uploadFileContent({ uploadUrl: UPLOAD_URL, content, contentType: "image/heic" });

    expect(global.fetch).toHaveBeenCalledWith(UPLOAD_URL, {
      method: "PUT",
      headers: { "Content-Type": "image/heic" },
      body: bytes,
      signal: expect.any(Object),
    });
  });
});

describe("sendFile com a API real (telas de Arquivos)", () => {
  const { sendFile } = require("../files/files-service");
  const previousMode = process.env.EXPO_PUBLIC_USE_MOCKS;

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    apiRequest.mockResolvedValue({
      fileId: "file-1",
      status: "quarantined",
      uploadUrl: UPLOAD_URL,
      uploadUrlExpiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString(),
    });
  });

  afterAll(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = previousMode;
  });

  it("declara no `createFile` o tamanho lido e envia o mesmo `Content-Type`", async () => {
    const bytes = mockLocalFile({ size: 4096 });

    await expect(
      sendFile({ uri: URI, name: "Fachada", contentType: "image/png", sizeBytes: 14 }, {}),
    ).resolves.toEqual({ fileId: "file-1", status: "quarantined" });

    const created = apiRequest.mock.calls[0][1].body;
    expect(created).toMatchObject({ contentType: "image/png", sizeBytes: 4096 });
    expect(global.fetch).toHaveBeenCalledWith(UPLOAD_URL, {
      method: "PUT",
      headers: { "Content-Type": created.contentType },
      body: bytes,
      signal: expect.any(Object),
    });
  });

  it("leitura que falha não chama o `createFile` nem o envio", async () => {
    await expect(
      sendFile({ uri: URI, name: "Fachada", contentType: "image/png", sizeBytes: 2048 }, {}),
    ).rejects.toMatchObject({ code: "FILE_READ_FAILED" });
    expect(apiRequest).not.toHaveBeenCalled();
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it("leitura que falha mantém o registro anterior reaproveitável", async () => {
    const pendingUpload = {
      fileId: "file-antigo",
      status: "quarantined",
      uploadUrl: UPLOAD_URL,
      uploadUrlExpiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString(),
    };

    const error = await sendFile(
      { uri: URI, name: "Fachada", contentType: "image/png" },
      {},
      { pendingUpload },
    ).catch((caught) => caught);

    expect(error).toMatchObject({ code: "FILE_READ_FAILED", pendingUpload });
    expect(apiRequest).not.toHaveBeenCalled();
  });
});

describe("files-service.api searchFiles", () => {
  it("leva a carga de 10, os filtros e a ordem ao `GET /files` (TASK-ARQ-008)", async () => {
    apiRequest.mockResolvedValue({ items: [], pagination: {} });

    await searchFiles({
      page: 2,
      pageSize: 10,
      search: " fachada ",
      contentType: "image/png",
      uploadedById: "",
      sortBy: "name",
      sortOrder: "asc",
    });

    expect(apiRequest).toHaveBeenCalledWith(
      "/files?page=2&pageSize=10&search=fachada&contentType=image%2Fpng&sortBy=name&sortOrder=asc",
      { authenticated: true },
    );
  });
});
