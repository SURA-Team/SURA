import {
  MOCK_SCENARIOS,
  parseMockRefreshToken,
} from "../mocks/fixtures/auth-fixtures";
import * as apiImplementation from "./network-service.api";

const reportedOffline = new Set();

// `retomada-sem-conexao@sura.test` fica sem conexão só na primeira verificação
// de cada execução. As outras contas usam a conexão real.
export async function isOnline({ refreshToken } = {}) {
  const account = parseMockRefreshToken(refreshToken)?.account;

  if (
    account?.scenario === MOCK_SCENARIOS.OFFLINE_ONCE &&
    !reportedOffline.has(account.id)
  ) {
    reportedOffline.add(account.id);
    return false;
  }

  return apiImplementation.isOnline();
}
