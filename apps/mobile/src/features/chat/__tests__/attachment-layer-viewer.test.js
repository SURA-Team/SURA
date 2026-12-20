// Tela cheia da imagem (SPEC-029, CHAT 29.08; História 1, cenário 6): quem não
// pode anexar (sem `files.chatAttachments.create`) também abre a imagem que
// recebeu. As folhas de anexar continuam só para quem pode anexar.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { ChatAttachmentLayer } = require("@/features/chat/components/ChatAttachments");
const AttachMenu = require("@/features/chat/components/AttachMenu").default;
const ImageViewer = require("@/features/chat/components/ImageViewer").default;

function attachOf(enabled, viewer) {
  return {
    enabled,
    viewer,
    closeViewer: jest.fn(),
    menu: { options: [], showsSoonNote: false },
    isMenuOpen: false,
    closeMenu: jest.fn(),
    pick: jest.fn(),
    images: [],
    addMoreImages: jest.fn(),
    closePreview: jest.fn(),
    sendImages: jest.fn(),
    permission: null,
    closePermission: jest.fn(),
  };
}

function render(attach) {
  let tree;
  act(() => {
    tree = create(React.createElement(ChatAttachmentLayer, { attach, conversationTitle: "Escala" }));
  });
  return tree;
}

const VIEWER = { url: "https://arquivos.test/foto.jpg", authorName: "Ana", when: "10:00", caption: null };

describe("Tela cheia para quem não pode anexar", () => {
  it("abre a imagem sem as folhas de anexar", () => {
    const tree = render(attachOf(false, VIEWER));

    const viewer = tree.root.findByType(ImageViewer);
    expect(viewer.props.visible).toBe(true);
    expect(viewer.props.url).toBe(VIEWER.url);
    expect(tree.root.findAllByType(AttachMenu)).toHaveLength(0);
  });

  it("quem pode anexar continua com as folhas e a tela cheia", () => {
    const tree = render(attachOf(true, VIEWER));

    expect(tree.root.findByType(ImageViewer).props.visible).toBe(true);
    expect(tree.root.findAllByType(AttachMenu)).toHaveLength(1);
  });
});
