import {
  MOCK_SCENARIOS,
  parseMockRefreshToken,
} from "../mocks/fixtures/auth-fixtures";
import * as apiImplementation from "./network-service.api";

// Contas que já "perderam a conexão" nesta execução do app.
const reportedOffline = new Set();

/**
 * Para a conta `retomada-sem-conexao@sura.test`, a primeira verificação de
 * cada execução responde "sem conexão", para exercitar o estado 4.4 sem modo
 * avião. Nos demais casos, a conexão real do aparelho continua valendo.
 */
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
