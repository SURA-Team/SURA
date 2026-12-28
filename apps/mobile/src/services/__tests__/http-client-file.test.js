// Download autenticado de arquivo pelo cliente HTTP (ADR-018, TASK-ORG-006): o
// token vai no cabeçalho `Authorization`, nunca na URL; os bytes chegam crus,
// com o BOM; o erro continua no envelope JSON.
jest.mock("../storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("../auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;

const { apiRequest, fileNameFromContentDisposition } = require("../http/client");

const CSV_BYTES = Uint8Array.from([0xef, 0xbb, 0xbf, 0x53, 0x65, 0x74, 0x6f, 0x72]);

function headersOf(values) {
  const lower = Object.fromEntries(
    Object.entries(values).map(([key, value]) => [key.toLowerCase(), value]),
  );
  return { get: (name) => lower[name.toLowerCase()] ?? null };
}

afterEach(() => {
  delete global.fetch;
});

describe("apiRequest com `responseType: \"file\"`", () => {
  it("envia o Authorization no cabeçalho e devolve os bytes, o tipo e o nome", async () => {
    global.fetch = jest.fn(async () => ({
      ok: true,
      status: 200,
      headers: headersOf({
        "Content-Type": "text/csv; charset=utf-8",
        "Content-Disposition": 'attachment; filename="relatorio-setores-2026-10-20.csv"',
      }),
      arrayBuffer: async () => CSV_BYTES.buffer.slice(0),
      text: async () => {
        throw new Error("o arquivo não deve ser lido como texto");
      },
    }));

    const file = await apiRequest("/sectors/report?type=operational", {
      authenticated: true,
      responseType: "file",
      accept: "text/csv, application/json",
    });

    expect(file).toEqual({
      bytes: CSV_BYTES,
      contentType: "text/csv; charset=utf-8",
      fileName: "relatorio-setores-2026-10-20.csv",
    });

    const [url, init] = global.fetch.mock.calls[0];
    expect(url).toBe(`${API_BASE_URL}/api/v1/sectors/report?type=operational`);
    expect(url).not.toContain("access-1");
    expect(init.headers).toMatchObject({
      Accept: "text/csv, application/json",
      Authorization: "Bearer access-1",
    });
  });

  it("lê o erro do envelope JSON quando a resposta não é de sucesso", async () => {
    global.fetch = jest.fn(async () => ({
      ok: false,
      status: 403,
      headers: headersOf({ "Content-Type": "application/json" }),
      text: async () =>
        JSON.stringify({
          success: false,
          error: {
            code: "FORBIDDEN",
            message: "Você não tem permissão para esta ação.",
            details: { requiredPermission: "structures.sectors.read" },
          },
        }),
    }));

    await expect(
      apiRequest("/sectors/report", { authenticated: true, responseType: "file" }),
    ).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "structures.sectors.read" },
    });
  });
});

describe("fileNameFromContentDisposition", () => {
  it("lê `filename*` codificado, `filename` entre aspas e sem aspas", () => {
    expect(
      fileNameFromContentDisposition("attachment; filename*=UTF-8''relat%C3%B3rio.csv"),
    ).toBe("relatório.csv");
    expect(fileNameFromContentDisposition('attachment; filename="a b.csv"')).toBe("a b.csv");
    expect(fileNameFromContentDisposition("attachment; filename=r.csv")).toBe("r.csv");
  });

  it("devolve `null` sem cabeçalho ou sem nome", () => {
    expect(fileNameFromContentDisposition(null)).toBeNull();
    expect(fileNameFromContentDisposition("attachment")).toBeNull();
  });
});

// SPEC-017, T003: a recusa do autocadastro chega à tela com todos os campos.
describe("apiRequest com erro de validação", () => {
  it("preserva `details.field`, `details.reason` e `details.fields`", async () => {
    const details = {
      field: "phone",
      reason: "invalid_area_code",
      fields: ["phone", "address.postalCode"],
    };
    global.fetch = jest.fn(async () => ({
      ok: false,
      status: 400,
      headers: headersOf({ "Content-Type": "application/json" }),
      text: async () =>
        JSON.stringify({
          success: false,
          error: { code: "VALIDATION_ERROR", message: "Um ou mais campos são inválidos.", details },
        }),
      json: async () => ({
        success: false,
        error: { code: "VALIDATION_ERROR", message: "Um ou mais campos são inválidos.", details },
      }),
    }));

    await expect(
      apiRequest("/users/me/registration", { method: "POST", authenticated: true, body: {} }),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR", details });
  });

  it("preserva o `Retry-After` do limite de recusas por CPF (ADR-057)", async () => {
    global.fetch = jest.fn(async () => ({
      ok: false,
      status: 429,
      headers: headersOf({ "Content-Type": "application/json", "Retry-After": "3600" }),
      text: async () =>
        JSON.stringify({
          success: false,
          error: {
            code: "USER_CPF_ATTEMPTS_EXCEEDED",
            message: "Muitas tentativas com CPF já cadastrado. Tente de novo mais tarde.",
          },
        }),
    }));

    await expect(
      apiRequest("/users/me/registration", { method: "POST", authenticated: true, body: {} }),
    ).rejects.toMatchObject({
      status: 429,
      code: "USER_CPF_ATTEMPTS_EXCEEDED",
      retryAfterSeconds: 3600,
    });
  });

  it("deixa `retryAfterSeconds` de fora sem o cabeçalho", async () => {
    global.fetch = jest.fn(async () => ({
      ok: false,
      status: 503,
      headers: headersOf({ "Content-Type": "application/json" }),
      text: async () => JSON.stringify({ success: false, error: { code: "SERVICE_UNAVAILABLE" } }),
    }));

    const error = await apiRequest("/users/me", { authenticated: true }).catch((caught) => caught);
    expect(error).not.toHaveProperty("retryAfterSeconds");
  });
});
