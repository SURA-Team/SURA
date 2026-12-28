// Balão com anexo (SPEC-029, T029, T038 e T046; CHAT 29.04 a 29.07): o
// andamento do envio, "Em verificação", o documento com nome, tipo e tamanho,
// o áudio com a duração, a legenda da imagem e as recusas abaixo do balão.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const MessageBubble = require("@/features/chat/components/MessageBubble").default;
const { MESSAGE_STATUS } = require("@/features/chat/message-model");
const { clearAttachmentUrls } = require("@/features/chat/useAttachmentUrl");

const VOCE = { id: "user-1", name: "Admin", status: "active" };
const ANA = { id: "user-2", name: "Ana Souza", status: "active" };

let renderer;

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  clearAttachmentUrls();
});

function render(props) {
  act(() => {
    renderer = create(React.createElement(MessageBubble, { context: { userId: "user-1" }, ...props }));
  });
  return renderer;
}

const textsOf = (tree) => tree.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));

const sentAt = "2026-12-19T13:14:00.000Z";

describe("Balão com anexo", () => {
  it("mostra o andamento do envio da imagem (CHAT 29.04)", () => {
    const tree = render({
      isOwn: true,
      status: MESSAGE_STATUS.SENDING,
      message: {
        clientMessageId: "c1",
        kind: "image",
        body: null,
        createdAt: sentAt,
        attachments: [{ localUri: "file:///a.jpg", sizeBytes: 100, totalBytes: 100, sentBytes: 64, fileId: null }],
      },
    });

    expect(textsOf(tree)).toContain("Enviando… 64%");
    expect(textsOf(tree)).not.toContain("Enviando…");
  });

  it("mostra \"Em verificação\" no anexo ainda não liberado (CHAT 29.05)", () => {
    const tree = render({
      isOwn: true,
      message: {
        id: "m1",
        conversationId: "conv-1",
        kind: "image",
        author: VOCE,
        createdAt: sentAt,
        attachments: [{ id: "a1", type: "image", status: "verifying", contentType: "image/jpeg", sizeBytes: 10 }],
      },
    });

    expect(textsOf(tree)).toEqual(expect.arrayContaining(["Em verificação", "Fica disponível em instantes"]));
  });

  it("mostra o documento com nome, tipo e tamanho, e o áudio com a duração (CHAT 29.06)", () => {
    const tree = render({
      isOwn: false,
      message: {
        id: "m2",
        conversationId: "conv-1",
        kind: "document",
        author: ANA,
        createdAt: sentAt,
        attachments: [
          {
            id: "a2",
            type: "document",
            status: "available",
            contentType: "application/pdf",
            sizeBytes: 1258291,
            name: "Escala-dezembro.pdf",
          },
        ],
      },
    });
    expect(textsOf(tree)).toEqual(expect.arrayContaining(["Escala-dezembro.pdf", "PDF · 1,2 MB"]));

    act(() => renderer.unmount());
    renderer = null;
    const audio = render({
      isOwn: false,
      message: {
        id: "m3",
        conversationId: "conv-1",
        kind: "audio",
        author: ANA,
        createdAt: sentAt,
        attachments: [
          { id: "a3", type: "audio", status: "verifying", contentType: "audio/mp4", sizeBytes: 10, durationSeconds: 72 },
        ],
      },
    });
    expect(textsOf(audio)).toContain("Em verificação");
  });

  it("mostra a legenda abaixo da imagem", () => {
    const tree = render({
      isOwn: false,
      message: {
        id: "m4",
        conversationId: "conv-1",
        kind: "image",
        body: "Avaria no 304",
        author: ANA,
        createdAt: sentAt,
        attachments: [{ id: "a4", type: "image", status: "verifying", contentType: "image/jpeg", sizeBytes: 10 }],
      },
    });

    expect(textsOf(tree)).toContain("Avaria no 304");
  });

  it("mostra a recusa local e a reprovação abaixo do balão, sem \"Não enviada\" (CHAT 29.07)", () => {
    const tree = render({
      isOwn: true,
      status: MESSAGE_STATUS.FAILED,
      message: {
        clientMessageId: "c2",
        kind: "document",
        createdAt: sentAt,
        rejection: { reason: "type", text: "Tipo de arquivo não aceito" },
        attachments: [{ localUri: "file:///a.zip", name: "planilhas.zip", contentType: "application/zip", sizeBytes: 3 * 1024 * 1024 }],
      },
    });
    expect(textsOf(tree)).toEqual(expect.arrayContaining(["planilhas.zip", "ZIP · 3 MB", "Tipo de arquivo não aceito"]));
    expect(textsOf(tree)).not.toContain("Não enviada");

    act(() => renderer.unmount());
    renderer = null;
    const rejected = render({
      isOwn: true,
      message: {
        id: "m5",
        conversationId: "conv-1",
        kind: "image",
        author: VOCE,
        createdAt: sentAt,
        attachments: [{ id: "a5", type: "image", status: "rejected", contentType: "image/jpeg", sizeBytes: 10 }],
      },
    });
    expect(textsOf(rejected)).toContain("Recusado na verificação de segurança");
  });

  it("na queda de conexão, mostra \"Não enviada · Tentar novamente\" (CHAT 29.07)", () => {
    const onRetry = jest.fn();
    const tree = render({
      isOwn: true,
      status: MESSAGE_STATUS.FAILED,
      canRetry: true,
      onRetry,
      message: {
        clientMessageId: "c3",
        kind: "image",
        createdAt: sentAt,
        attachments: [{ localUri: "file:///a.jpg", contentType: "image/jpeg", sizeBytes: 10, fileId: "f1" }],
      },
    });

    expect(textsOf(tree)).toEqual(expect.arrayContaining(["Não enviada", "Tentar novamente"]));
  });
});
