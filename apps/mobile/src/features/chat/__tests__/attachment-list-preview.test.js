// Texto da última mensagem de anexo na lista de conversas (SPEC-029, plano,
// pendência 5): "Foto" ("Fotos" no álbum), "Documento" e "Áudio"; a imagem com
// legenda mostra a legenda, e a mensagem apagada segue como antes.
const {
  ALBUM_PREVIEW_TEXT,
  ATTACHMENT_PREVIEW_TEXT,
  previewOf,
} = require("@/features/chat/conversation-presentation");

const VIEWER = "user-1";

function groupWith(lastMessage) {
  return { type: "group", lastMessage: { id: "m1", authorId: "user-2", authorName: "Ana", ...lastMessage } };
}

describe("Prévia do anexo na lista de conversas", () => {
  it.each([
    ["image", "Foto"],
    ["document", "Documento"],
    ["audio", "Áudio"],
  ])("mostra o tipo da mensagem %s sem texto", (kind, text) => {
    expect(ATTACHMENT_PREVIEW_TEXT[kind]).toBe(text);
    expect(previewOf(groupWith({ kind, body: null }), VIEWER)).toBe(`Ana: ${text}`);
    expect(previewOf(groupWith({ kind, body: "", authorId: VIEWER }), VIEWER)).toBe(`Você: ${text}`);
  });

  it("na conversa 1 pra 1, só o tipo", () => {
    const conversation = { type: "direct", lastMessage: { id: "m1", kind: "audio", authorId: "user-2", authorName: "Ana" } };

    expect(previewOf(conversation, VIEWER)).toBe("Áudio");
  });

  it("o álbum mostra \"Fotos\"; a imagem sozinha, \"Foto\"", () => {
    expect(previewOf(groupWith({ kind: "image", attachmentCount: 3 }), VIEWER)).toBe(`Ana: ${ALBUM_PREVIEW_TEXT}`);
    expect(previewOf(groupWith({ kind: "image", attachmentCount: 1 }), VIEWER)).toBe("Ana: Foto");
    expect(previewOf(groupWith({ kind: "image", attachmentCount: 3, body: "Quartos" }), VIEWER)).toBe("Ana: Quartos");
  });

  it("a imagem com legenda mostra a legenda", () => {
    expect(previewOf(groupWith({ kind: "image", body: "Avaria no quarto 12" }), VIEWER)).toBe(
      "Ana: Avaria no quarto 12",
    );
  });

  it("a mensagem apagada não ganha o tipo", () => {
    expect(previewOf(groupWith({ kind: "image", body: null, deletion: { deletedAt: "2026-12-20T10:00:00Z" } }), VIEWER)).toBe(
      "Ana: ",
    );
  });

  it("o texto comum não muda", () => {
    expect(previewOf(groupWith({ kind: "text", body: "Bom dia" }), VIEWER)).toBe("Ana: Bom dia");
  });
});
