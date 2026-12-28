import {
  INVALID_DATE_ERROR,
  maskDate,
  parseDisplayDate,
} from "@/features/files/file-list-model";
import { HISTORY_ACTIONS } from "@/services/history/history-service";
import { HISTORY_SUBJECTS, formatEventsCount } from "./history-presentation";

// Filtros do histórico (SPEC-012, pesquisa D11; HIST 12.11 a 12.13, 12.17 e PROP
// 09.31): período e tipo de evento. O contrato não filtra por quem alterou.
//
// Rascunho e filtro aplicado: `{ period, from, to, actions }`, com as datas do
// período personalizado em dd/mm/aaaa, como a pessoa digita.

export { maskDate };

export const HISTORY_PERIODS = Object.freeze({
  ALL: "",
  LAST_7: "7",
  LAST_30: "30",
  LAST_90: "90",
  CUSTOM: "custom",
});

export const HISTORY_PERIOD_OPTIONS = Object.freeze([
  Object.freeze({ key: HISTORY_PERIODS.LAST_7, label: "7 dias" }),
  Object.freeze({ key: HISTORY_PERIODS.LAST_30, label: "30 dias" }),
  Object.freeze({ key: HISTORY_PERIODS.LAST_90, label: "90 dias" }),
  Object.freeze({ key: HISTORY_PERIODS.CUSTOM, label: "Personalizado" }),
]);

/** Data final antes da inicial (HIST 12.17). */
export const PERIOD_ORDER_ERROR = "A data final não pode ser antes da inicial.";

function option(action, label) {
  return Object.freeze({ action, label });
}

const CREATED = option(HISTORY_ACTIONS.CREATED, "Cadastro");
const UPDATED = option(HISTORY_ACTIONS.UPDATED, "Edição");
const INACTIVATED = option(HISTORY_ACTIONS.INACTIVATED, "Inativação");
const ACTIVATED = option(HISTORY_ACTIONS.ACTIVATED, "Reativação");
const MANAGERS = option(HISTORY_ACTIONS.MANAGERS_CHANGED, "Responsáveis");

// Os vínculos têm uma ação só no contrato, `linksChanged`, com o nome que cada
// frame lhe dá. No cargo, "Cargo superior" traz também a inclusão e a retirada
// dele da lista de cargos do setor (cenário 2.2). O setor não tem frame do
// filtro: usa o rótulo da ação, "Vínculos". No setor na propriedade não há
// "Entradas e saídas" (FR-013).
const ACTION_OPTIONS = Object.freeze({
  [HISTORY_SUBJECTS.PROPERTY]: Object.freeze([
    CREATED,
    UPDATED,
    option(HISTORY_ACTIONS.LINKS_CHANGED, "Setores"),
    MANAGERS,
    INACTIVATED,
    ACTIVATED,
  ]),
  [HISTORY_SUBJECTS.SECTOR]: Object.freeze([
    CREATED,
    UPDATED,
    option(HISTORY_ACTIONS.LINKS_CHANGED, "Vínculos"),
    INACTIVATED,
    ACTIVATED,
  ]),
  [HISTORY_SUBJECTS.JOB_TITLE]: Object.freeze([
    CREATED,
    UPDATED,
    option(HISTORY_ACTIONS.LINKS_CHANGED, "Cargo superior"),
    INACTIVATED,
    ACTIVATED,
  ]),
  [HISTORY_SUBJECTS.PROPERTY_SECTOR]: Object.freeze([
    MANAGERS,
    option(HISTORY_ACTIONS.LINKS_CHANGED, "Cargos do setor"),
  ]),
});

/** Opções de "Tipo de evento": `[{ action, label }]`. */
export function getHistoryActionOptions(subject) {
  return ACTION_OPTIONS[subject] ?? [];
}

export const EMPTY_HISTORY_FILTERS = Object.freeze({
  period: HISTORY_PERIODS.ALL,
  from: "",
  to: "",
  actions: Object.freeze([]),
});

/**
 * Filtros de quando a tela abre: todo o período (HIST 12.08) ou, no setor na
 * propriedade, os últimos 30 dias (PROP 09.30).
 */
export function getDefaultHistoryFilters(subject) {
  return subject === HISTORY_SUBJECTS.PROPERTY_SECTOR
    ? { ...EMPTY_HISTORY_FILTERS, period: HISTORY_PERIODS.LAST_30 }
    : EMPTY_HISTORY_FILTERS;
}

/** Escolhe o período; tocar no que já está escolhido o desmarca. */
export function togglePeriod(filters, period) {
  return {
    ...filters,
    period: filters.period === period ? HISTORY_PERIODS.ALL : period,
    from: "",
    to: "",
  };
}

