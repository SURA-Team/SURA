// Aviso flutuante das tarefas: o sucesso da criação (SPEC-035, cenário 1.5;
// frames 35.07 e 35.16) e, da SPEC-036, a conclusão pelo círculo, com "Desfazer"
// (TAR 36.10), a devolução e a exclusão (TAR 36.23 e 36.26). A criação volta para a
// tela de onde foi aberta (DEC-034 q2), que pode ser de qualquer módulo: o aviso fica
// fora das telas, no topo da navegação, para continuar visível depois da volta.

/**
 * Opções do aviso mostrado na volta para Minhas tarefas (TAR 36.23 e 36.26): com o
 * destaque do aviso das tarefas e 16 acima da barra "Nova tarefa", que tem 73.
 */
export const LIST_NOTICE_OPTIONS = Object.freeze({ bottom: 89, isProminent: true });

let current = null;
let sequence = 0;
const listeners = new Set();

function change(notice) {
  current = notice;
  for (const listener of listeners) listener(current);
}

/**
 * Mostra o aviso; o host o apaga depois de alguns segundos. Um aviso novo toma o
 * lugar do anterior.
 *
 * @param {object} [options]
 * @param {{ label: string, onPress: () => void }} [options.action] ação do aviso,
 * chamada no máximo uma vez; usá-la fecha o aviso.
 * @param {() => void} [options.onHide] chamado quando o aviso sai da tela sem a
 * ação ter sido usada.
 * @param {boolean} [options.isProminent] o destaque do aviso com ação, também sem ela.
 * @param {string} [options.tone] um de `FLOATING_NOTICE_TONES`.
 * @param {number} [options.bottom] distância da área segura, para ficar acima da
 * barra de ação da tela.
 */
export function showTaskNotice(message, options = {}) {
  const previous = current;
  sequence += 1;
  change({ ...options, id: sequence, message });
  previous?.onHide?.();
}

export function clearTaskNotice() {
  const previous = current;
  change(null);
  previous?.onHide?.();
}

/** Fecha o aviso e chama a ação dele. O segundo toque não encontra mais o aviso. */
export function runTaskNoticeAction(notice) {
  if (!notice || current !== notice) return;

  change(null);
  notice.action?.onPress();
}

/** Mensagem do aviso na tela, ou `null`. */
export function currentTaskNotice() {
  return current?.message ?? null;
}

/** O aviso na tela, com as opções, ou `null`. */
export function currentTaskNoticeDetails() {
  return current;
}

/** Avisa a cada mudança, com o aviso; devolve a função que cancela a inscrição. */
export function subscribeTaskNotice(listener) {
  listeners.add(listener);

  return () => listeners.delete(listener);
}
