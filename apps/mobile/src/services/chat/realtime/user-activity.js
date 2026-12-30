// Interação do colaborador com o aplicativo (SPEC-024, T062; ADR-043, item 4;
// pesquisa, R6), registrada num ponto só: o toque no Chat, pelo `AppShell`, a
// entrada nele, por `useRealtimeConnection`, a navegação, pelas telas, a digitação
// e o envio, pelo campo de escrever, e a volta ao primeiro plano, pelo cliente em
// tempo real.
//
// A conexão em tempo real não pode estender a sessão: o aparelho só reconecta
// depois do prazo, e só faz as chamadas REST disparadas por mensagens que
// chegam (marca de leitura e recuperação da lacuna), se houve interação dentro
// da janela de inatividade da sessão (`sessionInactivityTimeout`, ADR-005).
// Sem interação, essas chamadas ficam para a próxima, avisada a quem assina.
//
// Fica só na memória do processo, como o resto do Chat (DEC-017 q4).

// Janela de inatividade padrão do ADR-005, até a sessão informar a dela.
export const DEFAULT_INACTIVITY_TIMEOUT_SECONDS = 1800;

let lastInteractionAt = null;
let inactivityTimeoutMs = DEFAULT_INACTIVITY_TIMEOUT_SECONDS * 1000;
const listeners = new Set();

/** Registra uma interação e avisa quem esperava por ela. */
export function markUserInteraction(now = Date.now()) {
  lastInteractionAt = now;

  for (const listener of [...listeners]) listener(now);
}

/** Se houve interação dentro da janela de inatividade da sessão. */
export function hasRecentInteraction(now = Date.now()) {
  return lastInteractionAt !== null && now - lastInteractionAt < inactivityTimeoutMs;
}

/** Assina as interações. Devolve a função que cancela a assinatura. */
export function subscribeUserInteraction(listener) {
  listeners.add(listener);

  return () => {
    listeners.delete(listener);
  };
}

/** `sessionInactivityTimeout` da sessão, em segundos; sem valor válido, o padrão. */
export function setInactivityTimeout(seconds) {
  const valid = Number.isFinite(seconds) && seconds > 0;

  inactivityTimeoutMs = (valid ? seconds : DEFAULT_INACTIVITY_TIMEOUT_SECONDS) * 1000;
}

/** Volta ao estado inicial, sem interação. Usado no logout e nos testes. */
export function resetUserActivity() {
  lastInteractionAt = null;
  inactivityTimeoutMs = DEFAULT_INACTIVITY_TIMEOUT_SECONDS * 1000;
}
