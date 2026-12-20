// Estima, em memória, se a sessão do servidor ainda está ativa, para renovar
// sem pedir desbloqueio.

let sessionStartedAt = null;
let lastActivityAt = null;

export function markSessionStarted(now = Date.now()) {
  sessionStartedAt = now;
  lastActivityAt = now;
}

export function markAuthenticatedActivity(now = Date.now()) {
  if (sessionStartedAt === null) return;
  lastActivityAt = now;
}

export function resetSessionActivity() {
  sessionStartedAt = null;
  lastActivityAt = null;
}

// Sem os tempos da sessão (chegam com a TASK-AUTH-015), considera encerrada.
export function isLocalSessionActive(session, now = Date.now()) {
  const inactivityTimeout = session?.sessionInactivityTimeout;
  const absoluteTimeout = session?.sessionAbsoluteTimeout;

  if (
    !Number.isFinite(inactivityTimeout) ||
    !Number.isFinite(absoluteTimeout) ||
    sessionStartedAt === null
  ) {
    return false;
  }

  return (
    now - lastActivityAt < inactivityTimeout * 1000 &&
    now - sessionStartedAt < absoluteTimeout * 1000
  );
}
