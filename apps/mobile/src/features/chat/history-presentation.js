import {
  CONVERSATION_KIND,
  DETAIL_SEPARATOR,
  describeConversation,
} from "./conversation-presentation";
import { showsJoinedAfterStartNotice } from "./history-access";
import { openingPointOf } from "./message-model";

// Histórico e rolagem na tela da conversa (SPEC-026, história 1, T029 e T030):
// os textos dos CHAT 26.01, 26.04 e 26.05 e por onde a conversa abre. A regra
// de quem vê o quê fica no Serviço de Chat; aqui só se mostra o que ele devolve
// (constituição, princípio VIII). Nada é guardado no aparelho (DEC-017 q4).

/** Divisão de não lidas (CHAT 26.01): "3 mensagens não lidas". */
export function unreadLabelOf(count) {
  return count === 1 ? "1 mensagem não lida" : `${count} mensagens não lidas`;
}

/** Botão de ida ao fim (CHAT 26.05): "1 mensagem nova". */
export function newMessagesLabelOf(count) {
  return count === 1 ? "1 mensagem nova" : `${count} mensagens novas`;
}

/** Data do "desde" do início da conversa (CHAT 26.04): "03/03/2026". */
function formatDate(isoDate) {
  const date = new Date(isoDate);
  if (Number.isNaN(date.getTime())) return "";

  return new Intl.DateTimeFormat("pt-BR", { day: "2-digit", month: "2-digit", year: "numeric" }).format(date);
}

/**
 * O início da conversa (CHAT 26.04), quando não há mais mensagens antes:
 * `{ title, detail, presentation }` ou `null`.
 *
 * O frame desenha só a conversa 1 pra 1 ("Início da conversa com Ana Souza" e
 * "Recepcionista · Hotel Batel · desde 03/03/2026", com `createdAt` da
 * conversa). Grupo e canal não têm desenho e ficam sem o bloco até a UX/UI
 * decidir. Quem entrou depois do começo vê o aviso do CHAT 26.07 (T046), e não
 * este bloco.
 */
export function historyStartOf(conversation) {
  if (!conversation) return null;
  if (showsJoinedAfterStartNotice(conversation, { hasMoreBefore: false })) return null;

  const presentation = describeConversation(conversation);
  if (presentation.kind !== CONVERSATION_KIND.DIRECT) return null;

  const since = formatDate(conversation.createdAt);
  const detail = [presentation.detail, since ? `desde ${since}` : ""]
    .filter(Boolean)
    .join(DETAIL_SEPARATOR);

  return { title: `Início da conversa com ${presentation.title}`, detail, presentation };
}

// --- Por onde a conversa abre (T030; D4 do plano; pesquisa, R6) ---------------

/** Valor do parâmetro `open` da rota da conversa. */
export const OPEN_AT = Object.freeze({
  LATEST: "latest",
  UNREAD: "unread",
});

function toSeq(value) {
  const text = Array.isArray(value) ? value[0] : value;
  if (typeof text !== "string" || !/^\d+$/.test(text)) return null;

  return Number(text);
}

/**
 * Parâmetros da rota da conversa a partir do item da lista, para ela abrir sem
 * esperar `getConversation`: `{ open: "unread", lastReadSeq, lastSeq }` com
 * `hasUnread` e `viewer.lastReadSeq`; senão, `{ open: "latest" }`.
 */
export function openingParamsOf(item) {
  const { aroundSeq } = openingPointOf(item);
  if (aroundSeq && Number.isInteger(item?.lastSeq)) {
    return {
      open: OPEN_AT.UNREAD,
      lastReadSeq: String(item.viewer.lastReadSeq),
      lastSeq: String(item.lastSeq),
    };
  }

  return { open: OPEN_AT.LATEST };
}

/**
 * Por onde a conversa abre: `{ aroundSeq, unread }`, com `unread` igual a
 * `{ lastReadSeq, lastSeq }` para a divisão do CHAT 26.01 ou `null`. Usa os
 * parâmetros da rota, quando vieram da lista; senão, a conversa de
 * `getConversation` (aberta por outro caminho). Devolve `null` enquanto não
 * dá para saber: a tela espera a conversa antes de pedir as mensagens.
 */
export function openingOf(params, conversation) {
  const open = Array.isArray(params?.open) ? params.open[0] : params?.open;

  if (open === OPEN_AT.LATEST) return { aroundSeq: undefined, unread: null };
  if (open === OPEN_AT.UNREAD) {
    const lastReadSeq = toSeq(params.lastReadSeq);
    const lastSeq = toSeq(params.lastSeq);
    if (lastReadSeq !== null && lastSeq !== null && lastSeq > lastReadSeq) {
      return { aroundSeq: lastReadSeq + 1, unread: { lastReadSeq, lastSeq } };
    }
  }
  if (!conversation) return null;

  const { aroundSeq } = openingPointOf(conversation);
  if (!aroundSeq) return { aroundSeq: undefined, unread: null };

  return {
    aroundSeq,
    unread: { lastReadSeq: conversation.viewer.lastReadSeq, lastSeq: conversation.lastSeq },
  };
}
