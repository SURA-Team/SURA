jest.mock("../auth/auth-service", () => ({
  logout: jest.fn(),
  refreshSession: jest.fn(),
}));

const { ApiRequestError } = require("../http/errors");
const { logout, refreshSession } = require("../auth/auth-service");
const { revokeServerSession } = require("../auth/session-logout");

const TOKENS = { accessToken: "access-guardado", refreshToken: "refresh-guardado" };

function apiError(status, code) {
  return new ApiRequestError("falha", { status, code });
}

beforeEach(() => {
  jest.clearAllMocks();
  logout.mockResolvedValue({ loggedOut: true, sessionId: "session-001" });
  refreshSession.mockResolvedValue({ accessToken: "access-renovado" });
});

describe("revokeServerSession", () => {
  it("encerra a sessão no servidor com o access token guardado", async () => {
    await revokeServerSession(TOKENS);

    expect(logout).toHaveBeenCalledTimes(1);
    expect(logout).toHaveBeenCalledWith({ accessToken: "access-guardado" });
    expect(refreshSession).not.toHaveBeenCalled();
  });

  it("com o access token vencido, renova uma vez e encerra com o token novo", async () => {
    logout.mockRejectedValueOnce(apiError(401, "AUTH_ACCESS_TOKEN_FAILED"));

    await revokeServerSession(TOKENS);

    expect(refreshSession).toHaveBeenCalledWith({ refreshToken: "refresh-guardado" });
    expect(logout).toHaveBeenLastCalledWith({ accessToken: "access-renovado" });
    expect(logout).toHaveBeenCalledTimes(2);
  });

  it("sem conexão, não renova e não lança erro", async () => {
    logout.mockRejectedValueOnce(apiError(0, "NETWORK_ERROR"));

    await expect(revokeServerSession(TOKENS)).resolves.toBeUndefined();
    expect(refreshSession).not.toHaveBeenCalled();
  });

  it("não lança erro se a renovação também for recusada", async () => {
    logout.mockRejectedValueOnce(apiError(401, "AUTH_ACCESS_TOKEN_FAILED"));
    refreshSession.mockRejectedValueOnce(apiError(401, "AUTH_REFRESH_FAILED"));

    await expect(revokeServerSession(TOKENS)).resolves.toBeUndefined();
    expect(logout).toHaveBeenCalledTimes(1);
  });

  it("só com o refresh token, renova e encerra", async () => {
    await revokeServerSession({ refreshToken: "refresh-guardado" });

    expect(refreshSession).toHaveBeenCalledTimes(1);
    expect(logout).toHaveBeenCalledWith({ accessToken: "access-renovado" });
  });

  it("sem tokens, não chama o servidor", async () => {
    await revokeServerSession({});

    expect(logout).not.toHaveBeenCalled();
    expect(refreshSession).not.toHaveBeenCalled();
  });
});
