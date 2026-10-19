// Envio de imagem pela API real do Serviço de Arquivos (`createFile`, ADR-015):
// o tipo vai na grafia de `FileContentType` ou nem sai do aparelho.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const { uploadImage } = require("../files/files-service.api");
const { normalizeImageContentType } = require("../files/file-rules");

function mockLocalFile({ type = "", size = 2048 } = {}) {
  const blob = { type, size };

  global.fetch = jest.fn((url) =>
    Promise.resolve(
      url === "file:///foto.jpg"
        ? { blob: () => Promise.resolve(blob) }
        : { ok: true, status: 200 },
    ),
  );
}

beforeEach(() => {
  apiRequest.mockReset();
  apiRequest.mockResolvedValue({ fileId: "file-1", uploadUrl: "https://armazenamento/1" });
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
      uploadImage({ uri: "file:///foto.jpg", contentType: "image/jpg", sizeBytes: 2048 }),
    ).resolves.toEqual({ fileId: "file-1" });

    expect(apiRequest).toHaveBeenCalledWith(
      "/files",
      expect.objectContaining({
        body: expect.objectContaining({ contentType: "image/jpeg" }),
      }),
    );
    expect(global.fetch).toHaveBeenLastCalledWith(
      "https://armazenamento/1",
      expect.objectContaining({ headers: { "Content-Type": "image/jpeg" } }),
    );
  });

  it("usa o tipo do próprio arquivo quando o seletor informa vazio", async () => {
    mockLocalFile({ type: "image/png" });

    await uploadImage({ uri: "file:///foto.jpg", contentType: "", sizeBytes: 2048 });

    expect(apiRequest.mock.calls[0][1].body.contentType).toBe("image/png");
  });

  it("recusa tipo vazio ou não aceito sem criar o registro", async () => {
    mockLocalFile({ type: "" });

    await expect(
      uploadImage({ uri: "file:///foto.jpg", sizeBytes: 2048 }),
    ).rejects.toMatchObject({
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "contentType" },
    });
    expect(apiRequest).not.toHaveBeenCalled();
  });
});
