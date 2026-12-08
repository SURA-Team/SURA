// Aviso flutuante de sucesso da criação (SPEC-035, cenário 1.5; frames 35.07 e
// 35.16). A criação volta para a tela de onde foi aberta (DEC-034 q2), que pode
// ser de qualquer módulo: o aviso fica fora da tela de criação, no topo da
// navegação, para continuar visível depois da volta.

let current = null;
const listeners = new Set();

function emit() {
  for (const listener of listeners) listener(current);
}

/** Mostra o aviso; o host o apaga depois de alguns segundos. */
export function showTaskNotice(message) {
  current = message;
  emit();
}

export function clearTaskNotice() {
  current = null;
  emit();
}

export function currentTaskNotice() {
  return current;
}

/** Avisa a cada mudança; devolve a função que cancela a inscrição. */
export function subscribeTaskNotice(listener) {
  listeners.add(listener);

  return () => listeners.delete(listener);
}
