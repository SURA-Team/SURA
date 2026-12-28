import { MOCK_PASSWORD } from "../mocks/fixtures/auth-fixtures";

jest.mock("expo-network", () => ({
  getNetworkStateAsync: jest.fn(async () => ({
    isConnected: true,
    isInternetReachable: true,
  })),
}));

process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const Network = require("expo-network");
const { login } = require("../auth/auth-service");
const { isOnline } = require("../network/network-service");

async function refreshTokenOf(email) {
  const session = await login({ email, password: MOCK_PASSWORD });
  return session.refreshToken;
}

describe("verificação de conexão no modo mock", () => {
  it("retomada-sem-conexao aparece sem conexão só na primeira verificação da execução", async () => {
    const refreshToken = await refreshTokenOf("retomada-sem-conexao@sura.test");

    await expect(isOnline({ refreshToken })).resolves.toBe(false);
    await expect(isOnline({ refreshToken })).resolves.toBe(true);
  });

  it("as demais contas usam a conexão real do aparelho", async () => {
    const refreshToken = await refreshTokenOf("admin@sura.test");

    await expect(isOnline({ refreshToken })).resolves.toBe(true);

    Network.getNetworkStateAsync.mockResolvedValueOnce({
      isConnected: false,
      isInternetReachable: false,
    });
    await expect(isOnline({ refreshToken })).resolves.toBe(false);
  });
});
