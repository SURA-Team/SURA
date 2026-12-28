// Carga da página do visualizador de PDF (SPEC-001, T072): o caminho do
// `expo-asset` e a leitura pela rede quando ele falha no Expo Go.
const mockAsset = { uri: "", localUri: null, downloadAsync: jest.fn() };
const mockFileText = jest.fn();
jest.mock("expo-asset", () => ({ Asset: { fromModule: () => mockAsset } }));
jest.mock("expo-file-system", () => ({
  File: class {
    constructor(uri) {
      this.uri = uri;
    }

    text() {
      return mockFileText(this.uri);
    }
  },
}));
jest.mock("../../../../assets/pdf-viewer/viewer.html", () => 1, { virtual: true });

const { loadViewerPage } = require("@/features/files/components/PdfPreview/viewer-page");

describe("loadViewerPage", () => {
  beforeEach(() => {
    mockAsset.uri = "http://10.0.0.1:8081/assets/?unstable_path=viewer.html";
    mockAsset.localUri = null;
    mockAsset.downloadAsync.mockReset();
    mockFileText.mockReset();
    global.fetch = jest.fn();
  });

  it("lê a página guardada pelo expo-asset", async () => {
    mockAsset.downloadAsync.mockImplementation(async () => {
      mockAsset.localUri = "file:///cache/viewer.html";
    });
    mockFileText.mockResolvedValue("<html>local</html>");

    await expect(loadViewerPage()).resolves.toBe("<html>local</html>");
    expect(mockFileText).toHaveBeenCalledWith("file:///cache/viewer.html");
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it("lê a página pela rede quando o expo-asset falha com a página vinda do Metro", async () => {
    mockAsset.downloadAsync.mockRejectedValue(new Error("EISDIR"));
    global.fetch.mockResolvedValue({ ok: true, text: async () => "<html>metro</html>" });

    await expect(loadViewerPage()).resolves.toBe("<html>metro</html>");
    expect(global.fetch).toHaveBeenCalledWith(mockAsset.uri, { cache: "no-store", credentials: "omit" });
  });

  it("repassa a falha quando a página não vem por HTTP", async () => {
    mockAsset.uri = "asset:///viewer.html";
    mockAsset.downloadAsync.mockRejectedValue(new Error("sem página"));

    await expect(loadViewerPage()).rejects.toThrow("sem página");
    expect(global.fetch).not.toHaveBeenCalled();
  });
});
