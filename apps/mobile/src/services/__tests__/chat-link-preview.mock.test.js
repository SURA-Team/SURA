// Prévia de link no mock de cliente do Chat (SPEC-032, T063; ADR-021):
// `createLinkPreview` responde `ready` para `exemplo.com.br` e `unavailable`
// para os demais, com as recusas 400 e 409 do contrato; o envio com
// `linkPreviewId` liga a prévia só pelas conferências da pesquisa R9
// (cenários 2.4 e 2.6) e a mostra a todos, também no `message.created`; a
// imagem de exemplo segue quem vê a prévia, com 404 `LINK_PREVIEW_NOT_FOUND`
// para os demais. E a fila de envio leva o `linkPreviewId` ao serviço.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-crypto", () => ({ randomUUID: jest.fn() }));

const chat = require("../chat/chat-service");
const { CHAT_ERROR_CODES, LINK_PREVIEW_STATUS } = require("../chat/chat-types");
const { resetChatMock } = require("../chat/chat-service.mock");
const { MOCK_LINK_PREVIEW_TTL_MS } = require("../chat/link-preview.mock");
const { MOCK_ACCOUNTS } = require("../mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("../mocks/fixtures/chat-fixtures");
const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = Object.freeze({ roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id });
const CARLOS = Object.freeze({ roles: ["employee"], userId: "user-2" });
const URL_A = "https://exemplo.com.br/escala";

let clientIds = 0;
const nextClientId = () => {
  clientIds += 1;
  return `11111111-1111-4111-8111-${String(clientIds).padStart(12, "0")}`;
};

async function expectApiError(promise, { status, code, field }) {
  const error = await promise.then(
    () => null,
    (caught) => caught,
  );
  expect(error).toMatchObject({ status, code });
  if (field) expect(error.details).toEqual({ field });
}

async function readyPreview(context = ADMIN, url = URL_A) {
  const result = await chat.createLinkPreview({ url }, context);
  expect(result.status).toBe(LINK_PREVIEW_STATUS.READY);
  return result.preview;
}

function send(body, linkPreviewId, context = ADMIN, conversationId = IDS.group) {
  return chat.sendMessage(
    conversationId,
    { clientMessageId: nextClientId(), body, ...(linkPreviewId ? { linkPreviewId } : {}) },
    context,
  );
}

beforeEach(() => {
  resetChatMock();
});

afterEach(() => {
  jest.useRealTimers();
  jest.restoreAllMocks();
});

describe("createLinkPreview no mock", () => {
  it("exemplo.com.br tem prévia pronta, com expiresAt em 60 minutos", async () => {
    const before = Date.now();
    const result = await chat.createLinkPreview({ url: URL_A }, ADMIN);

    expect(result).toMatchObject({
      status: LINK_PREVIEW_STATUS.READY,
      url: URL_A,
      preview: { url: URL_A, title: expect.any(String), hasImage: true },
    });
    expect(result.preview.id).toMatch(/^[0-9a-f-]{36}$/);
    expect(Date.parse(result.expiresAt) - before).toBeGreaterThanOrEqual(MOCK_LINK_PREVIEW_TTL_MS - 1000);
  });

  it("os demais endereços respondem unavailable, sem prévia e sem motivo", async () => {
    const result = await chat.createLinkPreview({ url: "https://outro.com.br/" }, ADMIN);

    expect(result).toEqual({ status: LINK_PREVIEW_STATUS.UNAVAILABLE, url: "https://outro.com.br/" });
  });

  it.each([["ftp://exemplo.com.br"], ["https://"], [`https://exemplo.com.br/${"a".repeat(2048)}`], [""], [undefined]])(
    "recusa a url %p com 400 no campo url",
    async (url) => {
      await expectApiError(chat.createLinkPreview({ url }, ADMIN), {
        status: 400,
        code: "VALIDATION_ERROR",
        field: "url",
      });
    },
  );

  it("colaborador fora do Chat recebe 409", async () => {
    await expectApiError(chat.createLinkPreview({ url: URL_A }, { roles: ["employee"], userId: "user-x" }), {
      status: 409,
      code: CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
    });
  });
});

describe("sendMessage com linkPreviewId no mock", () => {
  it("liga a prévia pronta do primeiro link e a mostra na lista dos outros", async () => {
    const preview = await readyPreview();
    const sent = await send(`**Escala**: ${URL_A}`, preview.id);

    expect(sent.linkPreview).toEqual(preview);

    const { items } = await chat.listConversationMessages(IDS.group, {}, CARLOS);
    expect(items.find((item) => item.id === sent.id).linkPreview).toEqual(preview);
  });

  it("sem linkPreviewId, sem prévia (cenário 2.4)", async () => {
    await readyPreview();
    const sent = await send(URL_A);

    expect(sent).not.toHaveProperty("linkPreview");
  });

  it("ignora, sem erro, a prévia de outro link que não o primeiro (cenário 2.6)", async () => {
    const preview = await readyPreview();
    const sent = await send(`https://outro.com.br/ e ${URL_A}`, preview.id);

    expect(sent).not.toHaveProperty("linkPreview");
  });

  it("ignora a prévia de outra pessoa, a já usada, a indisponível e a vencida", async () => {
    const ofCarlos = await readyPreview(CARLOS);
    expect(await send(URL_A, ofCarlos.id)).not.toHaveProperty("linkPreview");

    const used = await readyPreview();
    expect((await send(URL_A, used.id)).linkPreview).toBeDefined();
    expect(await send(URL_A, used.id)).not.toHaveProperty("linkPreview");

    const unavailable = await chat.createLinkPreview({ url: "https://outro.com.br/" }, ADMIN);
    expect(unavailable).not.toHaveProperty("preview");

    const expiring = await readyPreview();
    const later = Date.now() + MOCK_LINK_PREVIEW_TTL_MS + 1000;
    jest.spyOn(Date, "now").mockReturnValue(later);
    expect(await send(URL_A, expiring.id)).not.toHaveProperty("linkPreview");
  });

  it("linkPreviewId fora do formato UUID responde 400 no campo linkPreviewId", async () => {
    await expectApiError(send(URL_A, "abc"), { status: 400, code: "VALIDATION_ERROR", field: "linkPreviewId" });
  });
});

describe("imagem da prévia no mock", () => {
  it("a pendente só para quem pediu; a da mensagem, para quem a vê", async () => {
    const preview = await readyPreview();

    const image = await chat.loadLinkPreviewImage(preview.id, ADMIN);
    expect(image).toMatchObject({ cachePolicy: "memory" });
    expect(image.source).toBeDefined();
    await expectApiError(chat.loadLinkPreviewImage(preview.id, CARLOS), {
      status: 404,
      code: CHAT_ERROR_CODES.LINK_PREVIEW_NOT_FOUND,
    });

    await send(URL_A, preview.id);
    await expect(chat.loadLinkPreviewImage(preview.id, CARLOS)).resolves.toMatchObject({
      cachePolicy: "memory",
    });
  });

  it("prévia inexistente responde 404 LINK_PREVIEW_NOT_FOUND", async () => {
    await expectApiError(chat.loadLinkPreviewImage("00000000-0000-4000-8000-999999999999", ADMIN), {
      status: 404,
      code: CHAT_ERROR_CODES.LINK_PREVIEW_NOT_FOUND,
    });
  });
});

describe("fila de envio da conversa", () => {
  function storeWith(sendMessage) {
    return createConversationMessagesStore("conv-1", ADMIN, {
      deps: {
        sendMessage,
        randomUUID: () => "22222222-2222-4222-8222-222222222222",
        markInteraction: () => {},
        getRealtimeSnapshot: () => ({ isOffline: false }),
      },
    });
  }

  it("leva o linkPreviewId ao serviço quando há prévia", () => {
    const sendMessage = jest.fn(() => new Promise(() => {}));
    const store = storeWith(sendMessage);

    store.send(URL_A, { linkPreviewId: "00000000-0000-4000-8000-000000000001" });

    expect(sendMessage).toHaveBeenCalledWith(
      "conv-1",
      {
        clientMessageId: "22222222-2222-4222-8222-222222222222",
        body: URL_A,
        linkPreviewId: "00000000-0000-4000-8000-000000000001",
      },
      ADMIN,
    );
  });

  it("sem prévia, o corpo não leva linkPreviewId", () => {
    const sendMessage = jest.fn(() => new Promise(() => {}));
    const store = storeWith(sendMessage);

    store.send(URL_A);

    expect(sendMessage.mock.calls[0][1]).toEqual({
      clientMessageId: "22222222-2222-4222-8222-222222222222",
      body: URL_A,
    });
  });
});
