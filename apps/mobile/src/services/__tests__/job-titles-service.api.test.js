// Chamada da API real de `listJobTitles` (SPEC-007, D1 e D5): caminho sem o
// prefixo, que o cliente acrescenta, e query do contrato
// `estrutura-organizacional.openapi.yaml`.
jest.mock("../http/client", () => ({ apiRequest: jest.fn() }));

const { apiRequest } = require("../http/client");
const api = require("../job-titles/job-titles-service.api");

beforeEach(() => {
  apiRequest.mockReset();
  apiRequest.mockResolvedValue({ items: [], pagination: {} });
});

describe("listJobTitles (API)", () => {
  it("envia `status`, `sortBy`, `sortOrder`, `page` e `pageSize` da lista de cargos", async () => {
    await api.listJobTitles({
      page: 2,
      pageSize: 10,
      search: " rec ",
      status: "all",
      sortBy: "name",
      sortOrder: "asc",
    });

    expect(apiRequest).toHaveBeenCalledWith(
      "/job-titles?page=2&pageSize=10&sortBy=name&sortOrder=asc&status=all&search=rec",
      { authenticated: true },
    );
  });

  it.each(["active", "inactive"])("envia `status=%s` quando informado", async (status) => {
    await api.listJobTitles({ status });

    expect(apiRequest.mock.calls[0][0]).toBe(`/job-titles?page=1&status=${status}`);
  });

  it("não envia `status` sem valor de quem chama, nem `search` vazio", async () => {
    await api.listJobTitles({ pageSize: 1, search: "   " });

    expect(apiRequest).toHaveBeenCalledWith("/job-titles?page=1&pageSize=1", {
      authenticated: true,
    });
  });
});