/** Marca ou desmarca um tipo de evento. */
export function toggleAction(filters, action) {
  return {
    ...filters,
    actions: filters.actions.includes(action)
      ? filters.actions.filter((item) => item !== action)
      : [...filters.actions, action],
  };
}

/** Retira o período, como no "×" da pílula. */
export function clearPeriod(filters) {
  return { ...filters, period: HISTORY_PERIODS.ALL, from: "", to: "" };
}

/**
 * Erros do período personalizado: `{ from, to, order }`. `order` (HIST 12.17)
 * aparece assim que as duas datas existem; `from` e `to`, da data incompleta ou
 * inexistente, só ao aplicar, para o erro não surgir a cada dígito.
 */
export function findPeriodErrors(filters) {
  if (filters.period !== HISTORY_PERIODS.CUSTOM) return {};

  const from = parseDisplayDate(filters.from);
  const to = parseDisplayDate(filters.to);

  return {
    ...(filters.from && !from ? { from: INVALID_DATE_ERROR } : {}),
    ...(filters.to && !to ? { to: INVALID_DATE_ERROR } : {}),
    ...(from && to && to < from ? { order: PERIOD_ORDER_ERROR } : {}),
  };
}

/** Se o período pode ir ao servidor: inválido, a consulta não é feita (cenário 2.3). */
export function hasPeriodError(filters) {
  return Object.keys(findPeriodErrors(filters)).length > 0;
}

/** O mesmo filtro, com o personalizado sem datas como "todo o período". */
export function normalizeFilters(filters) {
  return filters.period === HISTORY_PERIODS.CUSTOM && !filters.from && !filters.to
    ? clearPeriod(filters)
    : filters;
}

// Pelo calendário, e não por 24 h fixas, por causa do horário de verão.
function endOfDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1, 0, 0, 0, -1);
}

/**
 * Parâmetros da consulta: `{ occurredFrom, occurredTo, actions }`, com o período
 * inclusivo em UTC, do início do primeiro dia ao último instante do dia final,
 * no fuso do aparelho. Chame uma vez ao aplicar o filtro: o início dos últimos N
 * dias não pode mudar entre as páginas.
 */
export function toHistoryQuery(filters, now = new Date()) {
  const query = { occurredFrom: undefined, occurredTo: undefined, actions: filters.actions };

  if (filters.period === HISTORY_PERIODS.CUSTOM) {
    const from = parseDisplayDate(filters.from);
    const to = parseDisplayDate(filters.to);
    return {
      ...query,
      occurredFrom: from?.toISOString(),
      occurredTo: to ? endOfDay(to).toISOString() : undefined,
    };
  }
  if (filters.period === HISTORY_PERIODS.ALL) return query;

  return {
    ...query,
    occurredFrom: new Date(
      now.getFullYear(),
      now.getMonth(),
      now.getDate() - Number(filters.period),
    ).toISOString(),
  };
}

/** "7 dias", "01/10/2026 a 12/10/2026", "Desde …", "Até …" ou "Todo o período". */
export function describePeriod({ period, from, to }) {
  if (period === HISTORY_PERIODS.CUSTOM) {
    if (from && to) return `${from} a ${to}`;
    return from ? `Desde ${from}` : `Até ${to}`;
  }
  return HISTORY_PERIOD_OPTIONS.find(({ key }) => key === period)?.label ?? "Todo o período";
}

/** Há filtro na consulta, inclusive o período com que a tela abre. */
export function hasActiveFilters(filters) {
  return filters.period !== HISTORY_PERIODS.ALL || filters.actions.length > 0;
}

/** Se os dois filtros pedem a mesma consulta. */
export function isSameFilters(a, b) {
  return (
    a.period === b.period &&
    a.from === b.from &&
    a.to === b.to &&
    a.actions.length === b.actions.length &&
    a.actions.every((action) => b.actions.includes(action))
  );
}

/** "Filtros" ou "Filtros (N)", com os tipos de evento escolhidos (HIST 12.13). */
export function formatFiltersLabel(filters) {
  return filters.actions.length > 0 ? `Filtros (${filters.actions.length})` : "Filtros";
}

/** "Limpar" ou "Limpar (N)", como o botão da folha (HIST 12.11). */
export function formatClearLabel(filters) {
  return filters.actions.length > 0 ? `Limpar (${filters.actions.length})` : "Limpar";
}

/** "Ver 2 eventos", ou "Ver eventos" sem a contagem. */
export function formatApplyLabel(totalItems) {
  return typeof totalItems === "number" ? `Ver ${formatEventsCount(totalItems)}` : "Ver eventos";
}
