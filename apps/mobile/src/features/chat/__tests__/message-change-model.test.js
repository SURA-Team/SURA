// Modelo da edição e da exclusão de mensagens (SPEC-031, T020 e T021): `kind`,
// editada, excluída, o prazo por `editableUntil` e as ações permitidas (CHAT
// 31.01 a 31.04 e 31.11), e as trocas pelo `id` do `message.updated`.
const {
  applyUpdatedPreviews,
  deletionByOf,
  isEditedMessage,
  isKnownMessageKind,
  MESSAGE_NOTICE,
  messageChangeActionsOf,
  messageNoticeOf,
  previewFromUpdatedMessage,
  remainingEditMsOf,
  replaceKnownMessages,
  replaceMessageById,
} = require("@/features/chat/message-change-model");

const NOW = Date.parse("2026-12-04T12:10:00Z");
const ANA = { id: "user-1", name: "Ana Lima", status: "active" };
const BRUNO = { id: "user-2", name: "Bruno Costa", status: "active" };

const message = (changes = {}) => ({
  id: "msg-1",
  conversationId: "conv-1",
  seq: 42,
  author: ANA,
  kind: "text",
  body: "Bom dia",
  createdAt: "2026-12-04T12:00:00Z",
  editableUntil: "2026-12-04T12:15:00Z",
  ...changes,
});
const deleted = (by) => {
  const { body: _body, editableUntil: _until, ...rest } = message();

  return { ...rest, deletion: { by, deletedAt: "2026-12-04T12:05:00Z" } };
};
const viewer = (changes = {}) => ({ canPublish: true, canModerateMessages: false, ...changes });
const actions = (target, options = {}) =>
  messageChangeActionsOf(target, { viewerId: ANA.id, viewer: viewer(), now: NOW, ...options });

describe("situação da mensagem", () => {
  it("kind conhecido, desconhecido e ausente (DEC-100 q2)", () => {
    expect(isKnownMessageKind(message())).toBe(true);
    expect(isKnownMessageKind(message({ kind: undefined }))).toBe(true);
    expect(isKnownMessageKind(message({ kind: "poll" }))).toBe(false);
  });

  it("editada só com editedAt e sem deletion (DEC-004 q3)", () => {
    expect(isEditedMessage(message())).toBe(false);
    expect(isEditedMessage(message({ editedAt: "2026-12-04T12:03:00Z" }))).toBe(true);
    expect(isEditedMessage({ ...deleted("author"), editedAt: "2026-12-04T12:03:00Z" })).toBe(false);
  });

  it("o aviso no lugar do conteúdo: apagada, removida e tipo desconhecido (CHAT 31.10)", () => {
    expect(deletionByOf(message())).toBeNull();
    expect(deletionByOf(deleted("moderation"))).toBe("moderation");
    expect(messageNoticeOf(message())).toBeNull();
    expect(messageNoticeOf(deleted("author"))).toBe(MESSAGE_NOTICE.DELETED_BY_AUTHOR);
    expect(messageNoticeOf(deleted("moderation"))).toBe(MESSAGE_NOTICE.REMOVED_BY_MODERATION);
    expect(messageNoticeOf(message({ kind: "poll" }))).toBe(MESSAGE_NOTICE.UNSUPPORTED);
  });

  it("(cenário 1.7) o tempo restante vem de editableUntil, nunca negativo", () => {
    expect(remainingEditMsOf(message(), NOW)).toBe(5 * 60 * 1000);
    expect(remainingEditMsOf(message(), Date.parse("2026-12-04T12:20:00Z"))).toBe(0);
    expect(remainingEditMsOf(message({ editableUntil: undefined }), NOW)).toBe(0);
  });
});

describe("ações permitidas", () => {
  it("(CHAT 31.01) a própria mensagem no prazo: editar e excluir", () => {
    expect(actions(message())).toEqual({ edit: true, delete: true, remove: false, isOffline: false });
  });

  it("(CHAT 31.02, cenários 1.3 e 2.2) a própria mensagem depois do prazo: nenhuma", () => {
    const late = actions(message(), { now: Date.parse("2026-12-04T12:15:00.001Z") });

    expect(late).toEqual({ edit: false, delete: false, remove: false, isOffline: false });
    // Sem editableUntil (o servidor só manda ao autor), também nenhuma.
    expect(actions(message({ editableUntil: undefined })).edit).toBe(false);
  });

  it("sem poder escrever, a própria mensagem só pode ser excluída (pesquisa, R4; N3)", () => {
    expect(actions(message(), { viewer: viewer({ canPublish: false }) })).toMatchObject({
      edit: false,
      delete: true,
    });
  });

  it("a própria mensagem segue a regra do autor, mesmo para quem modera (N4)", () => {
    const late = actions(message(), {
      viewer: viewer({ canModerateMessages: true }),
      now: Date.parse("2026-12-04T13:00:00Z"),
    });

    expect(late).toEqual({ edit: false, delete: false, remove: false, isOffline: false });
  });

  it("(CHAT 31.03 e 31.04, cenários 1.4 e 3.3) a de outra pessoa: só remover, com canModerateMessages", () => {
    const fromBruno = message({ author: BRUNO, editableUntil: undefined });

    expect(actions(fromBruno)).toEqual({ edit: false, delete: false, remove: false, isOffline: false });
    expect(actions(fromBruno, { viewer: viewer({ canModerateMessages: true }) })).toEqual({
      edit: false,
      delete: false,
      remove: true,
      isOffline: false,
    });
  });

  it("nenhuma na excluída nem no tipo desconhecido (DEC-100 q2)", () => {
    const moderator = { viewer: viewer({ canModerateMessages: true }) };

    expect(actions(deleted("author"))).toMatchObject({ edit: false, delete: false, remove: false });
    expect(actions({ ...deleted("author"), author: BRUNO }, moderator).remove).toBe(false);
    expect(actions(message({ kind: "poll" }))).toMatchObject({ edit: false, delete: false });
    expect(actions(message({ kind: "poll", author: BRUNO }), moderator).remove).toBe(false);
  });

  it("(CHAT 31.11) sem conexão, nenhuma, até a conexão voltar", () => {
    expect(actions(message(), { isOffline: true })).toEqual({
      edit: false,
      delete: false,
      remove: false,
      isOffline: true,
    });
  });
});

