import { ApiRequestError } from "../http/errors";
import { restoreSession, saveSession } from "../storage/token-storage";
import { refreshSession } from "./auth-service";

let renewalInProgress = null;

async function performRenewal() {
  const storedSession = await restoreSession();

  if (!storedSession?.refreshToken) {
    throw new ApiRequestError("Não há sessão para retomar.", {
      status: 401,
      code: "NO_REFRESH_TOKEN",
    });
  }

  const renewedSession = await refreshSession({
    refreshToken: storedSession.refreshToken,
  });
  // A renovação não devolve `user`; o usuário da sessão continua o mesmo.
  const nextSession = {
    ...renewedSession,
    user: renewedSession.user ?? storedSession.user ?? null,
  };

  // O servidor já invalidou o refresh token anterior: o par novo é gravado
  // assim que a resposta chega.
  await saveSession(nextSession);
  return nextSession;
}

/**
 * Ponto único de renovação (TASK-AUTH-019, critério 8).
 *
 * Enquanto uma renovação estiver em andamento, novas chamadas recebem a mesma
 * promessa, e nenhuma segunda requisição sai com o mesmo refresh token, o que
 * dispararia a detecção de reutilização do ADR-005.
 *
 * Não exige desbloqueio: quem chama decide se ele é necessário
 * (`session-resume.js`).
 */
export function renewSession() {
  if (!renewalInProgress) {
    renewalInProgress = performRenewal().finally(() => {
      renewalInProgress = null;
    });
  }

  return renewalInProgress;
}
