// Citação e thread no mock de cliente (SPEC-030, T053): as mesmas regras do
// servidor (pesquisa R4 e R5). A citação é lida na hora (editada, excluída); a
// resposta em thread fica fora da lista principal e sai em
// `listThreadMessages`, e a raiz traz `thread.replyCount`.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const chat = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const account = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = { roles: [...account.roles], userId: account.id };
let sequence = 0;

const send = (body, extra = {}) =>
  chat.sendMessage(
    IDS.group,
    { clientMessageId: `00000000-0000-4000-8000-${String((sequence += 1)).padStart(12, "0")}`, body, ...extra },
    ADMIN,
  );

async function expectError(promise, expected) {
  const error = await promise.catch((caught) => caught);
  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject(expected);
}

const listIds = async () =>
  (await chat.listConversationMessages(IDS.group, {}, ADMIN)).items.map((item) => item.id);

beforeEach(() => chat.resetChatMock());

describe("citação no mock", () => {
  it("devolve autor e trecho sem marcação, e a edição aparece na citação", async () => {
    const original = await send("**Confere** o 304?");
    const reply = await send("Conferido", { replyToMessageId: original.id });

    expect(reply.replyTo).toEqual({
      messageId: original.id,
      seq: original.seq,
      author: original.author,
      kind: "text",
      excerpt: "Confere o 304?",
    });

    await chat.editMessage(IDS.group, original.id, { body: "Confere o 305?" }, ADMIN);
    const listed = (await chat.listConversationMessages(IDS.group, {}, ADMIN)).items.find(
      (item) => item.id === reply.id,
    );
    expect(listed.replyTo.excerpt).toBe("Confere o 305?");
  });

  it("a citada excluída vem só com o aviso", async () => {
    const original = await send("Vou apagar");
    const reply = await send("Respondendo", { replyToMessageId: original.id });
    await chat.deleteMessage(IDS.group, original.id, ADMIN);

    const listed = (await chat.listConversationMessages(IDS.group, {}, ADMIN)).items.find(
      (item) => item.id === reply.id,
    );
    expect(Object.keys(listed.replyTo).sort()).toEqual(["deletion", "messageId", "seq"]);
  });

  it("recusa citação e thread juntas, alvo inexistente e alvo excluído", async () => {
    const original = await send("Raiz");

    await expectError(send("oi", { replyToMessageId: original.id, threadRootId: original.id }), {
      status: 400,
      details: { field: "threadRootId" },
    });
    await expectError(send("oi", { replyToMessageId: "msg-nao-existe" }), {
      status: 404,
      code: "MESSAGE_NOT_FOUND",
    });
    await chat.deleteMessage(IDS.group, original.id, ADMIN);
    await expectError(send("oi", { threadRootId: original.id }), { status: 404, code: "MESSAGE_NOT_FOUND" });
  });
});

describe("thread no mock", () => {
  it("a resposta fica fora da lista principal e a raiz traz a contagem", async () => {
    const root = await send("Quem cobre o turno?");
    const first = await send("Eu", { threadRootId: root.id });
    const second = await send("Obrigada", { threadRootId: root.id });

    expect(first.threadRootId).toBe(root.id);
    expect(await listIds()).not.toContain(first.id);
    const listedRoot = (await chat.listConversationMessages(IDS.group, {}, ADMIN)).items.find(
      (item) => item.id === root.id,
    );
    expect(listedRoot.thread).toEqual({ replyCount: 2, lastReplyAt: second.createdAt });

    const page = await chat.listThreadMessages(IDS.group, root.id, {}, ADMIN);
    expect(page.root.id).toBe(root.id);
    expect(page.items.map((item) => item.id)).toEqual([first.id, second.id]);
    expect(page.nextCursor).toBeNull();
  });

  it("pagina a thread por cursor e não abre thread de resposta em thread", async () => {
    const root = await send("Raiz");
    const first = await send("um", { threadRootId: root.id });
    const second = await send("dois", { threadRootId: root.id });

    const page = await chat.listThreadMessages(IDS.group, root.id, { limit: 1 }, ADMIN);
    expect(page.items.map((item) => item.id)).toEqual([first.id]);
    const last = await chat.listThreadMessages(IDS.group, root.id, { limit: 1, cursor: page.nextCursor }, ADMIN);
    expect(last.items.map((item) => item.id)).toEqual([second.id]);

    await expectError(chat.listThreadMessages(IDS.group, first.id, {}, ADMIN), {
      status: 404,
      code: "MESSAGE_NOT_FOUND",
    });
    await expectError(send("três", { threadRootId: first.id }), { status: 404 });
  });

  it("a resposta excluída sai da contagem e fica na thread como aviso", async () => {
    const root = await send("Raiz");
    const first = await send("um", { threadRootId: root.id });
    await send("dois", { threadRootId: root.id });
    await chat.deleteMessage(IDS.group, first.id, ADMIN);

    const page = await chat.listThreadMessages(IDS.group, root.id, {}, ADMIN);
    expect(page.root.thread.replyCount).toBe(1);
    expect(page.items[0]).toMatchObject({ id: first.id, threadRootId: root.id });
    expect(page.items[0].deletion).toBeDefined();
    expect(page.items[0].body).toBeUndefined();
  });
});
