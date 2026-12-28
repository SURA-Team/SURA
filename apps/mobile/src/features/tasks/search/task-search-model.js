import {
  TASK_SEARCH_MIN_LENGTH,
  TASK_SEARCH_SCOPES,
} from "@/services/tasks/tasks-service";

// Modelo da busca de tarefas (SPEC-039, D10): quando a busca vai ao servidor, o
// pedido que ela manda e a junção das páginas. Quem vê, a normalização do texto,
// a ordem e os filtros são do servidor (constituição, princípio VIII): o app só
// manda o texto e os filtros escolhidos.

/** Espera sem digitar antes de buscar (D10, como na SPEC-033). */
export const TASK_SEARCH_DEBOUNCE_MS = 400;

/** Em que ponto a busca está, para a tela escolher o estado (TAR 39.01 a 39.06). */
export const TASK_SEARCH_PHASES = Object.freeze({
  /** Nada digitado e nenhum filtro: a tela inicial (TAR 39.01). */
  IDLE: "idle",
  /** Menos de 2 letras e nenhum filtro: a orientação, sem chamar (TAR 39.06). */
  TOO_SHORT: "tooShort",
  /** Texto ou filtro suficientes: a busca vai ao servidor. */
  READY: "ready",
});

/** Os filtros sem nada escolhido. `assignee` é `{ id, name }`, para o chip. */
export function emptyTaskSearchFilters() {
  return { status: [], assignee: null, due: null, dueFrom: null, dueTo: null };
}

/** Se algum filtro foi escolhido; o alcance ("Minhas / Equipe") não conta. */
export function hasTaskSearchFilters(filters) {
  return (
    filters.status.length > 0 ||
    Boolean(filters.assignee) ||
    Boolean(filters.due) ||
    Boolean(filters.dueFrom) ||
    Boolean(filters.dueTo)
  );
}

/** Quantos filtros estão escolhidos, para o contador do botão de filtros. */
export function countTaskSearchFilters(filters) {
  return (
    filters.status.length +
    (filters.assignee ? 1 : 0) +
    (filters.due || filters.dueFrom || filters.dueTo ? 1 : 0)
  );
}

/**
 * Se o texto, já sem os espaços das pontas, basta para o servidor. Conta os
 * caracteres como ele: um emoji é um só, embora `length` dê 2.
 */
export function isSearchTextLongEnough(text) {
  return [...text].length >= TASK_SEARCH_MIN_LENGTH;
}

export function taskSearchPhaseOf(query, filters) {
  const text = query.trim();
  if (isSearchTextLongEnough(text) || hasTaskSearchFilters(filters)) {
    return TASK_SEARCH_PHASES.READY;
  }

  return text ? TASK_SEARCH_PHASES.TOO_SHORT : TASK_SEARCH_PHASES.IDLE;
}

/**
 * Os parâmetros de `searchTasks`, ou `null` quando a busca não vai ao servidor.
 * O texto vai sem os espaços das pontas; com uma letra e algum filtro, só os
 * filtros vão. A opção rápida do prazo e o período não vão juntos: o período
 * escolhido tira a opção rápida (o contrato recusa os dois).
 */
export function taskSearchRequestOf(query, filters, scope = TASK_SEARCH_SCOPES.MINE) {
  if (taskSearchPhaseOf(query, filters) !== TASK_SEARCH_PHASES.READY) return null;
  const text = query.trim();
  const hasPeriod = Boolean(filters.dueFrom || filters.dueTo);
  const request = { scope };
  if (isSearchTextLongEnough(text)) request.q = text;
  if (filters.status.length) request.status = [...filters.status];
  if (filters.assignee) request.assigneeId = filters.assignee.id;
  if (filters.due && !hasPeriod) request.due = filters.due;
  if (filters.dueFrom) request.dueFrom = filters.dueFrom;
  if (filters.dueTo) request.dueTo = filters.dueTo;

  return request;
}

/** Uma chave estável do pedido, para saber se a busca mudou. */
export function taskSearchKeyOf(request) {
  return request ? JSON.stringify(request) : "";
}

/** Junta a página seguinte às de antes, sem repetir item (cenário 1.8). */
export function mergeTaskSearchPage(items, page) {
  const known = new Set(items.map((item) => item.id));

  return [...items, ...page.items.filter((item) => !known.has(item.id))];
}
