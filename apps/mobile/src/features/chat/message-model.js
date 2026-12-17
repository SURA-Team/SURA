import { CHAT_ERROR_CODES, CHAT_MESSAGE_MAX_LENGTH } from "@/services/chat/chat-types";
import { dayLabelOf } from "./conversation-presentation";

// Modelo das mensagens na tela (SPEC-024): o texto que pode ser enviado, a
// ordem pelo `seq` e o que fazer com cada recusa do envio.
//
// O aplicativo valida só para responder rápido (constituição, princípio VIII):
// as mesmas regras valem no servidor (pesquisa, R10).

/** Situação de uma mensagem na tela. */
export const MESSAGE_STATUS = Object.freeze({
  SENT: "sent",
  SENDING: "sending",
  FAILED: "failed",
  // Escrita sem conexão: espera a conexão voltar para ser enviada sozinha
  // (FR-010; DEC-111; CHAT 24.09).
  WAITING: "waiting",
});

/** Recusas que mudam o rodapé da conversa (T055). */
export const SEND_REFUSAL = Object.freeze({
  // HTTP 404: quem enviou não participa mais da conversa.
  REMOVED: "removed",
  // HTTP 403 ou 409 `CONVERSATION_ACTION_NOT_ALLOWED`: não pode escrever nela.
  CANNOT_WRITE: "cannot-write",
});

/** Tamanho em pontos de código Unicode, a contagem do servidor (pesquisa, R10). */
export function codePointLengthOf(text) {
  return Array.from(text ?? "").length;
}

export function exceedsMessageLimit(text) {
  return codePointLengthOf(text) > CHAT_MESSAGE_MAX_LENGTH;
}

/** Texto que pode ser enviado: não vazio, não só com espaços e dentro do limite. */
export function isSendableText(text) {
  return typeof text === "string" && text.trim().length > 0 && !exceedsMessageLimit(text);
}

/**
 * O que fazer quando o envio falha: `{ canRetry, refusal }`.
 *
 * - Sem rede, tempo esgotado (`status` 0), falha do servidor (5xx) e sessão
 *   encerrada: "Tentar novamente" com o mesmo `clientMessageId` (cenário 3.5;
 *   CHAT 24.07). A mensagem escrita sem conexão não chega aqui: espera a
 *   conexão e é enviada sozinha (`isConnectionFailure`; pesquisa, R15).
 * - 404: a pessoa não participa mais; 403 e 409 `CONVERSATION_ACTION_NOT_ALLOWED`:
 *   não pode escrever. Tentar novamente daria a mesma recusa.
 * - 400 e 409 `MESSAGE_CLIENT_ID_CONFLICT`: a mesma mensagem nunca seria aceita.
 */
export function sendFailureOf(error) {
  const status = error?.status;

  if (status === 404) return { canRetry: false, refusal: SEND_REFUSAL.REMOVED };
  if (
    status === 403 ||
    (status === 409 && error?.code === CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED)
  ) {
    return { canRetry: false, refusal: SEND_REFUSAL.CANNOT_WRITE };
  }
  if (status === 400 || status === 409) return { canRetry: false, refusal: null };

  return { canRetry: true, refusal: null };
}

/** Falha de rede ou tempo esgotado: a requisição não chegou ao servidor. */
export function isConnectionFailure(error) {
  return !error?.status;
}

/**
 * Recusa do servidor a uma mensagem só (4xx que não é sessão encerrada): no
 * envio automático, marca só aquela mensagem, e as seguintes continuam
 * (pesquisa, R15). Falha de rede, do servidor (5xx) ou da renovação da sessão
 * marca aquela e as seguintes.
 */
export function isMessageRefusal(error) {
  const status = error?.status;

  return Boolean(status) && status >= 400 && status < 500 && status !== 401;
}

/** Insere a mensagem na posição do `seq`, sem repetir o `id`. */
export function insertBySeq(messages, message) {
  if (messages.some((item) => item.id === message.id)) return messages;

  const index = messages.findIndex((item) => item.seq > message.seq);
  if (index === -1) return [...messages, message];

  return [...messages.slice(0, index), message, ...messages.slice(index)];
}

/** Avança `seq` enquanto a próxima mensagem já estiver na lista. */
export function contiguousSeqOf(messages, seq) {
  const known = new Set(messages.map((item) => item.seq));
  let current = seq;

  while (known.has(current + 1)) current += 1;

  return current;
}

