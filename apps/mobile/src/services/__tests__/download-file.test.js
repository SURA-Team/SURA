// Download do conteúdo para a memória pela URL assinada (SPEC-001, pesquisa R10).
jest.mock("@/services/files/local-file", () => ({
  readLocalFile: jest.fn(async () => ({ body: new Uint8Array([1, 2, 3]) })),
}));

const { readLocalFile } = require("@/services/files/local-file");
const { DOWNLOAD_TIMEOUT_MS, downloadFileBytes } = require("@/services/files/download-file");

const URL = "https://armazenamento.exemplo/arquivo.pdf?assinatura=abc";

beforeEach(() => {
  global.fetch = jest.fn();
  readLocalFile.mockClear();
});

afterEach(() => {
  jest.useRealTimers();
  delete global.fetch;
});

describe("downloadFileBytes", () => {
  it("baixa sem cache e sem credenciais, e devolve os bytes", async () => {
    fetch.mockResolvedValue({ ok: true, arrayBuffer: async () => new Uint8Array([4, 5]).buffer });

    await expect(downloadFileBytes(URL)).resolves.toEqual(new Uint8Array([4, 5]));
    expect(fetch).toHaveBeenCalledWith(URL, {
      cache: "no-store",
      credentials: "omit",
      signal: expect.any(Object),
    });
    // A URL já traz a autorização: nenhum cabeçalho com o access token.
    expect(fetch.mock.calls[0][1].headers).toBeUndefined();
  });

  it("recusa a resposta com erro, como a URL vencida", async () => {
    fetch.mockResolvedValue({ ok: false, status: 403 });

    await expect(downloadFileBytes(URL)).rejects.toMatchObject({
      status: 403,
      code: "FILE_DOWNLOAD_FAILED",
    });
  });

  it("traduz a falha de rede", async () => {
    fetch.mockRejectedValue(new TypeError("Network request failed"));

    await expect(downloadFileBytes(URL)).rejects.toMatchObject({ status: 0, code: "NETWORK_ERROR" });
  });

  it("desiste depois do prazo", async () => {
    jest.useFakeTimers();
    fetch.mockImplementation(
      (url, { signal }) =>
        new Promise((resolve, reject) => {
          signal.addEventListener("abort", () =>
            reject(Object.assign(new Error("abortado"), { name: "AbortError" })),
          );
        }),
    );

    const result = downloadFileBytes(URL);
    jest.advanceTimersByTime(DOWNLOAD_TIMEOUT_MS);

    await expect(result).rejects.toMatchObject({ code: "REQUEST_TIMEOUT" });
  });

  it("interrompe quando quem pediu desiste", async () => {
    const controller = new AbortController();
    let received;
    fetch.mockImplementation((url, { signal }) => {
      received = signal;
      return new Promise(() => {});
    });

    downloadFileBytes(URL, { signal: controller.signal });
    controller.abort();

    expect(received.aborted).toBe(true);
  });

  it("lê do aparelho o arquivo local do modo mock", async () => {
    await expect(downloadFileBytes("file:///cache/manual.pdf")).resolves.toEqual(
      new Uint8Array([1, 2, 3]),
    );
    expect(readLocalFile).toHaveBeenCalledWith("file:///cache/manual.pdf");
    expect(fetch).not.toHaveBeenCalled();
  });
});
