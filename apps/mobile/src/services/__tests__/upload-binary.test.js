// Envio do binário pela URL assinada, com o andamento em bytes (SPEC-001, T034;
// FR-008; pesquisa R13): no Android e no iOS pelo `File.createUploadTask` do
// `expo-file-system`; na web pelo `XMLHttpRequest`.
const mockLocalFiles = new Map();
const mockUploads = [];

jest.mock("expo-file-system", () => ({
  UploadType: { BINARY_CONTENT: 0, MULTIPART: 1 },
  File: class {
    constructor(uri) {
      if (uri === "invalida") throw new Error("URI inválida");
      this.uri = uri;
      this.entry = mockLocalFiles.get(uri);
      this.exists = Boolean(this.entry);
      this.size = this.entry?.size ?? 0;
    }

    createUploadTask(url, options) {
      const upload = { file: this, url, options, behavior: this.entry.upload };
      mockUploads.push(upload);
      return {
        uploadAsync: () => upload.behavior(upload),
      };
    }
  },
}));

// No Jest, `./local-file` resolve para a versão nativa; na web, o Metro escolhe
// `local-file.web.js`, que é a que `upload-binary.web.js` usa de fato.
jest.mock("../files/local-file", () => jest.requireActual("../files/local-file.web"));

const nativeBinary = require("../files/upload-binary");
const webBinary = require("../files/upload-binary.web");

const UPLOAD_URL = "https://armazenamento.local/arquivos/f-1?assinatura=x";

function rejectOnAbort({ options }) {
  return new Promise((_, reject) => {
    options.signal.addEventListener("abort", () => reject(new Error("aborted")));
  });
}

beforeEach(() => {
  mockLocalFiles.clear();
  mockUploads.length = 0;
});

afterEach(() => {
  jest.useRealTimers();
});

