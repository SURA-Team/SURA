// Estimativa local da janela de sessão, usada para decidir se uma renovação
// pode acontecer sem desbloqueio (decisão 1 do plano da TASK-AUTH-019). Fica só
// em memória: ao abrir o app o desbloqueio é sempre exigido, então não há o que
// recuperar de uma execução anterior.

let sessionStartedAt = null;
let lastActivityAt = null;

/** Login por senha ou retomada com desbloqueio: o servidor cria sessão nova. */
export function markSessionStarted(now = Date.now()) {
  sessionStartedAt = now;
  lastActivityAt = now;
}

/** Cada requisição autenticada bem-sucedida renova a janela de inatividade. */
export function markAuthenticatedActivity(now = Date.now()) {
  if (sessionStartedAt === null) return;
  lastActivityAt = now;
}

export function resetSessionActivity() {
  sessionStartedAt = null;
  lastActivityAt = null;
}

/**
 * Indica se a sessão do servidor ainda deve estar ativa, pela janela de
 * inatividade (`sessionInactivityTimeout`) e pelo teto absoluto
 * (`sessionAbsoluteTimeout`) do contrato, ambos em segundos.
 *
 * Enquanto o backend não devolver esses campos (TASK-AUTH-015), a sessão é
 * tratada como encerrada, e toda retomada exige desbloqueio.
 */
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
