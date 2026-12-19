// Anexar (SPEC-029, T036; cenário 2.1 e 3.1): sem o antivírus no ambiente, a
// política de `chatAttachment` não traz documento nem áudio, e as duas opções
// ficam "Em breve", esmaecidas e sem resposta ao toque, com o rodapé do
// CHAT 29.01. Com a política completa, as quatro opções ficam disponíveis.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text } = require("react-native");
const AttachMenu = require("@/features/chat/components/AttachMenu").default;
const {
  ATTACH_OPTION,
  ATTACH_SOON_LABEL,
  ATTACH_SOON_NOTE,
  attachOptionsOf,
  localRejectionOf,
} = require("@/features/chat/attachment-model");
const { IMAGES_ONLY_POLICY } = require("@/services/files/files-service");
const { MOCK_UPLOAD_POLICY } = require("@/services/files/files-service.mock");

function render(menu, onSelect = jest.fn()) {
  let tree;
  act(() => {
    tree = create(
      React.createElement(AttachMenu, {
        visible: true,
        options: menu.options,
        showsSoonNote: menu.showsSoonNote,
        onSelect,
        onClose: jest.fn(),
      }),
    );
  });
  return tree;
}

const textsOf = (tree) => tree.root.findAllByType(Text).map((node) => [].concat(node.props.children).join(""));

describe("Anexar sem documento e áudio no ambiente (cenário 2.1)", () => {
  it("marca documento e áudio como \"Em breve\" e mostra o rodapé", () => {
    const menu = attachOptionsOf(IMAGES_ONLY_POLICY, { platform: "ios" });

    expect(menu.options.map((option) => [option.id, option.available])).toEqual([
      [ATTACH_OPTION.CAMERA, true],
      [ATTACH_OPTION.GALLERY, true],
      [ATTACH_OPTION.DOCUMENT, false],
      [ATTACH_OPTION.AUDIO, false],
    ]);
    expect(menu.showsSoonNote).toBe(true);

    const tree = render(menu);
    const texts = textsOf(tree);
    expect(texts).toEqual(
      expect.arrayContaining([
        "Anexar",
        "Câmera",
        "Tirar uma foto agora",
        "Galeria",
        "Até 10 imagens de uma vez",
        "Documento",
        "PDF, DOCX, XLSX, PPTX, TXT ou CSV até 25 MB",
        "Áudio",
        "Gravação de até 5 minutos",
        ATTACH_SOON_NOTE,
      ]),
    );
    expect(texts.filter((text) => text === ATTACH_SOON_LABEL)).toHaveLength(2);
    expect(tree.root.findByProps({ testID: "attach-soon-document" })).toBeTruthy();
    expect(tree.root.findByProps({ testID: "attach-soon-audio" })).toBeTruthy();
  });

  it("não responde ao toque na opção \"Em breve\"", () => {
    const onSelect = jest.fn();
    const tree = render(attachOptionsOf(IMAGES_ONLY_POLICY, { platform: "android" }), onSelect);

    const documentOption = tree.root.findByProps({ testID: "attach-option-document" });
    expect(documentOption.props.disabled).toBe(true);
    expect(documentOption.props.accessibilityState).toEqual({ disabled: true });

    act(() => tree.root.findByProps({ testID: "attach-option-gallery" }).props.onPress());
    expect(onSelect).toHaveBeenCalledWith(ATTACH_OPTION.GALLERY);
  });

  it("recusa o documento na hora, sem enviar, quando o ambiente não o aceita", () => {
    const pdf = { contentType: "application/pdf", sizeBytes: 1000 };

    expect(localRejectionOf(pdf, IMAGES_ONLY_POLICY, "document")).toEqual({
      reason: "type",
      text: "Tipo de arquivo não aceito",
    });
  });
});

describe("Anexar com o antivírus liberado", () => {
  it("deixa as quatro opções disponíveis, sem o rodapé", () => {
    const menu = attachOptionsOf(MOCK_UPLOAD_POLICY, { platform: "ios" });

    expect(menu.options.every((option) => option.available)).toBe(true);
    expect(menu.showsSoonNote).toBe(false);

    const texts = textsOf(render(menu));
    expect(texts).not.toContain(ATTACH_SOON_LABEL);
    expect(texts).not.toContain(ATTACH_SOON_NOTE);
  });

  it("na web, deixa de fora a câmera e a gravação (pendência 6 da PO)", () => {
    const menu = attachOptionsOf(MOCK_UPLOAD_POLICY, { platform: "web" });

    expect(menu.options.map((option) => option.id)).toEqual([ATTACH_OPTION.GALLERY, ATTACH_OPTION.DOCUMENT]);
  });

  it("recusa ZIP e documento acima do limite com o texto do CHAT 29.07", () => {
    expect(localRejectionOf({ contentType: "application/zip", sizeBytes: 10 }, MOCK_UPLOAD_POLICY, "document")).toEqual({
      reason: "type",
      text: "Tipo de arquivo não aceito",
    });
    expect(
      localRejectionOf({ contentType: "application/pdf", sizeBytes: 26 * 1024 * 1024 }, MOCK_UPLOAD_POLICY, "document"),
    ).toEqual({ reason: "size", text: "Acima de 25 MB" });
    expect(localRejectionOf({ contentType: "application/pdf", sizeBytes: 1024 }, MOCK_UPLOAD_POLICY, "document")).toBeNull();
  });
});
