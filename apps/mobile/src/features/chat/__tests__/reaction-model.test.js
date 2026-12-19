// Modelo das reações na tela (SPEC-030, T025 e T012): a reação de quem está
// vendo, tocar de novo retira e outro emoji troca (cenários 1.2 e 1.5), o
// evento `message.reactionsUpdated` sem `reactedByMe`, a mudança local do
// `DELETE` e as reações mantidas no `message.updated` da edição. T012: os tipos
// novos de mensagem aparecem como não suportados até as histórias 4 e 5.
const {
  QUICK_REACTIONS,
  applyReactionsEvent,
  keepReactions,
  myReactionOf,
  reactionAccessibilityLabel,
  reactionToggleOf,
  withMyReaction,
} = require("@/features/chat/reaction-model");
const { MESSAGE_NOTICE, isKnownMessageKind, messageNoticeOf } = require("@/features/chat/message-change-model");

const THUMBS = "👍";
const HEART = "❤️";
const PARTY = "🎉";

const MESSAGE = Object.freeze({
  id: "m1",
  conversationId: "c1",
  body: "Pessoal, o hóspede do 304 pediu late checkout.",
  reactions: [
    { emoji: THUMBS, count: 3, reactedByMe: true },
    { emoji: HEART, count: 2, reactedByMe: false },
  ],
});

describe("reaction-model", () => {
  it("as reações rápidas são as seis do CHAT 30.01", () => {
    expect(QUICK_REACTIONS).toHaveLength(6);
    expect(QUICK_REACTIONS[0]).toBe(THUMBS);
  });

  it("acha a reação de quem está vendo", () => {
    expect(myReactionOf(MESSAGE)).toBe(THUMBS);
    expect(myReactionOf({ id: "m2" })).toBeNull();
  });

  it("tocar de novo no próprio emoji retira, em outro troca (1.2 e 1.5)", () => {
    expect(reactionToggleOf(MESSAGE, THUMBS)).toEqual({ action: "remove" });
    expect(reactionToggleOf(MESSAGE, HEART)).toEqual({ action: "set", emoji: HEART });
  });

  it("o evento de quem está vendo refaz a marca pelo actor", () => {
    const next = applyReactionsEvent(
      MESSAGE,
      {
        messageId: "m1",
        reactions: [
          { emoji: HEART, count: 3 },
          { emoji: THUMBS, count: 2 },
        ],
        actor: { userId: "u-me", emoji: HEART },
      },
      "u-me",
    );

    expect(next.reactions).toEqual([
      { emoji: HEART, count: 3, reactedByMe: true },
      { emoji: THUMBS, count: 2, reactedByMe: false },
    ]);
  });

  it("o evento de outra pessoa mantém a marca de quem está vendo", () => {
    const next = applyReactionsEvent(
      MESSAGE,
      {
        messageId: "m1",
        reactions: [
          { emoji: THUMBS, count: 3 },
          { emoji: HEART, count: 2 },
          { emoji: PARTY, count: 1 },
        ],
        actor: { userId: "u-2", emoji: PARTY },
      },
      "u-me",
    );

    expect(next.reactions.map((item) => item.reactedByMe)).toEqual([true, false, false]);
  });

  it("a retirada da última reação tira o campo; outra mensagem e a excluída ficam como estão", () => {
    const data = { messageId: "m1", reactions: [], actor: { userId: "u-me", emoji: null } };

    expect(applyReactionsEvent(MESSAGE, data, "u-me")).not.toHaveProperty("reactions");
    expect(applyReactionsEvent({ ...MESSAGE, id: "m9" }, data, "u-me")).toEqual({ ...MESSAGE, id: "m9" });
    const deleted = { id: "m1", deletion: { by: "author" } };
    expect(applyReactionsEvent(deleted, data, "u-me")).toBe(deleted);
  });

  it("a mudança local troca, retira e reordena pela contagem", () => {
    const swapped = withMyReaction(MESSAGE, HEART);
    expect(swapped.reactions).toEqual([
      { emoji: HEART, count: 3, reactedByMe: true },
      { emoji: THUMBS, count: 2, reactedByMe: false },
    ]);

    const removed = withMyReaction(MESSAGE, null);
    expect(removed.reactions).toEqual([
      { emoji: THUMBS, count: 2, reactedByMe: false },
      { emoji: HEART, count: 2, reactedByMe: false },
    ]);

    const first = withMyReaction({ id: "m3" }, PARTY);
    expect(first.reactions).toEqual([{ emoji: PARTY, count: 1, reactedByMe: true }]);
    expect(withMyReaction(first, null)).not.toHaveProperty("reactions");
    expect(withMyReaction(MESSAGE, THUMBS)).toBe(MESSAGE);
  });

  it("o message.updated da edição mantém as reações; a excluída fica sem", () => {
    const edited = { id: "m1", body: "Texto novo", editedAt: "2026-12-18T12:00:00Z" };

    expect(keepReactions(MESSAGE, edited).reactions).toBe(MESSAGE.reactions);
    expect(keepReactions(MESSAGE, { ...edited, deletion: { by: "author" } })).not.toHaveProperty("reactions");
    expect(keepReactions(MESSAGE, { ...edited, reactions: [] }).reactions).toEqual([]);
  });

  it("descreve a reação para o leitor de tela", () => {
    expect(reactionAccessibilityLabel({ emoji: THUMBS, count: 3, reactedByMe: true })).toBe(
      `${THUMBS}, 3 pessoas, inclusive você`,
    );
    expect(reactionAccessibilityLabel({ emoji: HEART, count: 1, reactedByMe: false })).toBe(`${HEART}, 1 pessoa`);
  });
});

describe("tipos novos de mensagem (T012)", () => {
  // A figurinha (`sticker`) entrou com a história 4 (T059): agora é conhecida.
  it("sticker é conhecida desde a história 4", () => {
    const message = { id: "m1", kind: "sticker", sticker: { id: "sura-01" }, mentions: [], replyTo: null };

    expect(isKnownMessageKind(message)).toBe(true);
    expect(messageNoticeOf(message)).toBeNull();
  });

  it.each(["taskCreated"])("%s aparece como não suportada até a sua história", (kind) => {
    const message = { id: "m1", kind, body: "", mentions: [], replyTo: null };

    expect(isKnownMessageKind(message)).toBe(false);
    expect(messageNoticeOf(message)).toBe(MESSAGE_NOTICE.UNSUPPORTED);
  });

  it("os campos novos não mudam a mensagem de texto", () => {
    const message = { id: "m1", kind: "text", body: "Oi @Ana", mentions: [{ type: "user", offset: 3, length: 4 }] };

    expect(isKnownMessageKind(message)).toBe(true);
    expect(messageNoticeOf(message)).toBeNull();
  });
});
