// Entrega ao usuário do arquivo recebido na resposta (ADR-018, TASK-ORG-006):
// grava os bytes sem conversão e não navega até a rota da API.
const mockWrites = [];

jest.mock("expo-file-system", () => ({
  Paths: { cache: "cache://" },
  File: class {
    constructor(directory, name) {
      this.name = name;
      this.uri = `${directory}${name}`;
      this.exists = false;
    }

    create() {
      this.exists = true;
    }

    delete() {
      this.exists = false;
    }

    write(content) {
      mockWrites.push({ uri: this.uri, content });
    }
  },
}));
jest.mock("expo-sharing", () => ({
  isAvailableAsync: jest.fn(async () => true),
  shareAsync: jest.fn(async () => undefined),
}));

const Sharing = require("expo-sharing");
const native = require("../files/deliver-file");
const web = require("../files/deliver-file.web");
const { safeFileName } = require("../files/safe-file-name");

const BYTES = Uint8Array.from([0xef, 0xbb, 0xbf, 0x41]);

beforeEach(() => {
  mockWrites.length = 0;
  Sharing.isAvailableAsync.mockClear();
  Sharing.shareAsync.mockClear();
});

describe("deliverFile no Android e no iOS", () => {
  it("grava os bytes crus no cache e abre o compartilhamento como CSV", async () => {
    await native.deliverFile({
      bytes: BYTES,
      fileName: "relatorio-setores.csv",
      mimeType: "text/csv",
      uti: "public.comma-separated-values-text",
      dialogTitle: "Relatório de setores",
    });

    expect(mockWrites).toEqual([{ uri: "cache://relatorio-setores.csv", content: BYTES }]);
    expect(Sharing.shareAsync).toHaveBeenCalledWith("cache://relatorio-setores.csv", {
      mimeType: "text/csv",
      UTI: "public.comma-separated-values-text",
      dialogTitle: "Relatório de setores",
    });
  });

  it("falha sem gravar quando o aparelho não compartilha arquivos", async () => {
    Sharing.isAvailableAsync.mockResolvedValueOnce(false);

    await expect(
      native.deliverFile({ bytes: BYTES, fileName: "r.csv", mimeType: "text/csv" }),
    ).rejects.toBeInstanceOf(native.FileDeliveryUnavailableError);
    expect(mockWrites).toEqual([]);
  });
});

describe("deliverFile na web", () => {
  const originalDocument = global.document;
  const originalUrl = global.URL;

  afterEach(() => {
    global.document = originalDocument;
    global.URL = originalUrl;
  });

  it("salva por um Blob local, sem navegar até a API", async () => {
    jest.useFakeTimers();
    const link = { click: jest.fn(), remove: jest.fn(), style: {} };
    global.document = {
      createElement: jest.fn(() => link),
      body: { appendChild: jest.fn() },
    };
    global.URL = {
      createObjectURL: jest.fn(() => "blob:local-1"),
      revokeObjectURL: jest.fn(),
    };

    await web.deliverFile({ bytes: BYTES, fileName: "r.csv", mimeType: "text/csv" });

    const [blob] = global.URL.createObjectURL.mock.calls[0];
    expect(blob.type).toBe("text/csv");
    expect(blob.size).toBe(BYTES.length);
    expect(link.href).toBe("blob:local-1");
    expect(link.download).toBe("r.csv");
    expect(link.click).toHaveBeenCalled();

    jest.runAllTimers();
    expect(global.URL.revokeObjectURL).toHaveBeenCalledWith("blob:local-1");
    jest.useRealTimers();
  });
});

describe("safeFileName", () => {
  it("fica com o último segmento, sem caracteres recusados", () => {
    expect(safeFileName("../../etc/relatorio.csv")).toBe("relatorio.csv");
    expect(safeFileName('a:b"c?.csv')).toBe("abc.csv");
    expect(safeFileName("")).toBe("arquivo");
  });
});
