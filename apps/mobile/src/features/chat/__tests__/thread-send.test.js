// Envio na thread (AJUSTE-010; SPEC-030, T053): a figurinha e os anexos levam
// `threadRootId`; os arquivos vão antes ao armazenamento, e a nova tentativa usa o
// mesmo `clientMessageId` e só envia o arquivo que faltou.
import * as React from "react";
import { act, create } from "react-test-renderer";
import { MESSAGE_STATUS } from "../message-model";
import useThreadMessages from "../useThreadMessages";

const CONTEXT = Object.freeze({ userId: "user-1" });
const image = (index) => ({
  uri: `file:///img-${index}.jpg`,
  name: `IMG_${index}.jpg`,
  contentType: "image/jpeg",
  sizeBytes: 1000,
});

let renderer;
let thread;

async function start(overrides) {
  let uuid = 0;
  const deps = {
    listThreadMessages: jest.fn(async () => ({ root: { id: "root" }, items: [], nextCursor: null })),
    sendMessage: jest.fn(async (conversationId, input) => ({
      id: `m-${input.clientMessageId}`,
      seq: 5,
      conversationId,
      author: { id: "user-1" },
      createdAt: "2026-12-28T12:00:00Z",
      ...input,
    })),
    uploadFile: jest.fn(async (file) => ({ fileId: `file-${file.name}` })),
    randomUUID: () => `client-${(uuid += 1)}`,
    subscribeEvents: () => () => {},
    subscribeMessageUpdated: () => () => {},
    ...overrides,
  };
  function Probe() {
    thread = useThreadMessages("conv-1", "root", CONTEXT, { deps });
    return null;
  }
  await act(async () => {
    renderer = create(React.createElement(Probe));
  });
  return deps;
}

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
});

it("a figurinha vai com `kind: sticker` e entra nas respostas", async () => {
  const deps = await start();

  await act(async () => {
    expect(thread.sendSticker("sura-01")).toBe(true);
  });

  expect(deps.sendMessage).toHaveBeenCalledWith(
    "conv-1",
    { clientMessageId: "client-1", kind: "sticker", stickerId: "sura-01", threadRootId: "root" },
    CONTEXT,
  );
  expect(thread.pending).toEqual([]);
  expect(thread.items.map((item) => item.id)).toEqual(["m-client-1"]);
});

it("os anexos vão depois dos arquivos, com os `fileId` e a legenda", async () => {
  const deps = await start();

  await act(async () => {
    expect(thread.sendAttachments({ kind: "image", items: [image(1), image(2)], caption: "Quarto 304" })).toBe(true);
  });

  expect(deps.uploadFile).toHaveBeenCalledTimes(2);
  expect(deps.sendMessage).toHaveBeenCalledWith(
    "conv-1",
    {
      clientMessageId: "client-1",
      kind: "image",
      attachments: [{ fileId: "file-IMG_1.jpg" }, { fileId: "file-IMG_2.jpg" }],
      body: "Quarto 304",
      threadRootId: "root",
    },
    CONTEXT,
  );
  expect(thread.pending).toEqual([]);
});

it("a queda no envio do arquivo deixa tentar de novo, só com o arquivo que faltou", async () => {
  let fails = true;
  const deps = await start({
    uploadFile: jest.fn(async (file) => {
      if (file.name === "IMG_2.jpg" && fails) throw new Error("rede");
      return { fileId: `file-${file.name}` };
    }),
  });

  await act(async () => {
    thread.sendAttachments({ kind: "image", items: [image(1), image(2)] });
  });
  expect(deps.sendMessage).not.toHaveBeenCalled();
  expect(thread.pending).toEqual([expect.objectContaining({ status: MESSAGE_STATUS.FAILED, canRetry: true })]);

  fails = false;
  await act(async () => thread.retry("client-1"));

  expect(deps.uploadFile.mock.calls.map(([file]) => file.name)).toEqual(["IMG_1.jpg", "IMG_2.jpg", "IMG_2.jpg"]);
  expect(deps.sendMessage).toHaveBeenCalledTimes(1);
  expect(deps.sendMessage.mock.calls[0][1]).toMatchObject({
    clientMessageId: "client-1",
    attachments: [{ fileId: "file-IMG_1.jpg" }, { fileId: "file-IMG_2.jpg" }],
  });
  expect(thread.pending).toEqual([]);
});

it("o arquivo recusado pelo servidor não tem nova tentativa", async () => {
  await start({
    uploadFile: jest.fn(async () => {
      throw Object.assign(new Error("recusado"), { status: 400 });
    }),
  });

  await act(async () => {
    thread.sendAttachments({ kind: "document", items: [image(1)] });
  });

  expect(thread.pending).toEqual([expect.objectContaining({ status: MESSAGE_STATUS.FAILED, canRetry: false })]);
});

it("o arquivo recusado no aparelho aparece com o motivo e não é enviado", async () => {
  const deps = await start();

  await act(async () => {
    thread.sendAttachments({ kind: "image", items: [image(1)], rejection: { text: "Acima de 10 MB" } });
  });

  expect(deps.uploadFile).not.toHaveBeenCalled();
  expect(deps.sendMessage).not.toHaveBeenCalled();
  expect(thread.pending).toEqual([
    expect.objectContaining({ status: MESSAGE_STATUS.FAILED, canRetry: false, rejection: { text: "Acima de 10 MB" } }),
  ]);
});

it("sem figurinha ou sem arquivo, não envia nada", async () => {
  const deps = await start();

  act(() => {
    expect(thread.sendSticker(undefined)).toBe(false);
    expect(thread.sendAttachments({ kind: "image", items: [] })).toBe(false);
  });

  expect(deps.sendMessage).not.toHaveBeenCalled();
  expect(thread.pending).toEqual([]);
});
