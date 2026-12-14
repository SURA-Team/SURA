import { CONVERSATION_TYPE } from "@/services/chat/chat-types";

// Regras de apresentação das mensagens fixadas (SPEC-034, T032), sem tela e sem
// texto: o que mostrar vem do servidor (`canPinMessages`, `expiresAt`;
// constituição, princípio VIII), e aqui só se decide, a partir disso, qual
// variante a tela usa. Os textos ficam com as telas (T034 e T035), tirados dos
// frames CHAT 34.05 a 34.07 na conferência com o Figma (T037).

/**
 * Quem pode fixar, para o estado vazio da lista de fixadas (cenário 1.9,
 * FR-001): o texto do CHAT 34.07 troca conforme o tipo de conversa.
 */
export const PIN_AUDIENCE = Object.freeze({
  /** Grupo: o dono. */
  GROUP_OWNER: "groupOwner",
  /** Canal: quem gerencia o canal (ADR-063). */
  CHANNEL_MANAGER: "channelManager",
  /** Conversa 1 pra 1: os dois participantes. */
  BOTH_PARTICIPANTS: "bothParticipants",
});

const AUDIENCE_BY_TYPE = Object.freeze({
  [CONVERSATION_TYPE.GROUP]: PIN_AUDIENCE.GROUP_OWNER,
  [CONVERSATION_TYPE.CHANNEL]: PIN_AUDIENCE.CHANNEL_MANAGER,
  [CONVERSATION_TYPE.DIRECT]: PIN_AUDIENCE.BOTH_PARTICIPANTS,
});

/** `PIN_AUDIENCE` da conversa, ou `null` para tipo desconhecido. */
export function pinAudienceOf(conversation) {
  return AUDIENCE_BY_TYPE[conversation?.type] ?? null;
}

// --- Prazo da fixada ----------------------------------------------------------

/** Dia em que a fixada vence, em relação a hoje, no fuso do aparelho. */
export const PIN_EXPIRY_DAY = Object.freeze({
  TODAY: "today",
  TOMORROW: "tomorrow",
  LATER: "later",
});

const DAY_MS = 24 * 60 * 60 * 1000;

function timeOf(value) {
  const time = new Date(value ?? NaN).getTime();

  return Number.isNaN(time) ? null : time;
}

function startOfDay(time) {
  const date = new Date(time);

  return new Date(date.getFullYear(), date.getMonth(), date.getDate()).getTime();
}

/**
 * Partes do prazo da fixada, para o rótulo da lista (CHAT 34.06), a partir de
 * `expiresAt`: `{ always: true }` sem prazo (`always`); senão `{ always: false,
 * day, date, time }`, com `day` em `PIN_EXPIRY_DAY`, `date` como "07/12" e
 * `time` como "09:20", no fuso do aparelho. `null` com `expiresAt` inválido.
 *
 * @param {{ expiresAt?: string }} pinned `PinnedMessage`.
 * @param {number} [now] agora, em milissegundos.
 */
export function pinExpiryOf(pinned, now = Date.now()) {
  if (pinned?.expiresAt === undefined || pinned?.expiresAt === null) return { always: true };

  const expires = timeOf(pinned.expiresAt);
  if (expires === null) return null;

  const days = Math.round((startOfDay(expires) - startOfDay(now)) / DAY_MS);
  let day = PIN_EXPIRY_DAY.LATER;
  if (days <= 0) day = PIN_EXPIRY_DAY.TODAY;
  else if (days === 1) day = PIN_EXPIRY_DAY.TOMORROW;

  const date = new Date(expires);

  return {
    always: false,
    day,
    date: new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit" }).format(date),
    time: new Intl.DateTimeFormat("pt-BR", { hour: "2-digit", minute: "2-digit" }).format(date),
  };
}

