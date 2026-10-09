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
  // A renovação não devolve `user`: mantém o da sessão guardada.
  const nextSession = {
    ...renewedSession,
    user: renewedSession.user ?? storedSession.user ?? null,
  };

  // O token antigo já foi invalidado pelo servidor: grava o novo logo.
  await saveSession(nextSession);
  return nextSession;
}

// Ponto único de renovação: chamadas simultâneas recebem a mesma promessa, e o
// mesmo refresh token nunca é enviado duas vezes (ADR-005).
export function renewSession() {
  if (!renewalInProgress) {
    renewalInProgress = performRenewal().finally(() => {
      renewalInProgress = null;
    });
  }

  return renewalInProgress;
}
