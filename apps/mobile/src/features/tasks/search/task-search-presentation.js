import { relativeDayOf, shortDate, TASK_BADGES } from "@/features/tasks/my-tasks-model";
import { hasTaskSearchFilters } from "@/features/tasks/search/task-search-model";
import {
  TASK_SEARCH_BOXES,
  TASK_SEARCH_DUE,
  TASK_SEARCH_SCOPES,
  TASK_SEARCH_STATUS,
  TASK_STATUS,
} from "@/services/tasks/tasks-service";

// O que a busca de tarefas mostra (frames TAR 39.01 a 39.09, 39.11 e 39.12): os
// textos, o destaque do termo no título, o prazo, os selos, o bloco e a pessoa de
// cada resultado, e os rótulos dos filtros. Só apresentação: quem vê, a ordem e
// os filtros são do servidor. Os textos marcados com PENDENTE não estão nos
// frames e ficam para a UX/UI confirmar (conferência das T015 e T029).

export const TASK_SEARCH_TEXTS = Object.freeze({
  title: "Buscar tarefas",
  subtitle: "Em tudo o que você pode ver, até nas tarefas concluídas antigas.",
  // Do gestor (TAR 39.02 e 39.10).
  managerSubtitle: "Nas suas tarefas e nas da sua equipe.",
  managerIdleDescription:
    "Em Equipe aparecem as tarefas das pessoas da sua equipe. Os lembretes pessoais delas não aparecem.",
  teamNote: "Tarefas da equipe abrem só para ver, menos as que você criou.",
  placeholder: "Buscar no título ou na descrição",
  idleTitle: "Busque pelo título ou pela descrição",
  idleDescription:
    "Digite pelo menos 2 letras ou use um filtro. Maiúsculas e acentos não fazem diferença.",
  tooShortTitle: "Digite pelo menos 2 letras",
  tooShortDescription: "Ou escolha um filtro para buscar sem texto.",
  loading: "Buscando…",
  emptyTitle: "Nenhuma tarefa encontrada",
  clearFilters: "Limpar filtros",
  orderHint: "Abertas primeiro",
  footer:
    "A busca procura no título e na descrição, inclusive em tarefas concluídas há mais de 30 dias.",
  errorTitle: "Não foi possível buscar agora",
  errorDescription: "Confira sua internet e tente novamente.",
  retry: "Tentar novamente",
  offline: "Sem internet. A busca volta quando a internet voltar.",
  openGroup: (count) => `ABERTAS · ${count}`,
  doneGroup: (count) => `CONCLUÍDAS · ${count}`,
  count: (count) => `${count} ${count === 1 ? "tarefa" : "tarefas"}`,
  // PENDENTE (UX/UI): a falha ao buscar a página seguinte, com resultados na
  // tela, não está nos frames; segue o texto de Minhas tarefas.
  moreError: "Não foi possível carregar mais tarefas.",
  // PENDENTE (UX/UI): a falha ao atualizar, com resultados na tela, não está nos
  // frames; segue o aviso de Minhas tarefas.
  reloadError: "Não foi possível atualizar a busca.",
  // PENDENTE (UX/UI): o acesso negado à busca não está nos frames; segue o texto
  // de Minhas tarefas.
  forbiddenTitle: "Você não pode ver tarefas",
  forbiddenDescription:
    "Você não tem permissão para ver tarefas. Fale com o administrador da propriedade.",
});

export const TASK_SEARCH_FILTER_TEXTS = Object.freeze({
  status: "Status",
  assignee: "Responsável",
  due: "Prazo",
});

/** O filtro do gestor, na ordem do TAR 39.02. */
export const TASK_SEARCH_SCOPE_OPTIONS = Object.freeze([
  { value: TASK_SEARCH_SCOPES.MINE, label: "Minhas" },
  { value: TASK_SEARCH_SCOPES.TEAM, label: "Equipe" },
]);

/** As opções de status do filtro, na ordem do TAR 39.07. */
export const TASK_SEARCH_STATUS_OPTIONS = Object.freeze([
  { value: TASK_SEARCH_STATUS.TODO, label: "A fazer" },
  { value: TASK_SEARCH_STATUS.IN_PROGRESS, label: "Em andamento" },
  { value: TASK_SEARCH_STATUS.DONE, label: "Concluída" },
  { value: TASK_SEARCH_STATUS.RETURNED, label: "Devolvida" },
]);

/** As opções rápidas do prazo, na ordem do TAR 39.07. */
export const TASK_SEARCH_DUE_OPTIONS = Object.freeze([
  { value: TASK_SEARCH_DUE.OVERDUE, label: "Atrasadas" },
  { value: TASK_SEARCH_DUE.TODAY, label: "Hoje" },
  { value: TASK_SEARCH_DUE.NEXT_7_DAYS, label: "Próximos 7 dias" },
  { value: TASK_SEARCH_DUE.NO_DUE_DATE, label: "Sem prazo" },
]);