describe("upload-binary (Android e iOS)", () => {
  it("envia o arquivo direto do disco por PUT, com o tipo declarado e o andamento", async () => {
    mockLocalFiles.set("file:///contrato.pdf", {
      size: 3000,
      upload: async ({ options }) => {
        options.onProgress({ bytesSent: 1000, totalBytes: 3000 });
        options.onProgress({ bytesSent: 3000, totalBytes: 3000 });
        return { status: 200, body: "", headers: {} };
      },
    });
    const onProgress = jest.fn();

    await expect(
      nativeBinary.uploadBinary({
        uploadUrl: UPLOAD_URL,
        uri: "file:///contrato.pdf",
        contentType: "application/pdf",
        onProgress,
      }),
    ).resolves.toBeUndefined();

    expect(mockUploads).toHaveLength(1);
    expect(mockUploads[0].url).toBe(UPLOAD_URL);
    expect(mockUploads[0].options).toMatchObject({
      httpMethod: "PUT",
      uploadType: 0,
      headers: { "Content-Type": "application/pdf" },
    });
    expect(onProgress.mock.calls).toEqual([
      [{ sentBytes: 1000, totalBytes: 3000 }],
      [{ sentBytes: 3000, totalBytes: 3000 }],
    ]);
  });

  it("resposta fora de 2xx é FILE_UPLOAD_FAILED, com o status do armazenamento", async () => {
    mockLocalFiles.set("file:///foto.jpg", {
      size: 10,
      upload: async () => ({ status: 403, body: "<Error/>", headers: {} }),
    });

    await expect(
      nativeBinary.uploadBinary({
        uploadUrl: UPLOAD_URL,
        uri: "file:///foto.jpg",
        contentType: "image/jpeg",
      }),
    ).rejects.toMatchObject({ code: "FILE_UPLOAD_FAILED", status: 403 });
  });

  it("falha de conexão é NETWORK_ERROR", async () => {
    mockLocalFiles.set("file:///foto.jpg", {
      size: 10,
      upload: async () => {
        throw new Error("The Internet connection appears to be offline.");
      },
    });

    await expect(
      nativeBinary.uploadBinary({
        uploadUrl: UPLOAD_URL,
        uri: "file:///foto.jpg",
        contentType: "image/jpeg",
      }),
    ).rejects.toMatchObject({ code: "NETWORK_ERROR", status: 0 });
  });

  it("o cancelamento de quem enviou é UPLOAD_CANCELED", async () => {
    mockLocalFiles.set("file:///foto.jpg", { size: 10, upload: rejectOnAbort });
    const controller = new AbortController();

    const sending = nativeBinary.uploadBinary({
      uploadUrl: UPLOAD_URL,
      uri: "file:///foto.jpg",
      contentType: "image/jpeg",
      signal: controller.signal,
    });
    controller.abort();

    await expect(sending).rejects.toMatchObject({ code: "UPLOAD_CANCELED" });
  });

  it("o andamento reinicia o prazo, e 60 s parado é REQUEST_TIMEOUT", async () => {
    jest.useFakeTimers();
    mockLocalFiles.set("file:///audio.m4a", { size: 10, upload: rejectOnAbort });

    const sending = nativeBinary.uploadBinary({
      uploadUrl: UPLOAD_URL,
      uri: "file:///audio.m4a",
      contentType: "audio/mp4",
    });
    const outcome = expect(sending).rejects.toMatchObject({ code: "REQUEST_TIMEOUT" });
    const { options } = mockUploads[0];
    const almost = nativeBinary.UPLOAD_STALL_TIMEOUT_MS - 1000;

    jest.advanceTimersByTime(almost);
    options.onProgress({ bytesSent: 5, totalBytes: 10 });
    // Um envio lento, mas andando, não é interrompido: o prazo conta a falta de
    // andamento, e não a duração total.
    jest.advanceTimersByTime(almost);
    expect(options.signal.aborted).toBe(false);

    jest.advanceTimersByTime(1000);
    await outcome;
  });

  it("sinal já cancelado não começa o envio", async () => {
    mockLocalFiles.set("file:///foto.jpg", { size: 10, upload: async () => ({ status: 200 }) });
    const controller = new AbortController();
    controller.abort();

    await expect(
      nativeBinary.uploadBinary({
        uploadUrl: UPLOAD_URL,
        uri: "file:///foto.jpg",
        contentType: "image/jpeg",
        signal: controller.signal,
      }),
    ).rejects.toMatchObject({ code: "UPLOAD_CANCELED" });
    expect(mockUploads).toHaveLength(0);
  });

  it("arquivo que não existe é FILE_READ_FAILED, sem chegar ao envio", async () => {
    await expect(
      nativeBinary.uploadBinary({
        uploadUrl: UPLOAD_URL,
        uri: "file:///sumiu.pdf",
        contentType: "application/pdf",
      }),
    ).rejects.toMatchObject({ code: "FILE_READ_FAILED" });
    await expect(
      nativeBinary.uploadBinary({ uploadUrl: UPLOAD_URL, uri: "invalida", contentType: "text/plain" }),
    ).rejects.toMatchObject({ code: "FILE_READ_FAILED" });
    expect(mockUploads).toHaveLength(0);
  });

  it("lê o tamanho do arquivo sem ler o conteúdo", async () => {
    mockLocalFiles.set("file:///contrato.pdf", { size: 2048 });
    mockLocalFiles.set("file:///vazio.txt", { size: 0 });

    await expect(nativeBinary.readUploadFileSize("file:///contrato.pdf")).resolves.toBe(2048);
    await expect(nativeBinary.readUploadFileSize("file:///vazio.txt")).resolves.toBeNull();
    await expect(nativeBinary.readUploadFileSize("file:///sumiu.pdf")).resolves.toBeNull();
    await expect(nativeBinary.readUploadFileSize("invalida")).resolves.toBeNull();
  });
});