/** Se a fixada ainda vale em `now`: sem `expiresAt`, sempre; senão, até ele. */
export function isPinCurrent(pinned, now = Date.now()) {
  if (pinned?.expiresAt === undefined || pinned?.expiresAt === null) return true;

  const expires = timeOf(pinned.expiresAt);

  return expires !== null && expires > now;
}

/** As fixadas que ainda valem em `now`, na ordem recebida do servidor. */
export function currentPinnedMessages(pinnedMessages, now = Date.now()) {
  const list = Array.isArray(pinnedMessages) ? pinnedMessages : [];

  return list.filter((pinned) => isPinCurrent(pinned, now));
}

/**
 * Milissegundos até a próxima fixada vencer, ou `null` se nenhuma tem prazo.
 * Nunca negativo.
 */
export function nextPinExpiryDelay(pinnedMessages, now = Date.now()) {
  let next = null;
  for (const pinned of Array.isArray(pinnedMessages) ? pinnedMessages : []) {
    const expires = timeOf(pinned?.expiresAt);
    if (expires !== null && (next === null || expires < next)) next = expires;
  }

  return next === null ? null : Math.max(0, next - now);
}

// --- Marcações pessoais (`viewerMarks`) -----------------------------------------
//
// Favorita e categorias da pessoa na mensagem (SPEC-034, T050; pesquisa, R7).
// O servidor só manda `viewerMarks` nas respostas REST feitas a ela; a mensagem
// que chega por evento vem sem o campo, e o aparelho mantém o que já conhece.

/** Ação de favorita que o menu da mensagem oferece (cenários 2.1 e 2.4). */
export const FAVORITE_ACTION = Object.freeze({
  FAVORITE: "favorite",
  UNFAVORITE: "unfavorite",
});

const NO_MARKS = Object.freeze({ favorite: false, categories: Object.freeze([]) });

/** `viewerMarks` da mensagem; sem o campo, nem favorita nem em categoria. */
export function viewerMarksOf(message) {
  const marks = message?.viewerMarks;
  if (!marks) return NO_MARKS;

  return {
    favorite: marks.favorite === true,
    categories: Array.isArray(marks.categories) ? marks.categories : NO_MARKS.categories,
  };
}

/** Se a mensagem é favorita de quem a vê. */
export function isFavoriteMessage(message) {
  return viewerMarksOf(message).favorite;
}

/** "Favoritar" ou "Desfavoritar", pelo `viewerMarks` (`FAVORITE_ACTION`). */
export function favoriteActionOf(message) {
  return isFavoriteMessage(message) ? FAVORITE_ACTION.UNFAVORITE : FAVORITE_ACTION.FAVORITE;
}

/**
 * A mensagem com a favorita trocada e as categorias mantidas. Devolve a mesma
 * mensagem quando nada muda.
 */
export function withFavorite(message, favorite) {
  if (!message) return message;

  const marks = viewerMarksOf(message);
  if (message.viewerMarks && marks.favorite === Boolean(favorite)) return message;

  return { ...message, viewerMarks: { ...marks, favorite: Boolean(favorite) } };
}

/**
 * A versão nova da mesma mensagem (troca pelo `id`, como no `message.updated`
 * da SPEC-031) com o `viewerMarks` que o aparelho já conhecia, quando ela vem
 * sem o campo (pesquisa, R7).
 */
export function keepViewerMarks(previous, next) {
  if (!next || next.viewerMarks || !previous?.viewerMarks) return next;

  return { ...next, viewerMarks: previous.viewerMarks };
}

// --- Listas de mensagens salvas -------------------------------------------------

/** Junta a página seguinte às mensagens salvas já carregadas, sem repetir a mensagem. */
export function mergeSavedPages(items, nextItems) {
  const known = new Set((items ?? []).map((item) => item?.message?.id));
  const added = (nextItems ?? []).filter((item) => !known.has(item?.message?.id));

  return added.length === 0 ? items ?? [] : [...(items ?? []), ...added];
}
