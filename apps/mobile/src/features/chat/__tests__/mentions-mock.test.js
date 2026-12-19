// Menções no mock de cliente (SPEC-030, T038): a mesma regra do servidor
// (`validate_mentions`). Grava e devolve `mentions`; recusa quem não participa
// (400 `mention_not_participant`) e `@todos` na conversa 1 pra 1 (403
// `MENTION_NOT_ALLOWED`); a edição sem `mentions` tira as menções.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const chat = require("@/services/chat/chat-service.mock");
const { ApiRequestError } = require("@/services/http/errors");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const account = MOCK_ACCOUNTS.find((item) => item.email === "admin@sura.test");
const ADMIN = { roles: [...account.roles], userId: account.id };
let sequence = 0;

const send = (conversationId, body, mentions) =>
  chat.sendMessage(conversationId, { clientMessageId: `00000000-0000-4000-8000-${String((sequence += 1)).padStart(12, "0")}`, body, mentions }, ADMIN);

async function expectError(promise, expected) {
  const error = await promise.catch((caught) => caught);
  expect(error).toBeInstanceOf(ApiRequestError);
  expect(error).toMatchObject(expected);
}

beforeEach(() => chat.resetChatMock());

describe("menções no mock", () => {
  it("grava e devolve as menções na ordem do texto", async () => {
    const message = await send(IDS.group, "@todos e @Carlos", [
      { type: "user", userId: "user-2", offset: 9, length: 7 },
      { type: "everyone", offset: 0, length: 6 },
    ]);

    expect(message.mentions).toEqual([
      { type: "everyone", offset: 0, length: 6 },
      { type: "user", userId: "user-2", offset: 9, length: 7 },
    ]);
  });

  it("recusa quem não participa e trecho que não começa com `@`", async () => {
    await expectError(send(IDS.group, "@Rafa", [{ type: "user", userId: "user-99", offset: 0, length: 5 }]), {
      status: 400,
      code: "VALIDATION_ERROR",
      details: { field: "mentions", reason: "mention_not_participant" },
    });
    await expectError(send(IDS.group, "oi Carlos", [{ type: "user", userId: "user-2", offset: 0, length: 2 }]), {
      status: 400,
      details: { field: "mentions" },
    });
  });

  it("recusa `@todos` na conversa 1 pra 1", async () => {
    await expectError(send(IDS.direct, "@todos", [{ type: "everyone", offset: 0, length: 6 }]), {
      status: 403,
      code: "MENTION_NOT_ALLOWED",
      details: { reason: "everyone_not_allowed" },
    });
  });

  it("a edição sem `mentions` tira as menções", async () => {
    const sent = await send(IDS.group, "@Carlos", [{ type: "user", userId: "user-2", offset: 0, length: 7 }]);
    const edited = await chat.editMessage(IDS.group, sent.id, { body: "@Carlos ok" }, ADMIN);

    expect(edited.mentions).toBeUndefined();
  });
});
