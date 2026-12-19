import { plainText } from "@/features/chat/markdown";
import { STICKER_PREVIEW_TEXT } from "./sticker-model";

/**
 * Citação no campo de escrever e no balão (SPEC-030, história 3; pesquisa R4).
 *
 * O servidor monta `replyTo` na leitura, para cada pessoa: a edição e a
 * exclusão da original aparecem na citação, e a original de antes da entrada de
 * quem lê, ou expurgada, vem só com `unavailable`. O aparelho só mostra o que
 * veio (princípio VIII). A citação local, montada da mensagem escolhida, serve
 * ao campo de escrever e ao balão ainda não confirmado, como o servidor a
 * devolverá.
 */

export const REPLY_EXCERPT_MAX_LENGTH = 120;

/** Formas de `replyTo` (contrato, `MessageReplyTo`). */
export const REPLY_QUOTE_STATE = Object.freeze({
  AVAILABLE: "available",
  DELETED: "deleted",
  UNAVAILABLE: "unavailable",
});

/** O começo do texto sem marcação, com espaços juntados, até 120 pontos de código. */
export function replyExcerptOf(body) {
  if (typeof body !== "string") return undefined;
  const plain = plainText(body).split(/\s+/).filter(Boolean).join(" ");

  return Array.from(plain).slice(0, REPLY_EXCERPT_MAX_LENGTH).join("");
}

/**
 * `MessageReplyTo` de uma mensagem que o colaborador vê agora: para o campo de
 * escrever e para o balão pendente. Excluída, só o aviso.
 */
export function replyQuoteFromMessage(message) {
  if (!message?.id) return null;
  if (message.deletion) return { messageId: message.id, seq: message.seq, deletion: message.deletion };

  const kind = message.kind ?? "text";
  return {
    messageId: message.id,
    seq: message.seq,
    ...(message.author ? { author: message.author } : {}),
    kind,
    ...(kind === "text" ? { excerpt: replyExcerptOf(message.body) } : {}),
  };
}

/**
 * O que o balão mostra da citação: o estado, o nome do autor, o trecho e o
 * `seq` para ir até a original (cenário 3.2). Indisponível não leva a lugar
 * nenhum; excluída leva ao aviso na conversa.
 */
export function describeReplyQuote(replyTo) {
  if (!replyTo?.messageId) return null;
  if (replyTo.unavailable) {
    return { state: REPLY_QUOTE_STATE.UNAVAILABLE, messageId: replyTo.messageId, seq: null };
  }
  if (replyTo.deletion) {
    return {
      state: REPLY_QUOTE_STATE.DELETED,
      messageId: replyTo.messageId,
      seq: Number.isInteger(replyTo.seq) ? replyTo.seq : null,
      deletion: replyTo.deletion,
    };
  }

  return {
    state: REPLY_QUOTE_STATE.AVAILABLE,
    messageId: replyTo.messageId,
    seq: Number.isInteger(replyTo.seq) ? replyTo.seq : null,
    authorName: replyTo.author?.name ?? null,
    kind: replyTo.kind ?? "text",
    // SPEC-030: a figurinha não tem trecho; a citação diz "Figurinha"
    // (pendente da PO e da UX/UI, plano, pendência 6).
    excerpt: replyTo.kind === "sticker" ? STICKER_PREVIEW_TEXT : (replyTo.excerpt ?? ""),
  };
}

/** Para onde o toque no trecho citado leva: o `seq` da original, ou nada. */
export function replyJumpSeqOf(replyTo) {
  const quote = describeReplyQuote(replyTo);

  return quote && quote.state !== REPLY_QUOTE_STATE.UNAVAILABLE ? quote.seq : null;
}

/**
 * `message.updated` da original: as respostas já na tela que a citam passam a
 * mostrar a edição ou o aviso da exclusão, como o servidor as devolve na
 * próxima leitura (cenário 3.3). A citação indisponível continua indisponível.
 * Devolve o mesmo array quando nada muda.
 */
export function refreshQuotesOf(messages, original) {
  if (!original?.id) return messages;
  let changed = false;
  const next = messages.map((message) => {
    const replyTo = message?.replyTo;
    if (!replyTo || replyTo.messageId !== original.id || replyTo.unavailable) return message;
    const quote = original.deletion
      ? { messageId: original.id, seq: replyTo.seq ?? original.seq, deletion: original.deletion }
      : { ...replyTo, ...(replyTo.kind === "text" ? { excerpt: replyExcerptOf(original.body) } : {}) };
    if (
      quote.excerpt === replyTo.excerpt &&
      Boolean(quote.deletion) === Boolean(replyTo.deletion) &&
      quote.deletion?.by === replyTo.deletion?.by
    ) {
      return message;
    }
    changed = true;
    return { ...message, replyTo: quote };
  });

  return changed ? next : messages;
}

/** A resposta em thread fica fora da lista principal (N6). */
export function isThreadReply(message) {
  return Boolean(message?.threadRootId);
}
