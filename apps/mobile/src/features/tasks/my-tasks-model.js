import {
  TASK_BOXES,
  TASK_DUE_GROUPS,
  TASK_SECTIONS,
  TASK_STATUS,
} from "@/services/tasks/tasks-service";

// Modelo de Minhas tarefas (SPEC-036, história 1; frames TAR 36.01 a 36.09): o
// estado de cada aba, a junção das páginas, os grupos e os textos do item.
//
// O grupo (`dueGroup`), o atraso (`overdue`), a ordem e as contagens são os do
// servidor (D3 e D11): aqui só se monta o que a tela mostra (constituição,
// princípio VIII). A data do aparelho serve para escrever "Hoje", "Amanhã" e
// "ontem", nunca para decidir o grupo ou o atraso.

/** Ordem em que os grupos aparecem. */
const GROUP_ORDER = Object.values(TASK_DUE_GROUPS);

const GROUP_TITLES = Object.freeze({
  [TASK_DUE_GROUPS.OVERDUE]: "ATRASADAS",
  [TASK_DUE_GROUPS.TODAY]: "HOJE",
  [TASK_DUE_GROUPS.UPCOMING]: "PRÓXIMAS",
  [TASK_DUE_GROUPS.NO_DUE_DATE]: "SEM PRAZO",
});

// --- Estado das abas ---------------------------------------------------------

export const MY_TASKS_ACTIONS = Object.freeze({
  LOAD_STARTED: "load_started",
  LOAD_SUCCEEDED: "load_succeeded",
  LOAD_FAILED: "load_failed",
  MORE_STARTED: "more_started",
  MORE_SUCCEEDED: "more_succeeded",
  MORE_FAILED: "more_failed",
  MORE_WANTED: "more_wanted",
  EXPANDED_CHANGED: "expanded_changed",
  MARKED_STALE: "marked_stale",
  ITEM_CHANGED: "item_changed",
});

/**
 * Uma seção ainda não pedida. `items` é `null` até a primeira resposta; `stale`
 * pede uma nova carga, que mantém os itens na tela; e `request` é o número do
 * último pedido, para descartar a resposta de um anterior.
 */
const EMPTY_SECTION = Object.freeze({
  items: null,
  page: 0,
  totalPages: 0,
  isLoading: false,
  isLoadingMore: false,
  error: null,
  moreError: null,
  stale: false,
  request: 0,
});

function createBoxState() {
  return {
    [TASK_SECTIONS.OPEN]: EMPTY_SECTION,
    [TASK_SECTIONS.COMPLETED]: EMPTY_SECTION,
    counts: null,
    isExpanded: false,
    // A página seguinte foi pedida durante a recarga: é feita quando ela termina.
    wantsMore: false,
  };
}

export function createMyTasksState() {
  return Object.fromEntries(Object.values(TASK_BOXES).map((box) => [box, createBoxState()]));
}

/** Se a seção precisa ser pedida: nunca foi, ou ficou antiga. */
export function needsLoad(section) {
  if (section.isLoading) return false;

  return section.stale || (section.items === null && !section.error);
}

/** Se a seção está sendo recarregada, com os itens anteriores na tela. */
export function isReloading(section) {
  return section.items !== null && section.isLoading;
}

/** Se a última carga da seção deu certo e não há outra a fazer. */
export function isSettled(section) {
  return section.items !== null && !section.isLoading && !section.stale && !section.error;
}

/** Se há página seguinte a pedir. */
export function hasMorePages(section) {
  return section.items !== null && section.page < section.totalPages;
}

/** Junta as páginas sem repetir a tarefa que mudou de página entre os pedidos. */
export function mergeTaskPages(current, next) {
  const known = new Set(current.map((item) => item.id));

  return [...current, ...next.filter((item) => !known.has(item.id))];
}

/**
 * Se as contagens que vieram com as concluídas contradizem as abertas já carregadas:
 * uma tarefa entrou, saiu ou mudou de grupo depois delas. A recém-concluída, que
 * espera o aviso no lugar, já não conta como aberta; e, com páginas por buscar, o
 * grupo pode ter mais itens do que a tela.
 */
function contradictsOpen(open, counts) {
  if (!isSettled(open)) return false;

  return GROUP_ORDER.some((group) => {
    const loaded = open.items.filter(
      (item) => item.dueGroup === group && item.status !== TASK_STATUS.DONE,
    ).length;

    return hasMorePages(open) ? loaded > counts[group] : loaded !== counts[group];
  });
}