export function lastSeqOf(messages) {
  return messages.length > 0 ? messages[messages.length - 1].seq : 0;
}

/**
 * Linha do tempo da área das mensagens, agrupada pela divisão de data: os
 * avisos do histórico e as mensagens confirmadas, pela data e hora do servidor
 * e, entre mensagens, pelo `seq`; no fim, as que ainda não foram confirmadas,
 * na ordem em que foram escritas.
 *
 * @returns {{ day: string, entries: object[] }[]} cada entrada é
 *   `{ kind: "notice", notice }` ou `{ kind: "message", message, status }`.
 */
export function buildTimeline({ notices = [], messages = [], pending = [] }, now = new Date()) {
  const entries = [];
  const queue = [...notices]
    .filter((notice) => notice.occurredAt)
    .sort((a, b) => Date.parse(a.occurredAt) - Date.parse(b.occurredAt));
  let noticeIndex = 0;

  for (const message of messages) {
    while (
      noticeIndex < queue.length &&
      Date.parse(queue[noticeIndex].occurredAt) <= Date.parse(message.createdAt)
    ) {
      entries.push({ kind: "notice", at: queue[noticeIndex].occurredAt, notice: queue[noticeIndex] });
      noticeIndex += 1;
    }
    entries.push({ kind: "message", at: message.createdAt, message, status: MESSAGE_STATUS.SENT });
  }
  for (; noticeIndex < queue.length; noticeIndex += 1) {
    entries.push({ kind: "notice", at: queue[noticeIndex].occurredAt, notice: queue[noticeIndex] });
  }
  for (const item of pending) {
    entries.push({ kind: "message", at: item.createdAt, message: item, status: item.status, pending: item });
  }

  const groups = [];
  for (const entry of entries) {
    const day = dayLabelOf(entry.at, now);
    const last = groups[groups.length - 1];
    if (last && last.day === day) last.entries.push(entry);
    else groups.push({ day, entries: [entry] });
  }

  return groups;
}

// --- Histórico e rolagem (SPEC-026, T028; pesquisa, R6) ----------------------

/**
 * Por onde abrir a conversa (D4 do plano): com `hasUnread` e
 * `viewer.lastReadSeq`, a janela em volta da primeira não lida
 * (`{ aroundSeq: lastReadSeq + 1 }`); senão, as mais recentes (`{}`).
 */
export function openingPointOf(conversation) {
  const lastReadSeq = conversation?.viewer?.lastReadSeq;

  if (!conversation?.hasUnread || !Number.isInteger(lastReadSeq) || lastReadSeq < 0) return {};

  return { aroundSeq: lastReadSeq + 1 };
}

/**
 * A divisão de não lidas (CHAT 26.01): `{ seq, count }`, com `seq` da primeira
 * mensagem carregada depois de `lastReadSeq` e `count = lastSeq - lastReadSeq`,
 * a mesma conta do contador da SPEC-028. Sem mensagem não lida carregada ou
 * sem contagem positiva, `null`.
 */
export function unreadDividerOf(messages, { lastReadSeq, lastSeq } = {}) {
  if (!Number.isInteger(lastReadSeq) || !Number.isInteger(lastSeq)) return null;

  const count = lastSeq - lastReadSeq;
  if (count <= 0) return null;

  const first = messages.find((item) => item.seq > lastReadSeq);

  return first ? { seq: first.seq, count } : null;
}

/**
 * Põe a divisão de não lidas na linha do tempo de `buildTimeline`, como a
 * entrada `{ kind: "unread", count }` logo antes da mensagem de `divider.seq`,
 * no grupo da data dela. Sem divisão ou sem a mensagem, devolve a mesma linha.
 */
export function withUnreadDivider(groups, divider) {
  if (!divider) return groups;

  let placed = false;
  const result = groups.map((group) => {
    if (placed) return group;

    const index = group.entries.findIndex(
      (entry) => entry.kind === "message" && !entry.pending && entry.message.seq === divider.seq,
    );
    if (index === -1) return group;

    placed = true;
    const unread = { kind: "unread", at: group.entries[index].at, count: divider.count };

    return {
      ...group,
      entries: [...group.entries.slice(0, index), unread, ...group.entries.slice(index)],
    };
  });

  return placed ? result : groups;
}
