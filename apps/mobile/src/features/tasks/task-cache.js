// Últimos dados de cada tarefa aberta no detalhe (SPEC-037, TAR 37.06): sem
// internet, o detalhe aberto pelo aviso mostra a tarefa como ela estava. Fica só na
// memória, por pessoa: some no fim da sessão e quando o aplicativo fecha, e a tarefa
// lida por uma pessoa não aparece para outra no mesmo aparelho.

const CACHE_LIMIT = 50;
const cache = new Map();

function keyOf(userId, taskId) {
  return userId && taskId ? `${userId}\n${taskId}` : null;
}

/** Guarda a tarefa lida por `userId`; a mais antiga sai depois de 50. */
export function rememberTask(userId, task) {
  const key = keyOf(userId, task?.id);
  if (!key) return;
  cache.delete(key);
  cache.set(key, task);
  if (cache.size > CACHE_LIMIT) cache.delete(cache.keys().next().value);
}

/** A tarefa que `userId` leu por último, ou `null`. */
export function rememberedTask(userId, taskId) {
  const key = keyOf(userId, taskId);
  return (key && cache.get(key)) ?? null;
}

/** Esquece a tarefa, quando ela deixa de estar disponível para `userId`. */
export function forgetTask(userId, taskId) {
  const key = keyOf(userId, taskId);
  if (key) cache.delete(key);
}

/** Esquece todas, no fim da sessão (`AuthProvider`). */
export function clearTaskCache() {
  cache.clear();
}
