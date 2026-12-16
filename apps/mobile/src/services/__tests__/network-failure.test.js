// "Sem internet" separada das demais falhas (SPEC-015, research D12).
const { ApiRequestError } = require("../http/errors");
const { isNetworkFailure } = require("../http/network-failure");

describe("isNetworkFailure", () => {
  it.each([
    ["sem conexão", { status: 0, code: "NETWORK_ERROR" }],
    ["tempo esgotado", { status: 0, code: "REQUEST_TIMEOUT" }],
    ["só o código de rede", { status: undefined, code: "NETWORK_ERROR" }],
    ["só o código de tempo esgotado", { status: undefined, code: "REQUEST_TIMEOUT" }],
    ["status 0 sem código", { status: 0 }],
  ])("%s é falha de conexão", (_case, fields) => {
    const error = Object.assign(new ApiRequestError("Falha"), fields);

    expect(isNetworkFailure(error)).toBe(true);
  });

  it.each([
    [503, "SERVICE_UNAVAILABLE"],
    [500, undefined],
    [409, "USER_ALREADY_INACTIVE"],
    [403, "FORBIDDEN"],
    [400, "VALIDATION_ERROR"],
  ])("a resposta %s do servidor não é", (status, code) => {
    expect(isNetworkFailure(new ApiRequestError("Falha", { status, code }))).toBe(false);
  });

  it("um erro que não veio do cliente HTTP também não é", () => {
    expect(isNetworkFailure(new Error("falha de código"))).toBe(false);
    expect(isNetworkFailure(undefined)).toBe(false);
  });
});