/**
 * O que a resposta de uma seção muda na aba: as contagens e, quando as das concluídas
 * contradizem as abertas, o pedido de uma nova carga das abertas. Só a resposta das
 * concluídas o faz, e a carga das abertas não pede a delas: não há laço.
 */
function boxChangesOf(box, section, counts) {
  const open = box[TASK_SECTIONS.OPEN];
  if (section !== TASK_SECTIONS.COMPLETED || !contradictsOpen(open, counts)) return { counts };

  return { counts, [TASK_SECTIONS.OPEN]: { ...open, stale: true } };
}

function markStale(section) {
  return section.items !== null || section.error ? { ...section, stale: true } : section;
}

function updateSection(state, action, changes, boxChanges) {
  const box = state[action.box];

  return {
    ...state,
    [action.box]: {
      ...box,
      ...boxChanges,
      [action.section]: { ...box[action.section], ...changes },
    },
  };
}

/**
 * Transições de estado das abas. `action.box` e `action.section` dizem a seção,
 * e `action.request`, o pedido. `results` são as páginas recebidas, na ordem.
 * `MARKED_STALE` sem `box` vale para todas as abas. `ITEM_CHANGED` leva para o
 * item aberto o que a mudança de status respondeu (`action.task`), sem o tirar do
 * lugar nem mexer nas contagens, que vêm na próxima carga. `MORE_WANTED` guarda, em
 * `action.wantsMore`, se a página seguinte espera o fim da recarga.
 */
export function myTasksReducer(state, action) {
  const { box, section, request } = action;

  switch (action.type) {
    case MY_TASKS_ACTIONS.EXPANDED_CHANGED:
      return { ...state, [box]: { ...state[box], isExpanded: action.isExpanded } };
    case MY_TASKS_ACTIONS.MORE_WANTED:
      return { ...state, [box]: { ...state[box], wantsMore: action.wantsMore } };
    case MY_TASKS_ACTIONS.MARKED_STALE: {
      const next = { ...state };
      for (const name of box ? [box] : Object.keys(state)) {
        next[name] = {
          ...state[name],
          [TASK_SECTIONS.OPEN]: markStale(state[name][TASK_SECTIONS.OPEN]),
          [TASK_SECTIONS.COMPLETED]: markStale(state[name][TASK_SECTIONS.COMPLETED]),
        };
      }

      return next;
    }
    case MY_TASKS_ACTIONS.ITEM_CHANGED: {
      const { id, status, version, overdue, completedAt } = action.task;
      const { items } = state[box][TASK_SECTIONS.OPEN];
      if (!items?.some((item) => item.id === id)) return state;

      return updateSection(state, { box, section: TASK_SECTIONS.OPEN }, {
        items: items.map((item) =>
          item.id === id ? { ...item, status, version, overdue, completedAt } : item,
        ),
      });
    }
    case MY_TASKS_ACTIONS.LOAD_STARTED:
      return updateSection(
        state,
        action,
        {
          request,
          isLoading: true,
          isLoadingMore: false,
          stale: false,
          error: null,
          moreError: null,
        },
        // A resposta da página em curso vai ser descartada: ela é pedida de novo.
        { wantsMore: state[box].wantsMore || state[box][section].isLoadingMore },
      );
    case MY_TASKS_ACTIONS.MORE_STARTED:
      return updateSection(state, action, { request, isLoadingMore: true, moreError: null });
    default:
  }

  const current = state[box]?.[section];
  // Resposta de um pedido antigo: já há outro mais novo.
  if (!current || current.request !== request) return state;

  switch (action.type) {
    case MY_TASKS_ACTIONS.LOAD_SUCCEEDED: {
      const last = action.results.at(-1);

      return updateSection(
        state,
        action,
        {
          items: action.results.reduce((items, result) => mergeTaskPages(items, result.items), []),
          page: last.pagination.page,
          totalPages: last.pagination.totalPages,
          isLoading: false,
        },
        boxChangesOf(state[box], section, last.counts),
      );
    }
    case MY_TASKS_ACTIONS.LOAD_FAILED:
      return updateSection(state, action, { isLoading: false, error: action.error });
    case MY_TASKS_ACTIONS.MORE_SUCCEEDED: {
      const { counts, items, pagination } = action.result;

      return updateSection(
        state,
        action,
        {
          items: mergeTaskPages(current.items, items),
          page: pagination.page,
          totalPages: pagination.totalPages,
          isLoadingMore: false,
        },
        boxChangesOf(state[box], section, counts),
      );
    }
    case MY_TASKS_ACTIONS.MORE_FAILED:
      return updateSection(state, action, { isLoadingMore: false, moreError: action.error });
    default:
      return state;
  }
}