describe("troca pelo id (message.updated)", () => {
  const list = [message({ id: "a", seq: 1 }), message({ id: "b", seq: 2 })];

  it("troca a mensagem de mesmo id e mantém a ordem", () => {
    const changed = message({ id: "b", seq: 2, body: "Novo", editedAt: "2026-12-04T12:03:00Z" });
    const next = replaceMessageById(list, changed);

    expect(next.map((item) => item.id)).toEqual(["a", "b"]);
    expect(next[1]).toBe(changed);
    expect(next[0]).toBe(list[0]);
  });

  it("a versão mais velha que a da tela não a desfaz: a exclusão é final e a edição só avança", () => {
    const at = (minute) => new Date(Date.parse("2026-12-04T12:00:00Z") + minute * 60000).toISOString();
    const gone = [deleted("author")];
    const v3 = [message({ body: "Terceira", editedAt: at(3) })];

    // A resposta da edição chega depois do message.updated da exclusão.
    expect(replaceMessageById(gone, message({ body: "Segunda", editedAt: at(2) }))).toBe(gone);
    // A página lida antes da última edição.
    expect(replaceMessageById(v3, message({ body: "Segunda", editedAt: at(2) }))).toBe(v3);
    expect(replaceMessageById(v3, message({ body: "Bom dia" }))).toBe(v3);
    expect(replaceKnownMessages(v3, [message({ body: "Bom dia" })])).toBe(v3);
    // A mais nova e a exclusão continuam entrando.
    expect(replaceMessageById(v3, message({ body: "Quarta", editedAt: at(4) }))[0].body).toBe("Quarta");
    expect(replaceMessageById(v3, deleted("author"))[0].deletion).toEqual(expect.any(Object));
  });

  it("a mensagem que não está na lista não entra e a lista fica a mesma", () => {
    expect(replaceMessageById(list, message({ id: "c", seq: 3 }))).toBe(list);
  });

  it("a página recarregada troca só as que já estão na tela", () => {
    const page = [message({ id: "b", seq: 2, body: "Editada" }), message({ id: "c", seq: 3 })];
    const next = replaceKnownMessages(list, page);

    expect(next.map((item) => [item.id, item.body])).toEqual([
      ["a", "Bom dia"],
      ["b", "Editada"],
    ]);
    expect(replaceKnownMessages(list, [])).toBe(list);
  });
});

describe("prévia da lista de conversas", () => {
  const conversations = [
    { id: "conv-1", lastMessage: { id: "msg-1", body: "Bom dia" } },
    { id: "conv-2", lastMessage: { id: "msg-9", body: "Outra" } },
  ];

  it("a excluída sai sem o texto, com deletion; a editada, com o texto novo", () => {
    expect(previewFromUpdatedMessage(deleted("moderation"))).toEqual({
      id: "msg-1",
      seq: 42,
      authorId: ANA.id,
      authorName: ANA.name,
      kind: "text",
      createdAt: "2026-12-04T12:00:00Z",
      deletion: { by: "moderation", deletedAt: "2026-12-04T12:05:00Z" },
    });
    expect(previewFromUpdatedMessage(message({ body: "😀".repeat(300) })).body).toBe(
      "😀".repeat(200),
    );
  });

  it("troca só onde a alterada ainda é a última mensagem da conversa", () => {
    const updated = new Map([
      ["msg-1", message({ body: "Bom dia!", editedAt: "2026-12-04T12:03:00Z" })],
      ["msg-2", message({ id: "msg-2", body: "Antiga" })],
    ]);
    const next = applyUpdatedPreviews(conversations, updated);

    expect(next[0].lastMessage).toMatchObject({ id: "msg-1", body: "Bom dia!" });
    expect(next[1]).toBe(conversations[1]);
    expect(applyUpdatedPreviews(conversations, new Map())).toBe(conversations);
  });
});
