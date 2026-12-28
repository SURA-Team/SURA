// Chamadas da API real do histórico (SPEC-012, T035; cenários 2.1, 2.2 e 2.6):
// caminho sem o prefixo, que o cliente acrescenta, filtros na query e a
// exportação como arquivo, do contrato `estrutura-organizacional.openapi.yaml`.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../history/history-service.api");

const PAGE = { items: [], pagination: { page: 1, pageSize: 10, totalItems: 0, totalPages: 1 } };

beforeEach(() => {
  apiRequest.mockReset();
  apiRequest.mockResolvedValue(PAGE);
});

describe("history-service.api", () => {
  it.each([
    ["listPropertyHistory", ["p 1"], "/properties/p%201/history"],
    ["listSectorHistory", ["s/1"], "/sectors/s%2F1/history"],
    ["listJobTitleHistory", ["c1"], "/job-titles/c1/history"],
    ["listPropertySectorHistory", ["p 1", "s/1"], "/properties/p%201/sectors/s%2F1/history"],
  ])("%s consulta o endereço do contrato, autenticada", async (operation, ids, path) => {
    await expect(api[operation](...ids, { page: 2, pageSize: 10 })).resolves.toBe(PAGE);
    expect(apiRequest).toHaveBeenCalledWith(`${path}?page=2&pageSize=10`, { authenticated: true });
  });

  it("repete `action` para mais de um tipo e envia o período em UTC", async () => {
    await api.listPropertyHistory("p1", {
      page: 1,
      pageSize: 10,
      occurredFrom: "2026-11-01T03:00:00.000Z",
      occurredTo: "2026-12-01T02:59:59.999Z",
      actions: ["updated", "linksChanged"],
    });

    const [path] = apiRequest.mock.calls[0];
    const params = new URLSearchParams(path.split("?")[1]);
    expect(params.getAll("action")).toEqual(["updated", "linksChanged"]);
    expect(params.get("occurredFrom")).toBe("2026-11-01T03:00:00.000Z");
    expect(params.get("occurredTo")).toBe("2026-12-01T02:59:59.999Z");
  });

  it("sem filtros nem página, o endereço vai sem query; só com ação, ela começa em `?`", async () => {
    await api.listSectorHistory("s1");
    await api.listSectorHistory("s1", { actions: ["created"] });

    expect(apiRequest.mock.calls.map(([path]) => path)).toEqual([
      "/sectors/s1/history",
      "/sectors/s1/history?action=created",
    ]);
  });

  it("exporta como arquivo, com os filtros e sem a página", async () => {
    const file = { bytes: new Uint8Array([1]), contentType: "text/csv", fileName: "a.csv" };
    apiRequest.mockResolvedValue(file);

    await expect(
      api.exportPropertySectorHistory("p1", "s1", {
        page: 3,
        pageSize: 10,
        occurredFrom: "2026-11-01T03:00:00.000Z",
        actions: ["managersChanged"],
      }),
    ).resolves.toBe(file);

    expect(apiRequest).toHaveBeenCalledWith(
      "/properties/p1/sectors/s1/history/export?occurredFrom=2026-11-01T03%3A00%3A00.000Z&action=managersChanged",
      expect.objectContaining({
        authenticated: true,
        responseType: "file",
        accept: "text/csv, application/json",
        timeoutMs: expect.any(Number),
      }),
    );
  });

  it("repassa a falha do servidor, para a tela escolher o estado", async () => {
    const error = Object.assign(new Error("indisponível"), {
      status: 503,
      code: "SERVICE_UNAVAILABLE",
    });
    apiRequest.mockRejectedValue(error);

    await expect(api.listJobTitleHistory("c1", {})).rejects.toBe(error);
  });
});
