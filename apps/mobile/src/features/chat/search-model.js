import { INVALID_DATE_ERROR, parseDisplayDate } from "@/features/files/file-list-model";
import { PERIOD_ORDER_ERROR } from "@/features/history/history-filters";
import { SEARCH_QUERY_MAX_LENGTH, SEARCH_QUERY_MIN_LENGTH } from "@/services/chat/chat-types";
import { describeConversation } from "./conversation-presentation";
import { messageRouteOf } from "./history-presentation";
import { searchOriginOf, searchTextFromList, setSearchOrigin, setSearchText } from "./search-origin";

// Regras puras da busca no histórico (SPEC-033; pesquisa, R10), sem tela. O
// alcance, a regra do texto e a validação ficam no servidor (constituição,
// princípio VIII): aqui só se evita chamar com menos de 2 caracteres, se monta
// a consulta a partir dos filtros e se decide o texto que a tela mostra,
// tirado dos frames CHAT 33.01 a 33.06.
//
// Filtros, como a folha os guarda: `{ person, from, to, conversation,
// category }`. `person` é `{ id, name }` (`ChatProfile`); `conversation`,
// `{ id, title }`; `category`, `{ id, name }`; `from` e `to`, as datas em
// dd/mm/aaaa, como a pessoa digita (CHAT 33.05).

/** Espera sem digitar antes de buscar (plano, N9). */
export const SEARCH_DEBOUNCE_MS = 400;

export const EMPTY_SEARCH_FILTERS = Object.freeze({
  person: null,
  from: "",
  to: "",
  conversation: null,
  category: null,
});

/**
 * Rota da busca já filtrada pela conversa (AJUSTE-006). Leva só o id; o título
 * fica guardado, para o filtro mostrar o nome na hora, sem buscar a conversa de
 * novo (`search-origin.js`).
 */
export function searchRouteOf(conversation) {
  setSearchOrigin({ id: conversation.id, title: describeConversation(conversation).title });

  return { pathname: "/chat/search", params: { conversationId: conversation.id } };
}

function firstParam(value) {
  return Array.isArray(value) ? value[0] : value;
}

/** Filtros com que a busca abre: a conversa da rota (`searchRouteOf`) ou nenhum. */
export function initialSearchFiltersOf(params) {
  const id = firstParam(params?.conversationId);
  if (!id) return EMPTY_SEARCH_FILTERS;

  const title = searchOriginOf(id)?.title || "Conversa";
  return { ...EMPTY_SEARCH_FILTERS, conversation: { id, title } };
}

/**
 * Rota da busca em todas as conversas, com o texto digitado na lista de conversas
 * (AJUSTE-038). O texto fica guardado, fora do endereço (`search-origin.js`).
 */
export function searchRouteWithText(text) {
  setSearchText(normalizeSearchText(text));

  return { pathname: "/chat/search", params: { fromList: "1" } };
}

/** O texto com que a busca abre: o da lista (`searchRouteWithText`) ou nenhum. */
export function initialSearchTextOf(params) {
  return firstParam(params?.fromList) ? searchTextFromList() : "";
}

/** Textos dos frames CHAT 33.01 a 33.09. */
export const SEARCH_TEXTS = Object.freeze({
  title: "Buscar mensagens",
  subtitle: "Em todas as conversas de que você participa ou já participou.",
  placeholder: "Buscar palavra ou frase",
  hintTitle: "Digite pelo menos 2 letras",
  hintText:
    "Maiúsculas e acentos não fazem diferença. Você pode filtrar por pessoa, período, conversa e categoria.",
  loading: "Buscando…",
  newestFirst: "Mais recentes primeiro",
  clearFilters: "Limpar filtros",
  footnote: "Mensagens apagadas, removidas e versões antigas de mensagens editadas não aparecem na busca.",
  emptyTitle: "Nenhuma mensagem encontrada",
  errorTitle: "Não foi possível buscar agora",
  errorText: "Confira sua internet e tente novamente.",
  retry: "Tentar novamente",
  offline: "Sem internet. A busca volta quando a internet voltar.",
  requestBadge: "Solicitação",
  you: "Você",
});

/** O texto da busca sem os espaços das pontas e com os do meio reduzidos a um. */
export function normalizeSearchText(text) {
  return String(text ?? "").replace(/\s+/g, " ").trim();
}

function lengthOf(text) {
  return Array.from(text).length;
}

/** Quantas letras e números o texto tem. O servidor não conta os símbolos. */
function letterCountOf(text) {
  return (text.match(/[\p{L}\p{N}]/gu) ?? []).length;
}

/** Se há filtro escolhido: pessoa, período, conversa ou categoria. */
export function hasActiveFilters(filters) {
  return Boolean(
    filters?.person || filters?.from || filters?.to || filters?.conversation || filters?.category,
  );
}

/**
 * Se a busca pode ir ao servidor: texto de até 100 caracteres, com pelo menos 2
 * letras ou números, ou só filtros, sem texto (CHAT 33.01; decisão da PO de
 * 2026-11-26). Uma letra só, como em "J.", não busca, nem com filtro, porque o
 * servidor a recusa.
 */
export function canSearch(text, filters) {
  const query = normalizeSearchText(text);
  const length = lengthOf(query);
  if (length === 0) return hasActiveFilters(filters);

  return letterCountOf(query) >= SEARCH_QUERY_MIN_LENGTH && length <= SEARCH_QUERY_MAX_LENGTH;
}

// Pelo calendário, e não por 24 h fixas, por causa do horário de verão.
function startOfNextDay(date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate() + 1);
}

