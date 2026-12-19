import { CONVERSATION_TYPE } from "@/services/chat/chat-types";

/**
 * Menções no campo de escrever e no balão (SPEC-030, história 2; pesquisa R3).
 *
 * O campo guarda cada menção com a posição em unidades do texto do JavaScript
 * (`start` e `length`, UTF-16) e o rótulo inserido (`label`). O contrato conta
 * pontos de código Unicode, como o servidor: a conversão é feita no envio
 * (`mentionsForSend`) e na leitura (`mentionRanges`).
 *
 * A regra vale no servidor (princípio VIII): aqui só se oferece quem participa
 * e `@todos` quando a pessoa pode usá-lo, e se descarta a menção cujo trecho foi
 * alterado. Texto com `@` sem item na lista é texto comum (cenário 2.5).
 */

export const MENTION_TYPE = Object.freeze({ USER: "user", EVERYONE: "everyone" });
export const MENTION_EVERYONE_LABEL = "@todos";
// A menção a quem lê aparece como "@Você" (CHAT 30.08).
export const MENTION_SELF_LABEL = "@Você";
// Marcas de uso privado em volta da menção, para o texto formatado destacá-la
// depois da leitura da marcação (SPEC-032).
export const MENTION_START = "\uE000";
export const MENTION_END = "\uE001";

const MENTION_PREFIX = "@";
const MAX_QUERY_LENGTH = 40;
const MAX_SUGGESTIONS = 20;
const EVERYONE_KEYWORD = "todos";