// --- Grupos --------------------------------------------------------------------

/** Os itens abertos por grupo, na ordem dos grupos, com a contagem do servidor. */
export function groupsOf(items, counts) {
  return GROUP_ORDER.map((group) => ({
    key: group,
    title: `${GROUP_TITLES[group]} · ${counts[group]}`,
    isOverdue: group === TASK_DUE_GROUPS.OVERDUE,
    data: items.filter((item) => item.dueGroup === group),
  })).filter((group) => group.data.length > 0);
}

/** Se a aba não tem nenhuma tarefa, nem concluída. */
export function isBoxEmpty(counts) {
  return Object.values(counts).every((count) => count === 0);
}

// --- Textos do item --------------------------------------------------------------

const DAY_MS = 24 * 60 * 60 * 1000;
const WEEKDAYS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
const RELATIVE_DAYS = Object.freeze({ "-1": "Ontem", 0: "Hoje", 1: "Amanhã" });
const pad = (number) => String(number).padStart(2, "0");

const dayNumber = (date) =>
  Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / DAY_MS;

/** "Ontem", "Hoje" ou "Amanhã" pela data do aparelho; `undefined` nos outros dias. */
export const relativeDayOf = (date, now) => RELATIVE_DAYS[dayNumber(date) - dayNumber(now)];

/** "17:20". */
export const timeLabelOf = (date) => `${pad(date.getHours())}:${pad(date.getMinutes())}`;

/** "01/12", com o ano só quando não é o atual. */
export function shortDate(date, now) {
  const day = `${pad(date.getDate())}/${pad(date.getMonth() + 1)}`;

  return date.getFullYear() === now.getFullYear() ? day : `${day}/${date.getFullYear()}`;
}

/**
 * Prazo do item: "Hoje, 11:00", "Amanhã, 09:00", "Seg, 08/12", "Sem prazo" ou
 * "Atrasada · ontem, 18:00".
 */
export function dueLabelOf(item, now = new Date()) {
  if (!item.dueDate) return "Sem prazo";

  const [year, month, day] = item.dueDate.split("-").map(Number);
  const date = new Date(year, month - 1, day);
  const relative =
    item.dueGroup === TASK_DUE_GROUPS.TODAY
      ? RELATIVE_DAYS[0]
      : relativeDayOf(date, now);
  const dayLabel = relative ?? `${WEEKDAYS[date.getDay()]}, ${shortDate(date, now)}`;
  const label = item.dueTime ? `${dayLabel}, ${item.dueTime}` : dayLabel;

  return item.overdue ? `Atrasada · ${label.charAt(0).toLowerCase()}${label.slice(1)}` : label;
}

/** Conclusão do item: "Concluída ontem, 17:20" ou "Concluída 01/12, 09:05". */
export function completedLabelOf(item, now = new Date()) {
  if (!item.completedAt) return "Concluída";

  const date = new Date(item.completedAt);
  const relative = relativeDayOf(date, now)?.toLowerCase();

  return `Concluída ${relative ?? shortDate(date, now)}, ${timeLabelOf(date)}`;
}

/**
 * A pessoa que a aba mostra: quem criou, em Recebidas; o responsável ou quem
 * devolveu, em Enviadas. `null` em Lembretes e quando o nome não veio (D10).
 */
export function personLineOf(item, box) {
  if (box === TASK_BOXES.RECEIVED) return item.createdBy ? `De ${item.createdBy.name}` : null;
  if (box !== TASK_BOXES.SENT) return null;
  if (item.returned) return item.returnedBy ? `Devolvida por ${item.returnedBy.name}` : null;

  return item.assignee ? `Para ${item.assignee.name}` : null;
}

export const TASK_BADGES = Object.freeze({
  TODO: "todo",
  IN_PROGRESS: "inProgress",
  DONE: "done",
  RETURNED: "returned",
  OVERDUE: "overdue",
});

/**
 * Selo do item da lista: "Devolvida", inclusive na concluída (DEC-052 q3), ou
 * "Em andamento". Os demais casos já se leem pelo círculo e pelo prazo.
 */
export function listBadgeOf(item) {
  if (item.returned) return TASK_BADGES.RETURNED;

  return item.status === TASK_STATUS.IN_PROGRESS ? TASK_BADGES.IN_PROGRESS : null;
}