/**
 * Erros do período da folha (CHAT 33.05): `{ from?, to?, order? }`. Os textos
 * são os da folha de filtros do histórico (SPEC-012), porque o frame não
 * desenha o erro.
 */
export function findSearchPeriodErrors(filters) {
  const from = parseDisplayDate(filters?.from);
  const to = parseDisplayDate(filters?.to);

  return {
    ...(filters?.from && !from ? { from: INVALID_DATE_ERROR } : {}),
    ...(filters?.to && !to ? { to: INVALID_DATE_ERROR } : {}),
    ...(from && to && to < from ? { order: PERIOD_ORDER_ERROR } : {}),
  };
}

export function hasSearchPeriodError(filters) {
  return Object.keys(findSearchPeriodErrors(filters)).length > 0;
}

/**
 * Os parâmetros de `searchMessages` (plano, N8): o período em UTC pelos
 * limites do dia local, com `createdTo` exclusivo, no começo do dia seguinte
 * ao "Até". Os vazios ficam `undefined` e não vão na URL.
 */
export function toSearchParams(text, filters = EMPTY_SEARCH_FILTERS) {
  const query = normalizeSearchText(text);
  const from = parseDisplayDate(filters.from);
  const to = parseDisplayDate(filters.to);

  return {
    q: query || undefined,
    senderId: filters.person?.id || undefined,
    createdFrom: from ? from.toISOString() : undefined,
    createdTo: to ? startOfNextDay(to).toISOString() : undefined,
    conversationId: filters.conversation?.id || undefined,
    categoryId: filters.category?.id || undefined,
  };
}

/** Chave estável dos parâmetros, para saber se a busca mudou. */
export function searchKeyOf(params) {
  return JSON.stringify(params ?? null);
}

/** "01/11" de "01/11/2026". */
function shortDate(text) {
  return String(text ?? "").slice(0, 5);
}

/**
 * Rótulo do filtro de período ativo: "01/11 – 30/11" (CHAT 33.06). Com só uma
 * das datas, "Desde 01/11" ou "Até 30/11", que o frame não desenha.
 */
export function periodLabelOf(filters) {
  const hasFrom = Boolean(parseDisplayDate(filters?.from));
  const hasTo = Boolean(parseDisplayDate(filters?.to));
  if (hasFrom && hasTo) return `${shortDate(filters.from)} – ${shortDate(filters.to)}`;
  if (hasFrom) return `Desde ${shortDate(filters.from)}`;
  if (hasTo) return `Até ${shortDate(filters.to)}`;

  return null;
}

/** "1 mensagem", "4 mensagens" (CHAT 33.03 e 33.06). */
export function resultsCountLabelOf(count) {
  return count === 1 ? "1 mensagem" : `${count} mensagens`;
}

/** "Hoje", "Ontem" e "28/11" (CHAT 33.03), no fuso do aparelho. */
export function resultDateLabelOf(isoDate, now = new Date()) {
  const date = new Date(isoDate ?? NaN);
  if (Number.isNaN(date.getTime())) return "";

  const startOfDay = (value) => new Date(value.getFullYear(), value.getMonth(), value.getDate()).getTime();
  const days = Math.round((startOfDay(now) - startOfDay(date)) / 86400000);
  if (days <= 0) return "Hoje";
  if (days === 1) return "Ontem";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" }).format(date);
}

/** Nome do autor: "Você" na mensagem da própria pessoa (CHAT 33.03). */
export function resultAuthorOf(item, viewerId) {
  const author = item?.message?.author;
  if (viewerId && author?.id && author.id === viewerId) return SEARCH_TEXTS.you;

  return author?.name?.trim() || "Colega";
}

/** "Carlos Pereira · Recepção — Turno da noite": autor e conversa (CHAT 33.03). */
export function resultOriginOf(item, viewerId) {
  const author = resultAuthorOf(item, viewerId);
  const { title } = describeConversation(item?.conversation ?? {});

  return title ? `${author} · ${title}` : author;
}

/** Se o resultado é de uma solicitação ainda não aceita (FR-001a, CHAT 33.03). */
export function isRequestResult(item) {
  return Boolean(item?.requestStatus);
}

/**
 * Rota do resultado: a conversa em volta da mensagem, pelo `aroundSeq` da
 * SPEC-026 (CHAT 33.07). A solicitação abre na mesma tela da conversa, que a
 * mostra como solicitação, sem aceitá-la (SPEC-023; decisão da PO de
 * 2026-11-26).
 */
export function resultRouteOf(item) {
  const conversationId = item?.conversation?.id ?? item?.message?.conversationId;
  if (!conversationId) return null;

  const seq = item?.message?.seq;
  return Number.isInteger(seq) ? messageRouteOf(conversationId, seq) : `/chat/${encodeURIComponent(conversationId)}`;
}

/** Junta as páginas sem repetir um resultado que já veio. */
export function mergeResultPages(current, next) {
  const seen = new Set(current.map((item) => item.message?.id));

  return [...current, ...(next ?? []).filter((item) => !seen.has(item.message?.id))];
}

/**
 * Frase do estado vazio (CHAT 33.04): "Não há mensagens com “reembolso” de
 * Carlos Pereira.". O frame só desenha o texto e a pessoa; sem nenhum dos dois,
 * a frase fica de fora.
 */
export function emptyDescriptionOf(text, filters) {
  const query = normalizeSearchText(text);
  const person = filters?.person?.name;
  if (!query && !person) return null;

  const parts = ["Não há mensagens"];
  if (query) parts.push(`com “${query}”`);
  if (person) parts.push(`de ${person}`);

  return `${parts.join(" ")}.`;
}
