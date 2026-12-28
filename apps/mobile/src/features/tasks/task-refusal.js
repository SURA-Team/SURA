// Edição recusada porque a tarefa mudou (409, 412 e 428; SPEC-036, D4): a edição
// volta ao detalhe, que mostra o aviso do TAR 36.15. A marca leva o aviso de uma
// tela à outra e vale uma vez.

const refusedIds = new Set();

export function markTaskRefused(taskId) {
  refusedIds.add(taskId);
}

/** Se a última edição da tarefa foi recusada; a marca sai ao ser lida. */
export function takeTaskRefusal(taskId) {
  return refusedIds.delete(taskId);
}
