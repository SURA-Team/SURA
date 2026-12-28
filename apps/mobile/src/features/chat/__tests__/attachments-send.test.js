// Envio de anexos (SPEC-029, T028 e T030): os arquivos vão ao armazenamento,
// no máximo 3 ao mesmo tempo, e só depois a mensagem, com os `fileId`; a
// queda no meio deixa a mensagem "não enviada", e a nova tentativa reaproveita
// o `clientMessageId` e os arquivos já enviados. A recusa local (tipo ou
// tamanho) não envia nada. O mock de cliente segue o contrato do Chat.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-crypto", () => ({ randomUUID: jest.fn(() => "00000000-0000-4000-8000-000000000001") }));

const { act } = require("react-test-renderer");
const { uploadAttachments } = require("@/features/chat/useAttachmentUpload");
const { createConversationMessagesStore } = require("@/features/chat/useConversationMessages");
const { MESSAGE_STATUS } = require("@/features/chat/message-model");
const chatMock = require("@/services/chat/chat-service.mock");
const { resetChatMock } = chatMock;
const filesMock = require("@/services/files/files-service.mock");
const { sendFile } = require("@/services/files/files-service");
const { MOCK_ACCOUNTS } = require("@/services/mocks/fixtures/auth-fixtures");
const { MOCK_CHAT_CONVERSATION_IDS: IDS } = require("@/services/mocks/fixtures/chat-fixtures");

const ADMIN_ACCOUNT = MOCK_ACCOUNTS.find((account) => account.email === "admin@sura.test");
const ADMIN = { roles: [...ADMIN_ACCOUNT.roles], userId: ADMIN_ACCOUNT.id };

async function flush() {
  for (let round = 0; round < 5; round += 1) {
    await act(async () => {
      await new Promise((resolve) => setTimeout(resolve, 0));
    });
  }
}

const image = (index) => ({ uri: `file:///img-${index}.jpg`, name: `IMG_${index}.jpg`, contentType: "image/jpeg", sizeBytes: 1000 });

function storeWith(deps) {
  let uuid = 0;
  return createConversationMessagesStore("conv-1", { userId: "user-1" }, {
    deps: {
      listMessages: jest.fn(async () => ({ items: [] })),
      markRead: jest.fn(async () => undefined),
      subscribeEvents: () => () => {},
      subscribeResync: () => () => {},
      subscribeInteraction: () => () => {},
      subscribeRealtimeStatus: () => () => {},
      getRealtimeSnapshot: () => ({ status: "open", isOffline: false }),
      hasRecentInteraction: () => true,
      markInteraction: () => {},
      randomUUID: () => `client-${(uuid += 1)}`,
      ...deps,
    },
  });
}

describe("uploadAttachments", () => {
  it("envia no máximo 3 arquivos ao mesmo tempo e devolve os fileId na ordem", async () => {
    let running = 0;
    let peak = 0;
    const upload = jest.fn(async (file) => {
      running += 1;
      peak = Math.max(peak, running);
      await new Promise((resolve) => setTimeout(resolve, 5));
      running -= 1;
      return { fileId: `file-${file.name}` };
    });

    const fileIds = await uploadAttachments([1, 2, 3, 4, 5].map(image), {}, { upload });

    expect(peak).toBe(3);
    expect(upload).toHaveBeenCalledTimes(5);
    expect(upload.mock.calls[0][0]).toMatchObject({ purpose: "chatAttachment", contentType: "image/jpeg" });
    expect(fileIds).toEqual([1, 2, 3, 4, 5].map((index) => `file-IMG_${index}.jpg`));
  });
});

