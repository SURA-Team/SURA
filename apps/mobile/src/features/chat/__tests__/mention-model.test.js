// Modelo das menções (SPEC-030, T038; pesquisa R3) e o destaque no balão
// (CHAT 30.08).
const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const {
  MENTION_END,
  MENTION_START,
  activeMentionQuery,
  caretAfterChange,
  codePointIndex,
  draftMentionsOf,
  insertMention,
  markMentions,
  mentionRanges,
  mentionsForSend,
  mentionsViewer,
  reconcileMentions,
  utf16Index,
} = require("@/features/chat/mention-model");

describe("activeMentionQuery", () => {
  it("acha o `@` no começo ou depois de espaço, sem espaço até o cursor", () => {
    expect(activeMentionQuery("@An", 3)).toEqual({ start: 0, end: 3, query: "An" });
    expect(activeMentionQuery("Valeu, @An", 10)).toEqual({ start: 7, end: 10, query: "An" });
    expect(activeMentionQuery("Valeu, @", 8)).toEqual({ start: 7, end: 8, query: "" });
  });

  it("ignora e-mail, texto depois de espaço e cursor fora", () => {
    expect(activeMentionQuery("bia@sura", 8)).toBeNull();
    expect(activeMentionQuery("@Ana Souza", 10)).toBeNull();
    expect(activeMentionQuery("@An", -1)).toBeNull();
    expect(activeMentionQuery("", 0)).toBeNull();
  });
});

describe("caretAfterChange", () => {
  it("põe o cursor no fim do trecho que mudou", () => {
    expect(caretAfterChange("Valeu, ", "Valeu, @")).toBe(8);
    expect(caretAfterChange("ab cd", "ab @ cd")).toBe(4);
    expect(caretAfterChange("abc", "ac")).toBe(1);
    expect(caretAfterChange("", "")).toBe(0);
  });
});

describe("posições", () => {
  it("converte entre UTF-16 e pontos de código", () => {
    const text = "👍 @Ana";
    expect(codePointIndex(text, 3)).toBe(2);
    expect(utf16Index(text, 2)).toBe(3);
    expect(utf16Index(text, 99)).toBe(-1);
  });
});

describe("inserir e acompanhar o texto", () => {
  it("insere o rótulo, anda com as menções seguintes e manda em pontos de código", () => {
    const first = insertMention("@Br e @An", [], { start: 6, end: 9 }, { type: "user", userId: "u-ana", name: "Ana Souza" });
    expect(first.text).toBe("@Br e @Ana Souza ");
    const second = insertMention(first.text, first.mentions, { start: 0, end: 3 }, { type: "user", userId: "u-bruno", name: "Bruno" });

    expect(second.text).toBe("@Bruno  e @Ana Souza ");
    expect(mentionsForSend(second.text, second.mentions)).toEqual([
      { type: "user", userId: "u-bruno", offset: 0, length: 6 },
      { type: "user", userId: "u-ana", offset: 10, length: 10 },
    ]);
  });

  it("tira a menção cujo trecho foi alterado e mantém as outras", () => {
    const { text, mentions } = insertMention("@An ok", [], { start: 0, end: 3 }, { type: "everyone" });
    expect(text).toBe("@todos  ok");

    expect(reconcileMentions(text, `oi ${text}`, mentions)).toEqual([
      expect.objectContaining({ start: 3, label: "@todos" }),
    ]);
    expect(reconcileMentions(text, "@todo  ok", mentions)).toEqual([]);
    expect(reconcileMentions(text, `${text}!`, mentions)).toHaveLength(1);
  });
});

describe("leitura de `Message.mentions`", () => {
  const body = "👍 @Ana Souza e @todos";
  const mentions = [
    { type: "everyone", offset: 15, length: 6 },
    { type: "user", userId: "u-ana", offset: 2, length: 10 },
  ];

  it("vira trechos UTF-16 na ordem do texto, sem os que não conferem", () => {
    expect(mentionRanges(body, mentions)).toEqual([
      { start: 3, end: 13, type: "user", userId: "u-ana" },
      { start: 16, end: 22, type: "everyone", userId: undefined },
    ]);
    expect(mentionRanges(body, [{ type: "user", userId: "x", offset: 0, length: 3 }])).toEqual([]);
  });

  it("marca as menções e troca a de quem lê por \"@Você\"", () => {
    expect(markMentions(body, mentions, "u-ana")).toBe(
      `👍 ${MENTION_START}@Você${MENTION_END} e ${MENTION_START}@todos${MENTION_END}`,
    );
    expect(markMentions("sem menção", undefined, "u-ana")).toBe("sem menção");
  });

  it("a edição começa com as menções da mensagem", () => {
    expect(draftMentionsOf(body, mentions)).toEqual([
      { type: "user", userId: "u-ana", start: 3, length: 10, label: "@Ana Souza" },
      { type: "everyone", start: 16, length: 6, label: "@todos" },
    ]);
  });

  it("menciona quem lê por nome ou por `@todos`, nunca na própria mensagem", () => {
    const message = { body, mentions: [mentions[1]], author: { id: "u-carlos" } };
    expect(mentionsViewer(message, "u-ana")).toBe(true);
    expect(mentionsViewer(message, "u-bruno")).toBe(false);
    expect(mentionsViewer({ ...message, mentions }, "u-bruno")).toBe(true);
    expect(mentionsViewer({ ...message, author: { id: "u-ana" } }, "u-ana")).toBe(false);
  });
});

describe("balão com menção (CHAT 30.08)", () => {
  let renderer;

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
  });

  function render(message, userId) {
    act(() => {
      renderer = create(
        React.createElement(MessageBubble, { context: { userId }, isOwn: false, message, showAuthor: true }),
      );
    });
  }

  const flatTexts = () =>
    renderer.root
      .findAllByType(Text)
      .flatMap((node) => [].concat(node.props.children))
      .filter((item) => typeof item === "string");

  const MESSAGE = {
    id: "m1",
    conversationId: "c1",
    body: "@Ana Souza consegue cobrir meu intervalo?",
    mentions: [{ type: "user", userId: "u-ana", offset: 0, length: 10 }],
    createdAt: "2026-12-19T21:24:00.000Z",
    author: { id: "u-carlos", name: "Carlos Pereira" },
  };

  it("destaca a menção sem as marcas, e \"@Você\" para quem foi mencionado", () => {
    render(MESSAGE, "u-ana");

    expect(flatTexts()).toContain("@Você");
    expect(flatTexts().join("")).not.toMatch(/[\uE000\uE001]/);
  });

  it("para os outros, mostra o nome mencionado", () => {
    render(MESSAGE, "u-bruno");

    expect(flatTexts()).toContain("@Ana Souza");
    expect(flatTexts()).not.toContain("@Você");
  });
});
