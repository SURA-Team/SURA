// Envio pela API real do Serviço de Arquivos (`createFile`, ADR-015): o tipo vai
// na grafia de `FileContentType` ou nem sai do aparelho, e o que vai ao
// armazenamento é o conteúdo realmente lido, com o tamanho e o `Content-Type`
// declarados no `createFile` (TASK-ARQ-007).
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

// Envio do binário com andamento (`upload-binary.js`), simulado aqui; o próprio
// módulo tem teste em `upload-binary.test.js`.
const mockUploadBinary = jest.fn();
jest.mock("../files/upload-binary", () => ({
  readUploadFileSize: async (uri) => mockLocalFiles.get(uri)?.bytes.byteLength ?? null,
  uploadBinary: (options) => mockUploadBinary(options),
}));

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
  completeFileUpload,
  getFileReadUrls,
  getFileUploadPolicy,
  getFileUploaderOptions,
  renewFileUploadUrl,
  searchFiles,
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

    const created = apiRequest.mock.calls.filter(([path]) => path === "/files");
    expect(created.map(([, options]) => options.body.purpose)).toEqual([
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

describe("files-service.api uploadImage confirma o envio (SPEC-001, R1)", () => {
  it("chama `completeFileUpload` depois do binário", async () => {
    mockLocalFile();

    await uploadImage({ uri: URI, contentType: "image/jpeg", purpose: "propertyPhoto" });

    expect(apiRequest.mock.calls.map(([path, options]) => [path, options.method])).toEqual([
      ["/files", "POST"],
      ["/files/file-1/upload-completion", "POST"],
    ]);
    expect(apiRequest.mock.calls[0][1].body.purpose).toBe("propertyPhoto");
  });

  it("falha no binário não confirma o envio", async () => {
    mockLocalFile();
    global.fetch = jest.fn(() => Promise.resolve({ ok: false, status: 403 }));

    await expect(uploadImage({ uri: URI, contentType: "image/jpeg" })).rejects.toMatchObject({
      code: "FILE_UPLOAD_FAILED",
    });
    expect(apiRequest).toHaveBeenCalledTimes(1);
  });
});

describe("files-service.api operações novas (SPEC-001)", () => {
  it("lê a política e a normaliza", async () => {
    apiRequest.mockResolvedValueOnce({
      purposes: [
        {
          purpose: "general",
          types: [{ contentType: "application/pdf", maxSizeBytes: 26214400, extra: 1 }],
        },
      ],
    });

    await expect(getFileUploadPolicy()).resolves.toEqual({
      purposes: [
        { purpose: "general", types: [{ contentType: "application/pdf", maxSizeBytes: 26214400 }] },
      ],
    });
    expect(apiRequest).toHaveBeenCalledWith("/files/upload-policy", { authenticated: true });
  });

  it("confirma, renova a URL, lista quem enviou e pede URLs em lote", async () => {
    apiRequest.mockResolvedValue({ items: [] });

    await completeFileUpload("file 1");
    await renewFileUploadUrl("file-1");
    await getFileUploaderOptions({ page: 2, pageSize: 50 });
    await getFileReadUrls(["file-1", "file-2"]);

    expect(apiRequest.mock.calls).toEqual([
      ["/files/file%201/upload-completion", { method: "POST", authenticated: true }],
      ["/files/file-1/upload-url", { method: "POST", authenticated: true }],
      ["/files/uploaders?page=2&pageSize=50", { authenticated: true }],
      [
        "/files/read-urls",
        { method: "POST", authenticated: true, body: { fileIds: ["file-1", "file-2"] } },
      ],
    ]);
  });
});

describe("sendFile com a API real (telas de Arquivos)", () => {
  const { sendFile } = require("../files/files-service");
  const previousMode = process.env.EXPO_PUBLIC_USE_MOCKS;

  beforeEach(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = "false";
    mockUploadBinary.mockReset();
    mockUploadBinary.mockImplementation(async ({ onProgress }) => {
      onProgress?.({ sentBytes: 4096, totalBytes: 4096 });
    });
    apiRequest.mockImplementation(async (path) =>
      path === "/files"
        ? {
            fileId: "file-1",
            status: "quarantined",
            uploadUrl: UPLOAD_URL,
            uploadUrlExpiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString(),
          }
        : { id: "file-1", status: "quarantined" },
    );
  });

  afterAll(() => {
    process.env.EXPO_PUBLIC_USE_MOCKS = previousMode;
  });

  it("cria com o tamanho do arquivo, envia com andamento e confirma", async () => {
    mockLocalFile({ size: 4096 });
    const progress = [];

    await expect(
      sendFile(
        { uri: URI, name: "Relatório", contentType: "application/pdf", sizeBytes: 14 },
        {},
        { onProgress: (value) => progress.push(value) },
      ),
    ).resolves.toEqual({ fileId: "file-1", status: "quarantined" });

    expect(apiRequest.mock.calls[0][1].body).toMatchObject({
      contentType: "application/pdf",
      sizeBytes: 4096,
    });
    expect(mockUploadBinary).toHaveBeenCalledWith(
      expect.objectContaining({ uploadUrl: UPLOAD_URL, uri: URI, contentType: "application/pdf" }),
    );
    expect(progress).toEqual([{ sentBytes: 4096, totalBytes: 4096 }]);
    expect(apiRequest.mock.calls[1][0]).toBe("/files/file-1/upload-completion");
  });

  it("arquivo sem tamanho legível não chama o `createFile` nem o envio", async () => {
    await expect(
      sendFile({ uri: URI, name: "Fachada", contentType: "image/png", sizeBytes: 2048 }, {}),
    ).rejects.toMatchObject({ code: "FILE_READ_FAILED" });
    expect(apiRequest).not.toHaveBeenCalled();
    expect(mockUploadBinary).not.toHaveBeenCalled();
  });

  it("falha na confirmação guarda o envio para só confirmar de novo", async () => {
    mockLocalFile();
    apiRequest.mockImplementation(async (path) => {
      if (path === "/files") {
        return {
          fileId: "file-1",
          status: "quarantined",
          uploadUrl: UPLOAD_URL,
          uploadUrlExpiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString(),
        };
      }
      throw Object.assign(new Error("rede"), { code: "NETWORK_ERROR" });
    });

    const error = await sendFile(
      { uri: URI, name: "Fachada", contentType: "image/png" },
      {},
    ).catch((caught) => caught);
    expect(error.pendingUpload).toMatchObject({ fileId: "file-1", contentSent: true });

    apiRequest.mockReset();
    apiRequest.mockResolvedValue({ id: "file-1", status: "quarantined" });
    mockUploadBinary.mockClear();
    await sendFile({ uri: URI, name: "Fachada", contentType: "image/png" }, {}, {
      pendingUpload: error.pendingUpload,
    });
    expect(mockUploadBinary).not.toHaveBeenCalled();
    expect(apiRequest.mock.calls.map(([path]) => path)).toEqual([
      "/files/file-1/upload-completion",
    ]);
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