describe("sendAttachments", () => {
  it("envia o álbum com a legenda depois que todos os arquivos terminaram", async () => {
    const uploadFile = jest.fn(async (file, _context, { onProgress }) => {
      onProgress({ sentBytes: file.sizeBytes, totalBytes: file.sizeBytes });
      return { fileId: `file-${file.name}` };
    });
    const sendMessage = jest.fn(async (conversationId, input) => ({
      id: "m1",
      seq: 1,
      conversationId,
      clientMessageId: input.clientMessageId,
      kind: input.kind,
      body: input.body,
      attachments: [],
      author: { id: "user-1" },
      createdAt: new Date().toISOString(),
    }));
    const store = storeWith({ uploadFile, sendMessage });
    store.start();
    await flush();

    expect(store.sendAttachments({ kind: "image", items: [image(1), image(2)], caption: "Quarto 304" })).toBe(true);
    await flush();

    expect(uploadFile).toHaveBeenCalledTimes(2);
    expect(sendMessage).toHaveBeenCalledWith(
      "conv-1",
      {
        clientMessageId: "client-1",
        kind: "image",
        attachments: [{ fileId: "file-IMG_1.jpg" }, { fileId: "file-IMG_2.jpg" }],
        body: "Quarto 304",
      },
      { userId: "user-1" },
    );
    expect(store.getSnapshot().pending).toEqual([]);
    expect(store.getSnapshot().messages.map((message) => message.id)).toEqual(["m1"]);
    store.dispose();
  });

  it("na queda de conexão, fica \"não enviada\" e a nova tentativa reaproveita os arquivos já enviados", async () => {
    let failSecond = true;
    const uploadFile = jest.fn(async (file) => {
      if (file.name === "IMG_2.jpg" && failSecond) {
        failSecond = false;
        const error = new Error("rede");
        error.pendingUpload = { fileId: "file-pendente" };
        throw error;
      }
      return { fileId: `file-${file.name}` };
    });
    const sendMessage = jest.fn(async (conversationId, input) => ({
      id: "m1",
      seq: 1,
      conversationId,
      clientMessageId: input.clientMessageId,
      kind: "image",
      attachments: [],
      author: { id: "user-1" },
      createdAt: new Date().toISOString(),
    }));
    const store = storeWith({ uploadFile, sendMessage });
    store.start();
    await flush();

    store.sendAttachments({ kind: "image", items: [image(1), image(2)] });
    await flush();

    const [failed] = store.getSnapshot().pending;
    expect(failed).toMatchObject({ status: MESSAGE_STATUS.FAILED, canRetry: true, clientMessageId: "client-1" });
    expect(failed.attachments.map((item) => item.fileId)).toEqual(["file-IMG_1.jpg", null]);
    expect(sendMessage).not.toHaveBeenCalled();

    store.retry("client-1");
    await flush();

    // Só o que faltou vai de novo, retomando o registro da tentativa anterior.
    expect(uploadFile).toHaveBeenCalledTimes(3);
    expect(uploadFile.mock.calls[2][0].name).toBe("IMG_2.jpg");
    expect(uploadFile.mock.calls[2][2].pendingUpload).toEqual({ fileId: "file-pendente" });
    expect(sendMessage).toHaveBeenCalledTimes(1);
    expect(sendMessage.mock.calls[0][1]).toMatchObject({ clientMessageId: "client-1" });
    expect(store.getSnapshot().pending).toEqual([]);
    store.dispose();
  });

  it("a recusa local não envia nada e não tem nova tentativa", async () => {
    const uploadFile = jest.fn();
    const sendMessage = jest.fn();
    const store = storeWith({ uploadFile, sendMessage });
    store.start();
    await flush();

    const zip = { uri: "file:///a.zip", name: "planilhas.zip", contentType: "application/zip", sizeBytes: 10 };
    store.sendAttachments({
      kind: "document",
      items: [zip],
      rejection: { reason: "type", text: "Tipo de arquivo não aceito" },
    });
    await flush();

    expect(store.getSnapshot().pending[0]).toMatchObject({
      status: MESSAGE_STATUS.FAILED,
      canRetry: false,
      rejection: { text: "Tipo de arquivo não aceito" },
    });
    expect(uploadFile).not.toHaveBeenCalled();
    expect(sendMessage).not.toHaveBeenCalled();
    store.dispose();
  });

  it("sem conexão, não anexa (CHAT 29.14)", async () => {
    const uploadFile = jest.fn();
    const store = storeWith({ uploadFile, getRealtimeSnapshot: () => ({ status: "closed", isOffline: true }) });
    store.start();
    await flush();

    expect(store.sendAttachments({ kind: "image", items: [image(1)] })).toBe(false);
    expect(store.getSnapshot().pending).toEqual([]);
    store.dispose();
  });
});