const STATUS_LABELS = Object.fromEntries(
  TASK_SEARCH_STATUS_OPTIONS.map((option) => [option.value, option.label]),
);
const DUE_LABELS = Object.fromEntries(
  TASK_SEARCH_DUE_OPTIONS.map((option) => [option.value, option.label]),
);

const BOX_LABELS = Object.freeze({
  [TASK_SEARCH_BOXES.REMINDERS]: "Lembrete",
  [TASK_SEARCH_BOXES.RECEIVED]: "Recebida",
  [TASK_SEARCH_BOXES.SENT]: "Enviada",
  [TASK_SEARCH_BOXES.TEAM]: "Equipe",
});

/**
 * O rótulo do bloco do resultado: "Recebida", "Lembrete" ou "Enviada" (TAR 39.04) e, na
 * equipe, "Equipe · Lúcia Martins", com o responsável (TAR 39.10).
 */
export function boxLabelOf(item) {
  const label = BOX_LABELS[item.box] ?? null;
  if (item.box !== TASK_SEARCH_BOXES.TEAM || !item.assignee) return label;

  return `${label} · ${item.assignee.name}`;
}

// --- Destaque do termo --------------------------------------------------------

const WORD = /[\p{L}\p{N}]+/gu;
const foldChar = (char) => char.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

/** As palavras do texto buscado, sem acento e sem caixa, como o servidor as compara. */
export function searchTermsOf(query = "") {
  return [...new Set((query.match(WORD) ?? []).map((word) => [...word].map(foldChar).join("")))];
}

/**
 * O título em partes, com o começo das palavras que casam com o texto buscado
 * em negrito (TAR 39.04): "lampada" destaca "lâmpada" em "lâmpadas". É só
 * destaque: quem encontrou a tarefa foi o servidor, também pela descrição.
 */
export function highlightPartsOf(title, query) {
  const terms = searchTermsOf(query);
  if (!terms.length) return [{ text: title, bold: false }];

  const parts = [];
  let cursor = 0;
  for (const match of title.matchAll(WORD)) {
    const chars = [...match[0]];
    const folded = chars.map(foldChar);
    const word = folded.join("");
    const term = terms
      .filter((candidate) => word.startsWith(candidate))
      .sort((a, b) => b.length - a.length)[0];
    if (!term) continue;

    // Quantos caracteres do original cobrem o termo comparado.
    let size = 0;
    let length = 0;
    while (size < term.length) {
      size += folded[length].length;
      length += 1;
    }
    const prefix = chars.slice(0, length).join("");
    if (match.index > cursor) parts.push({ text: title.slice(cursor, match.index), bold: false });
    parts.push({ text: prefix, bold: true });
    cursor = match.index + prefix.length;
  }
  if (cursor < title.length) parts.push({ text: title.slice(cursor), bold: false });

  return parts;
}

// --- Prazo, selos e pessoa ----------------------------------------------------

const WEEKDAYS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"];
const DAY_MS = 24 * 60 * 60 * 1000;
const dayNumber = (date) => Date.UTC(date.getFullYear(), date.getMonth(), date.getDate()) / DAY_MS;

function dateOf(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);

  return new Date(year, month - 1, day);
}

/**
 * O prazo do resultado (TAR 39.04 e 39.09): "Ontem, 18:00", "Hoje, 08:00",
 * "Sex, 05/12" e, para o dia que já passou, só "02/12". Sem prazo, "Sem prazo",
 * como em Minhas tarefas.
 */
export function searchDueLabelOf(item, now = new Date()) {
  if (!item.dueDate) return "Sem prazo";

  const date = dateOf(item.dueDate);
  const relative = relativeDayOf(date, now);
  let label;
  if (relative) label = relative;
  else if (dayNumber(date) < dayNumber(now)) label = shortDate(date, now);
  else label = `${WEEKDAYS[date.getDay()]}, ${shortDate(date, now)}`;

  return item.dueTime ? `${label}, ${item.dueTime}` : label;
}

/** A conclusão do resultado: "Concluída em 21/10" (TAR 39.04). */
export function searchCompletedLabelOf(item, now = new Date()) {
  if (!item.completedAt) return "Concluída";

  return `Concluída em ${shortDate(new Date(item.completedAt), now)}`;
}

/**
 * Os selos do resultado, na ordem do TAR 39.04: o status, "Atrasada" quando o
 * prazo passou e "Devolvida" na tarefa devolvida. A devolvida aberta mostra
 * "Devolvida" no lugar de "A fazer"; a concluída, "Concluída" e "Devolvida".
 */