function normalize(value) {
  return String(value ?? "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function isSpace(char) {
  return /\s/.test(char);
}

/** Posição em pontos de código do índice UTF-16 `index` de `text`. */
export function codePointIndex(text, index) {
  return Array.from(text.slice(0, index)).length;
}

/** Índice UTF-16 da posição `codePoints` (pontos de código) de `text`. */
export function utf16Index(text, codePoints) {
  let index = 0;
  let counted = 0;
  while (counted < codePoints && index < text.length) {
    index += text.codePointAt(index) > 0xffff ? 2 : 1;
    counted += 1;
  }

  return counted === codePoints ? index : -1;
}

/**
 * O `@` que está sendo digitado antes do cursor, ou `null`: o `@` no começo do
 * texto ou depois de um espaço, sem espaço entre ele e o cursor.
 *
 * @returns {{ start: number, end: number, query: string } | null}
 */
export function activeMentionQuery(text, caret) {
  if (typeof text !== "string" || !Number.isInteger(caret) || caret < 1 || caret > text.length) {
    return null;
  }

  for (let index = caret - 1; index >= 0 && caret - index <= MAX_QUERY_LENGTH + 1; index -= 1) {
    const char = text[index];
    if (isSpace(char)) return null;
    if (char === MENTION_PREFIX) {
      if (index > 0 && !isSpace(text[index - 1])) return null;
      return { start: index, end: caret, query: text.slice(index + 1, caret) };
    }
  }

  return null;
}

/** Se o nome tem uma palavra que começa com a busca (sem acento e sem caixa). */
function matchesName(name, query) {
  if (!query) return true;
  const wanted = normalize(query);
  const full = normalize(name);
  if (full.startsWith(wanted)) return true;

  return full.split(/\s+/).some((word) => word.startsWith(wanted));
}

/**
 * O que a lista de sugestões mostra (CHAT 30.06, 30.07 e 30.09).
 *
 * - `people`: quem participa hoje, menos quem escreve, pelo nome.
 * - `everyone`: `@todos` em grupo e, no canal, só para quem publica (DEC-008
 *   q1); nunca na conversa 1 pra 1. Fica no fim da lista sempre que há alguém
 *   nela (CHAT 30.06, com "@An") ou quando a busca é o começo de "todos"; sem
 *   ninguém com o nome, a lista fica vazia (CHAT 30.07).
 * - `everyoneBlocked`: no canal, para quem não publica, a nota "Só quem pode
 *   escrever no canal usa @todos." no lugar da opção (CHAT 30.09).
 *
 * @param {string} query o que foi digitado depois do `@`.
 * @param {Array<{ profile: { id: string, name: string } }>} participants
 */
export function mentionSuggestions(query, participants, { viewerId, conversationType, canPublish }) {
  const people = (participants ?? [])
    .filter((item) => item?.profile?.id && item.profile.id !== viewerId)
    .filter((item) => matchesName(item.profile.name, query))
    .slice(0, MAX_SUGGESTIONS);
  const asksEveryone = people.length > 0 || EVERYONE_KEYWORD.startsWith(normalize(query));
  const isGroup = conversationType === CONVERSATION_TYPE.GROUP;
  const isChannel = conversationType === CONVERSATION_TYPE.CHANNEL;
  const everyone = asksEveryone && (isGroup || (isChannel && canPublish));

  return {
    people,
    everyone,
    everyoneBlocked: asksEveryone && isChannel && !canPublish,
  };
}

/** Rótulo inserido no texto para a pessoa ou para `@todos`. */
export function mentionLabel(target) {
  if (target?.type === MENTION_TYPE.EVERYONE) return MENTION_EVERYONE_LABEL;

  return `${MENTION_PREFIX}${String(target?.name ?? "").trim()}`;
}

/**
 * Troca o `@busca` pelo rótulo escolhido e um espaço, e guarda a menção.
 *
 * @param {string} text
 * @param {Array} mentions as menções do campo (UTF-16).
 * @param {{ start: number, end: number }} query o trecho de `activeMentionQuery`.
 * @param {{ type: string, userId?: string, name?: string }} target
 * @returns {{ text: string, mentions: Array, caret: number }}
 */
export function insertMention(text, mentions, query, target) {
  const label = mentionLabel(target);
  const insertion = `${label} `;
  const nextText = `${text.slice(0, query.start)}${insertion}${text.slice(query.end)}`;
  const delta = insertion.length - (query.end - query.start);
  const kept = (mentions ?? [])
    .filter((item) => item.start + item.length <= query.start || item.start >= query.end)
    .map((item) => (item.start >= query.end ? { ...item, start: item.start + delta } : item));
  const added = {
    type: target.type,
    ...(target.type === MENTION_TYPE.USER ? { userId: target.userId } : {}),
    start: query.start,
    length: label.length,
    label,
  };

  return {
    text: nextText,
    mentions: [...kept, added].sort((a, b) => a.start - b.start),
    caret: query.start + insertion.length,
  };
}

/**
 * O cursor depois de uma troca do texto: o fim do trecho que mudou. Serve
 * quando o campo não avisa a seleção ao digitar (como no navegador); a seleção
 * avisada depois prevalece.
 */
export function caretAfterChange(previousText, nextText) {
  const previous = previousText ?? "";
  const next = nextText ?? "";
  let suffix = 0;
  const limit = Math.min(previous.length, next.length);
  while (suffix < limit && previous[previous.length - 1 - suffix] === next[next.length - 1 - suffix]) {
    suffix += 1;
  }
  let prefix = 0;
  while (prefix < limit - suffix && previous[prefix] === next[prefix]) prefix += 1;

  return Math.max(prefix, next.length - suffix);
}

/**
 * Acompanha a troca do texto: a menção antes do trecho alterado fica, a depois
 * anda junto, e a que tocou no trecho alterado sai (pesquisa R3).
 */
export function reconcileMentions(previousText, nextText, mentions) {
  if (!mentions?.length || previousText === nextText) return mentions ?? [];

  const limit = Math.min(previousText.length, nextText.length);
  let prefix = 0;
  while (prefix < limit && previousText[prefix] === nextText[prefix]) prefix += 1;
  let suffix = 0;
  while (
    suffix < limit - prefix &&
    previousText[previousText.length - 1 - suffix] === nextText[nextText.length - 1 - suffix]
  ) {
    suffix += 1;
  }
  const changedEnd = previousText.length - suffix;
  const delta = nextText.length - previousText.length;

  return mentions
    .map((item) => {
      const end = item.start + item.length;
      if (end <= prefix) return item;
      if (item.start >= changedEnd) return { ...item, start: item.start + delta };

      return null;
    })
    .filter((item) => item && nextText.slice(item.start, item.start + item.length) === item.label);
}

/** As menções do campo no formato do contrato, em pontos de código. */
export function mentionsForSend(text, mentions) {
  return (mentions ?? [])
    .filter((item) => text.slice(item.start, item.start + item.length) === item.label)
    .map((item) => ({
      type: item.type,
      ...(item.type === MENTION_TYPE.USER ? { userId: item.userId } : {}),
      offset: codePointIndex(text, item.start),
      length: Array.from(item.label).length,
    }));
}

/**
 * `Message.mentions` (pontos de código) como trechos UTF-16 de `body`, na ordem
 * do texto. Trecho que não confere com o texto é ignorado.
 */
export function mentionRanges(body, mentions) {
  if (typeof body !== "string" || !Array.isArray(mentions)) return [];

  const ranges = [];
  for (const item of mentions) {
    const start = utf16Index(body, item?.offset);
    const end = start < 0 ? -1 : utf16Index(body, item.offset + item.length);
    if (start < 0 || end <= start || body[start] !== MENTION_PREFIX) continue;
    ranges.push({ start, end, type: item.type, userId: item.userId });
  }
  ranges.sort((a, b) => a.start - b.start);

  return ranges.filter((item, index) => index === 0 || item.start >= ranges[index - 1].end);
}

/** As menções do campo vindas da mensagem em edição (UTF-16, com rótulo). */
export function draftMentionsOf(body, mentions) {
  return mentionRanges(body, mentions).map((range) => ({
    type: range.type,
    ...(range.type === MENTION_TYPE.USER ? { userId: range.userId } : {}),
    start: range.start,
    length: range.end - range.start,
    label: body.slice(range.start, range.end),
  }));
}

/**
 * O texto com as menções entre `MENTION_START` e `MENTION_END`, para o texto
 * formatado destacá-las; a menção a quem lê vira "@Você" (CHAT 30.08).
 */
export function markMentions(body, mentions, viewerId) {
  const ranges = mentionRanges(body, mentions);
  if (ranges.length === 0) return body;

  let marked = "";
  let cursor = 0;
  for (const range of ranges) {
    const isSelf = range.type === MENTION_TYPE.USER && viewerId && range.userId === viewerId;
    const label = isSelf ? MENTION_SELF_LABEL : body.slice(range.start, range.end);
    marked += `${body.slice(cursor, range.start)}${MENTION_START}${label}${MENTION_END}`;
    cursor = range.end;
  }

  return `${marked}${body.slice(cursor)}`;
}

/**
 * Se a mensagem recebida menciona quem lê, por nome ou por `@todos`: o balão
 * ganha o destaque (CHAT 30.08).
 */
export function mentionsViewer(message, viewerId) {
  if (!message || !viewerId || message.author?.id === viewerId) return false;

  return mentionRanges(message.body, message.mentions).some(
    (range) => range.type === MENTION_TYPE.EVERYONE || range.userId === viewerId,
  );
}
