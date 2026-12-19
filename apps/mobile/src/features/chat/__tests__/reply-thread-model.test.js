// Modelos de citação e de thread (SPEC-030, T053): o que o balão mostra da
// citação (cenários 3.1 a 3.3) e a thread em tempo real (cenário 3.4).
import {
  REPLY_QUOTE_STATE,
  describeReplyQuote,
  isThreadReply,
  refreshQuotesOf,
  replyExcerptOf,
  replyJumpSeqOf,
  replyQuoteFromMessage,
} from "../reply-model";
import { applyThreadCreated, applyThreadUpdated, replyCountOf } from "../thread-model";

const AUTHOR = { id: "user-2", name: "Ana Souza" };
const message = (id, seq, extra = {}) => ({
  id,
  conversationId: "conv-1",
  seq,
  author: AUTHOR,
  body: `mensagem ${seq}`,
  createdAt: `2026-12-19T12:00:0${seq}Z`,
  ...extra,
});

describe("citação", () => {
  it("monta a citação local sem marcação, até 120 pontos de código", () => {
    const quote = replyQuoteFromMessage(message("m-1", 1, { body: `**Oi** ${"x".repeat(200)}` }));

    expect(quote).toMatchObject({ messageId: "m-1", seq: 1, author: AUTHOR, kind: "text" });
    expect(Array.from(quote.excerpt)).toHaveLength(120);
    expect(quote.excerpt.startsWith("Oi x")).toBe(true);
  });

  it("junta quebras e espaços no trecho", () => {
    expect(replyExcerptOf("linha 1\n\nlinha   2")).toBe("linha 1 linha 2");
  });

  it("descreve a citação visível, a excluída e a indisponível", () => {
    expect(describeReplyQuote({ messageId: "m-1", seq: 4, author: AUTHOR, kind: "text", excerpt: "Oi" })).toEqual({
      state: REPLY_QUOTE_STATE.AVAILABLE,
      messageId: "m-1",
      seq: 4,
      authorName: "Ana Souza",
      kind: "text",
      excerpt: "Oi",
    });
    expect(describeReplyQuote({ messageId: "m-1", seq: 4, deletion: { by: "author" } }).state).toBe(
      REPLY_QUOTE_STATE.DELETED,
    );
    expect(describeReplyQuote({ messageId: "m-1", unavailable: true })).toEqual({
      state: REPLY_QUOTE_STATE.UNAVAILABLE,
      messageId: "m-1",
      seq: null,
    });
    expect(describeReplyQuote(undefined)).toBeNull();
  });

  it("o toque leva ao `seq` da original, também da excluída, e nunca da indisponível", () => {
    expect(replyJumpSeqOf({ messageId: "m-1", seq: 4, excerpt: "Oi" })).toBe(4);
    expect(replyJumpSeqOf({ messageId: "m-1", seq: 4, deletion: { by: "author" } })).toBe(4);
    expect(replyJumpSeqOf({ messageId: "m-1", unavailable: true })).toBeNull();
  });

  it("reconhece a resposta em thread", () => {
    expect(isThreadReply(message("m-2", 2, { threadRootId: "m-1" }))).toBe(true);
    expect(isThreadReply(message("m-2", 2))).toBe(false);
  });
});

describe("thread", () => {
  it("a resposta da thread entra pelo `seq`, sem repetir e sem as de outra thread", () => {
    const items = [message("r-1", 2, { threadRootId: "root" }), message("r-3", 4, { threadRootId: "root" })];

    const next = applyThreadCreated(items, message("r-2", 3, { threadRootId: "root" }), "root");
    expect(next.map((item) => item.id)).toEqual(["r-1", "r-2", "r-3"]);
    expect(applyThreadCreated(next, next[1], "root")).toBe(next);
    expect(applyThreadCreated(next, message("x", 5, { threadRootId: "outra" }), "root")).toBe(next);
    expect(applyThreadCreated(next, message("y", 6), "root")).toBe(next);
  });

  it("o `message.updated` troca a raiz com a contagem nova e mantém as reações", () => {
    const root = message("root", 1, { reactions: [{ emoji: "👍", count: 1 }] });
    const updated = message("root", 1, { thread: { replyCount: 3 } });

    const next = applyThreadUpdated({ root, items: [] }, updated);
    expect(replyCountOf(next.root)).toBe(3);
    expect(next.root.reactions).toEqual(root.reactions);
  });

  it("o `message.updated` de uma resposta troca a resposta; o de fora não muda nada", () => {
    const state = { root: message("root", 1), items: [message("r-1", 2, { threadRootId: "root" })] };

    const deleted = message("r-1", 2, { threadRootId: "root", deletion: { by: "author" }, body: undefined });
    expect(applyThreadUpdated(state, deleted).items[0].deletion).toEqual({ by: "author" });
    expect(applyThreadUpdated(state, message("outra", 9))).toEqual(state);
  });

  it("sem thread, a contagem é zero", () => {
    expect(replyCountOf(message("m", 1))).toBe(0);
    expect(replyCountOf(message("m", 1, { thread: { replyCount: 2 } }))).toBe(2);
  });
});

describe("citação na tela quando a original muda (cenário 3.3)", () => {
  const original = message("m1", 1, { body: "**Confere** o 304?" });
  const reply = message("m2", 2, { replyTo: replyQuoteFromMessage(original) });
  const other = message("m3", 3);

  it("a exclusão troca o trecho pelo aviso", () => {
    const deletion = { by: "author", deletedAt: "2026-12-19T12:10:00Z" };
    const [, updated, untouched] = refreshQuotesOf([original, reply, other], { id: "m1", seq: 1, deletion });

    expect(updated.replyTo).toEqual({ messageId: "m1", seq: 1, deletion });
    expect(untouched).toBe(other);
  });

  it("a edição troca o trecho, sem marcação", () => {
    const [, updated] = refreshQuotesOf([original, reply], { ...original, body: "Conferido o _305_" });

    expect(updated.replyTo.excerpt).toBe("Conferido o 305");
    expect(updated.replyTo.author).toEqual(AUTHOR);
  });

  it("sem mudança no trecho e na indisponível, o mesmo array", () => {
    const list = [original, reply, message("m4", 4, { replyTo: { messageId: "m1", unavailable: true } })];

    expect(refreshQuotesOf(list, original)).toBe(list);
    const [, , unavailable] = refreshQuotesOf(list, { id: "m1", deletion: { by: "author" } });
    expect(unavailable.replyTo).toEqual({ messageId: "m1", unavailable: true });
  });
});

describe("raiz da thread atualizada pelo evento", () => {
  it("guarda o status de entrega e as marcações que o evento não traz", () => {
    const root = message("r", 1, { deliveryStatus: "read", readCount: 3, recipientsCount: 3, viewerMarks: { favorite: true } });
    const { root: next } = applyThreadUpdated({ root, items: [] }, { ...message("r", 1), thread: { replyCount: 1 } });

    expect(next.thread.replyCount).toBe(1);
    expect(next.deliveryStatus).toBe("read");
    expect(next.readCount).toBe(3);
    expect(next.viewerMarks).toEqual({ favorite: true });
  });
});