export function searchBadgesOf(item) {
  const isDone = item.status === TASK_STATUS.DONE;
  const statusBadge = {
    [TASK_STATUS.TODO]: TASK_BADGES.TODO,
    [TASK_STATUS.IN_PROGRESS]: TASK_BADGES.IN_PROGRESS,
    [TASK_STATUS.DONE]: TASK_BADGES.DONE,
  }[item.status];
  const badges = [item.returned && !isDone ? TASK_BADGES.RETURNED : statusBadge];
  if (item.overdue && !isDone) badges.push(TASK_BADGES.OVERDUE);
  if (item.returned && isDone) badges.push(TASK_BADGES.RETURNED);

  return badges.filter(Boolean);
}

/**
 * A linha da pessoa (TAR 39.04 e 39.09): "De Carla Souza para você", "Lembrete
 * pessoal", "De você para Roberto Lima" ou, na equipe, "De Ana Souza para
 * Roberto Lima", com "De você" na que o gestor criou (TAR 39.10). Sem o nome que
 * o servidor não mandou, a linha não aparece.
 */
export function searchPersonLineOf(item, selfId) {
  if (item.box === TASK_SEARCH_BOXES.REMINDERS) return "Lembrete pessoal";
  if (item.box === TASK_SEARCH_BOXES.RECEIVED) {
    return item.createdBy ? `De ${item.createdBy.name} para você` : null;
  }
  if (item.box === TASK_SEARCH_BOXES.SENT) {
    // PENDENTE (UX/UI): a devolvida, sem responsável, não está nos frames.
    if (item.returned) return "De você · devolvida, sem responsável";

    return item.assignee ? `De você para ${item.assignee.name}` : null;
  }

  if (!item.createdBy || !item.assignee) return null;
  const author = item.createdBy.id === selfId ? "você" : item.createdBy.name;

  return `De ${author} para ${item.assignee.name}`;
}

// --- Grupos -------------------------------------------------------------------

/**
 * Os resultados em grupos. Abertas e concluídas juntas ganham os títulos
 * "ABERTAS · 3" e "CONCLUÍDAS · 1" (TAR 39.04); só um dos dois tipos, uma lista
 * sem título (TAR 39.09). Na equipe, é sempre uma lista só (TAR 39.10).
 *
 * Como as abertas vêm antes, a primeira concluída já carregada diz que todas as
 * abertas estão na tela: as duas contagens são exatas quando os títulos aparecem.
 */
export function searchSectionsOf(items, totalItems, scope = TASK_SEARCH_SCOPES.MINE) {
  const open = items.filter((item) => item.status !== TASK_STATUS.DONE);
  const done = items.filter((item) => item.status === TASK_STATUS.DONE);
  if (scope === TASK_SEARCH_SCOPES.TEAM || !open.length || !done.length) return [{ key: "all", title: null, data: items }];

  return [
    { key: "open", title: TASK_SEARCH_TEXTS.openGroup(open.length), data: open },
    {
      key: "done",
      title: TASK_SEARCH_TEXTS.doneGroup(totalItems - open.length),
      data: done,
    },
  ];
}

// --- Filtros ------------------------------------------------------------------

/** "10/12" de "2026-12-10". */
const dayMonthOf = (isoDate) => {
  const [, month, day] = isoDate.split("-");

  return `${day}/${month}`;
};

/**
 * O rótulo do chip de cada filtro escolhido (TAR 39.05 e 39.09): o status, a
 * pessoa ou o prazo. `null` quando o filtro não está escolhido.
 */
export function filterChipLabelsOf(filters) {
  // PENDENTE (UX/UI): mais de um status e o período de datas no chip não estão
  // nos frames.
  let due = filters.due ? DUE_LABELS[filters.due] : null;
  if (filters.dueFrom && filters.dueTo) {
    due = `${dayMonthOf(filters.dueFrom)} a ${dayMonthOf(filters.dueTo)}`;
  } else if (filters.dueFrom) due = `A partir de ${dayMonthOf(filters.dueFrom)}`;
  else if (filters.dueTo) due = `Até ${dayMonthOf(filters.dueTo)}`;

  return {
    status: filters.status.length
      ? filters.status.map((value) => STATUS_LABELS[value]).join(", ")
      : null,
    assignee: filters.assignee?.name ?? null,
    due,
  };
}

/**
 * A frase do vazio (TAR 39.05): "Não há tarefas com “reembolso” no status A
 * fazer." Fora do caso do frame, a frase muda pouco.
 */
export function emptyDescriptionOf(query, filters) {
  const text = query.trim();
  const withText = text ? ` com “${text}”` : "";
  if (!hasTaskSearchFilters(filters)) return `Não há tarefas${withText}.`;

  const onlyStatus = !filters.assignee && !filters.due && !filters.dueFrom && !filters.dueTo;
  if (onlyStatus) {
    const labels = filters.status.map((value) => STATUS_LABELS[value]);
    const noun = labels.length === 1 ? "no status" : "nos status";

    return `Não há tarefas${withText} ${noun} ${labels.join(", ")}.`;
  }

  // PENDENTE (UX/UI): a frase com outros filtros não está nos frames.
  return `Não há tarefas${withText} com esses filtros.`;
}