describe("mock do Chat com anexos", () => {
  beforeEach(() => {
    resetChatMock();
    filesMock.resetFilesMock();
  });

  it("grava a imagem em verificação e libera a URL depois da verificação", async () => {
    const { fileId } = await sendFile(
      { uri: "file:///foto.jpg", name: "foto.jpg", contentType: "image/jpeg", sizeBytes: 2048, purpose: "chatAttachment" },
      ADMIN,
    );

    const message = await chatMock.sendMessage(
      IDS.direct,
      { clientMessageId: "11111111-1111-4111-8111-111111111111", kind: "image", attachments: [{ fileId }], body: "Avaria" },
      ADMIN,
    );

    expect(message).toMatchObject({ kind: "image", body: "Avaria" });
    expect(message.attachments).toHaveLength(1);
    expect(message.attachments[0]).toMatchObject({ type: "image", contentType: "image/jpeg", sizeBytes: 2048 });
    expect(message.attachments[0]).not.toHaveProperty("fileId");
    expect(["verifying", "available"]).toContain(message.attachments[0].status);

    // Depois da verificação simulada, a URL de 15 minutos sai a quem lê.
    await new Promise((resolve) => setTimeout(resolve, 20));
    const access = await chatMock.getMessageAttachmentUrl(IDS.direct, message.id, message.attachments[0].id, ADMIN);
    expect(access.url).toEqual(expect.any(String));
    expect(new Date(access.expiresAt).getTime()).toBeGreaterThan(Date.now());

    // Repetir o mesmo `clientMessageId` devolve a mesma mensagem.
    const again = await chatMock.sendMessage(
      IDS.direct,
      { clientMessageId: "11111111-1111-4111-8111-111111111111", kind: "image", attachments: [{ fileId }], body: "Avaria" },
      ADMIN,
    );
    expect(again.id).toBe(message.id);
  });

  it("recusa legenda em documento, áudio sem duração e arquivo de outra finalidade", async () => {
    const { fileId: pdf } = await sendFile(
      { uri: "file:///a.pdf", name: "a.pdf", contentType: "application/pdf", sizeBytes: 2048, purpose: "chatAttachment" },
      ADMIN,
    );
    const { fileId: audio } = await sendFile(
      { uri: "file:///a.m4a", name: "a.m4a", contentType: "audio/mp4", sizeBytes: 2048, purpose: "chatAttachment" },
      ADMIN,
    );
    const send = (input) =>
      chatMock.sendMessage(IDS.direct, { clientMessageId: "22222222-2222-4222-8222-222222222222", ...input }, ADMIN);

    await expect(send({ kind: "document", attachments: [{ fileId: pdf }], body: "legenda" })).rejects.toMatchObject({
      status: 400,
    });
    await expect(send({ kind: "audio", attachments: [{ fileId: audio }] })).rejects.toMatchObject({ status: 400 });
    await expect(send({ kind: "image", attachments: [{ fileId: "file-001" }] })).rejects.toMatchObject({ status: 400 });

    const voice = await send({ kind: "audio", attachments: [{ fileId: audio, durationSeconds: 42 }] });
    expect(voice.attachments[0]).toMatchObject({ type: "audio", durationSeconds: 42 });
  });
});