describe("upload-binary.web", () => {
  const originalFetch = global.fetch;
  const originalXhr = global.XMLHttpRequest;
  const requests = [];

  class FakeXhr {
    constructor() {
      this.headers = {};
      this.upload = {};
      this.status = 0;
      requests.push(this);
    }

    open(method, url) {
      this.method = method;
      this.url = url;
    }

    setRequestHeader(name, value) {
      this.headers[name] = value;
    }

    send(body) {
      this.body = body;
    }

    abort() {
      this.onabort?.();
    }

    respond(status) {
      this.status = status;
      this.onload?.();
    }
  }

  const blob = { size: 3000, type: "application/pdf" };

  async function waitForRequest() {
    for (let attempt = 0; attempt < 20 && requests.length === 0; attempt += 1) {
      await Promise.resolve();
    }
    return requests[0];
  }

  beforeEach(() => {
    requests.length = 0;
    global.fetch = jest.fn(async () => ({ ok: true, status: 200, blob: async () => blob }));
    global.XMLHttpRequest = FakeXhr;
  });

  afterEach(() => {
    global.fetch = originalFetch;
    global.XMLHttpRequest = originalXhr;
  });

  function send(options = {}) {
    return webBinary.uploadBinary({
      uploadUrl: UPLOAD_URL,
      uri: "blob:contrato",
      contentType: "application/pdf",
      ...options,
    });
  }

  it("envia por PUT com o tipo declarado e informa o andamento", async () => {
    const onProgress = jest.fn();
    const sending = send({ onProgress });
    const request = await waitForRequest();

    expect(request.method).toBe("PUT");
    expect(request.url).toBe(UPLOAD_URL);
    expect(request.headers).toEqual({ "Content-Type": "application/pdf" });
    expect(request.body).toBe(blob);

    request.upload.onprogress({ loaded: 1500, total: 3000 });
    request.upload.onprogress({ loaded: 3000, total: 0 });
    request.respond(200);

    await expect(sending).resolves.toBeUndefined();
    expect(onProgress.mock.calls).toEqual([
      [{ sentBytes: 1500, totalBytes: 3000 }],
      [{ sentBytes: 3000, totalBytes: 3000 }],
    ]);
  });

  it("resposta fora de 2xx é FILE_UPLOAD_FAILED, com o status do armazenamento", async () => {
    const sending = send();
    (await waitForRequest()).respond(403);

    await expect(sending).rejects.toMatchObject({ code: "FILE_UPLOAD_FAILED", status: 403 });
  });

  it("falha de conexão é NETWORK_ERROR", async () => {
    const sending = send();
    (await waitForRequest()).onerror();

    await expect(sending).rejects.toMatchObject({ code: "NETWORK_ERROR" });
  });

  it("o cancelamento de quem enviou é UPLOAD_CANCELED", async () => {
    const controller = new AbortController();
    const sending = send({ signal: controller.signal });
    await waitForRequest();
    controller.abort();

    await expect(sending).rejects.toMatchObject({ code: "UPLOAD_CANCELED" });
  });

  it("o andamento reinicia o prazo, e 60 s parado é REQUEST_TIMEOUT", async () => {
    jest.useFakeTimers();
    const sending = send();
    const outcome = expect(sending).rejects.toMatchObject({ code: "REQUEST_TIMEOUT" });
    const request = await waitForRequest();
    const almost = webBinary.UPLOAD_STALL_TIMEOUT_MS - 1000;
    let aborted = false;
    const abort = request.abort.bind(request);
    request.abort = () => {
      aborted = true;
      abort();
    };

    jest.advanceTimersByTime(almost);
    request.upload.onprogress({ loaded: 100, total: 3000 });
    jest.advanceTimersByTime(almost);
    expect(aborted).toBe(false);

    jest.advanceTimersByTime(1000);
    await outcome;
  });

  it("sinal já cancelado não começa o envio", async () => {
    const controller = new AbortController();
    controller.abort();

    await expect(send({ signal: controller.signal })).rejects.toMatchObject({
      code: "UPLOAD_CANCELED",
    });
    expect(requests).toHaveLength(0);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it("leitura do arquivo que falha é FILE_READ_FAILED, sem chegar ao envio", async () => {
    global.fetch = jest.fn(async () => ({ ok: false, status: 404, blob: async () => blob }));

    await expect(send()).rejects.toMatchObject({ code: "FILE_READ_FAILED" });
    expect(requests).toHaveLength(0);
    await expect(webBinary.readUploadFileSize("blob:contrato")).resolves.toBeNull();
  });
});
