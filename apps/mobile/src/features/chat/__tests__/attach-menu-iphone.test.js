// O "+" do Chat (AJUSTE-040). No iPhone, uma janela não abre enquanto outra fecha: a escolha do arquivo espera a
// folha "Anexar" sair, e a prévia espera o seletor de fotos sair. No Android, tudo abre na hora. A conversa e o
// tópico usam este mesmo gancho e esta mesma camada (as telas estão em `figma-review-conversation.test.js`).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

jest.mock("expo-image-picker", () => ({
  launchCameraAsync: jest.fn(),
  launchImageLibraryAsync: jest.fn(),
  requestCameraPermissionsAsync: jest.fn(),
}));
jest.mock("expo-document-picker", () => ({ getDocumentAsync: jest.fn() }));

const React = require("react");
const DocumentPicker = require("expo-document-picker");
const ImagePicker = require("expo-image-picker");
const { act, create } = require("react-test-renderer");
const { Modal, Platform, Pressable } = require("react-native");
const AttachMenu = require("@/features/chat/components/AttachMenu").default;
const AttachmentPreview = require("@/features/chat/components/AttachmentPreview").default;
const { ChatAttachmentLayer, useChatAttachments } = require("@/features/chat/components/ChatAttachments");

const CONTEXT = Object.freeze({ roles: ["admin"], userId: "user-1" });
const PHOTO = { uri: "file:///foto.jpg", fileName: "foto.jpg", mimeType: "image/jpeg", fileSize: 1000 };
const PDF = { uri: "file:///escala.pdf", name: "escala.pdf", mimeType: "application/pdf", size: 1000 };
const PICKERS = {
  gallery: ImagePicker.launchImageLibraryAsync,
  camera: ImagePicker.launchCameraAsync,
  document: DocumentPicker.getDocumentAsync,
};
const OPTIONS = Object.keys(PICKERS);

let renderer;
let sendAttachments;

function Conversation() {
  const attach = useChatAttachments({ enabled: true, context: CONTEXT, isOffline: false, sendAttachments });
  return (
    <>
      <Pressable accessibilityLabel="Anexar" onPress={attach.composer.onAttach} />
      <ChatAttachmentLayer attach={attach} conversationTitle="Escala" />
    </>
  );
}

const pressable = (match) => renderer.root.findAll((node) => node.props.onPress && match(node.props))[0].props;
const sheet = () => renderer.root.findByType(AttachMenu).findByType(Modal).props;
const preview = () => renderer.root.findByType(AttachmentPreview).props;

const pressPlus = () =>
  act(async () => pressable(({ accessibilityLabel }) => accessibilityLabel === "Anexar").onPress());

/** Toca nas opções, uma atrás da outra, com a folha ainda na tela. */
async function tapOptions(...ids) {
  const options = ids.map((id) => pressable(({ testID, disabled }) => testID === `attach-option-${id}` && !disabled));
  await act(async () => options.forEach((option) => option.onPress()));
}

/** O iPhone avisa que a folha saiu da tela; aqui, o teste avisa no lugar dele. */
const sheetLeaves = () => act(async () => sheet().onDismiss());

const wait = (time) => act(async () => jest.advanceTimersByTime(time));

async function open(platform) {
  jest.replaceProperty(Platform, "OS", platform);
  await act(async () => {
    renderer = create(<Conversation />);
  });
  // Os tipos de arquivo aceitos chegam depois da primeira renderização.
  await wait(10);
  await pressPlus();
  expect(sheet().visible).toBe(true);
}

beforeEach(() => {
  jest.useFakeTimers({ doNotFake: ["nextTick", "setImmediate", "queueMicrotask"] });
  sendAttachments = jest.fn(() => true);
  ImagePicker.requestCameraPermissionsAsync.mockResolvedValue({ granted: true });
  OPTIONS.forEach((id) => PICKERS[id].mockReset().mockResolvedValue({ canceled: true, assets: null }));
});

afterEach(() => {
  act(() => renderer.unmount());
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("a escolha do arquivo", () => {
  it.each(OPTIONS)("no iPhone, \"%s\" fecha a folha e só abre depois que ela sai", async (id) => {
    await open("ios");

    await tapOptions(id);
    expect(sheet().visible).toBe(false);
    expect(PICKERS[id]).not.toHaveBeenCalled();

    await sheetLeaves();
    expect(PICKERS[id]).toHaveBeenCalledTimes(1);
  });

  it.each(OPTIONS)("no Android, \"%s\" fecha a folha e abre na hora", async (id) => {
    await open("android");

    await tapOptions(id);

    expect(sheet().visible).toBe(false);
    expect(PICKERS[id]).toHaveBeenCalledTimes(1);
  });

  it.each(["ios", "android"])("%s: de dois toques seguidos, vale o primeiro", async (platform) => {
    await open(platform);

    await tapOptions("gallery", "document");
    await sheetLeaves();

    expect(PICKERS.gallery).toHaveBeenCalledTimes(1);
    expect(PICKERS.document).not.toHaveBeenCalled();
  });

  it.each([
    ["pelo \"x\"", () => pressable(({ accessibilityLabel }) => accessibilityLabel === "Fechar").onPress()],
    ["por fora", () => pressable(({ testID }) => testID === "bottom-sheet-backdrop").onPress()],
    ["pelo voltar", () => sheet().onRequestClose()],
  ])("fechar a folha %s não abre nada", async (_how, close) => {
    await open("ios");

    await act(async () => close());
    expect(sheet().visible).toBe(false);
    await sheetLeaves();

    OPTIONS.forEach((id) => expect(PICKERS[id]).not.toHaveBeenCalled());
  });

  it("abrir a folha de novo esquece a escolha que ficou pendente", async () => {
    await open("ios");
    await tapOptions("gallery");

    await pressPlus();
    expect(sheet().visible).toBe(true);
    await act(async () => sheet().onRequestClose());
    await sheetLeaves();

    expect(PICKERS.gallery).not.toHaveBeenCalled();
  });
});

describe("a volta do seletor", () => {
  async function choose(platform, id, asset) {
    PICKERS[id].mockResolvedValue({ canceled: false, assets: [asset] });
    await open(platform);
    await tapOptions(id);
    await sheetLeaves();
  }

  it.each(["gallery", "camera"])("no iPhone, a prévia de \"%s\" espera o seletor sair", async (id) => {
    await choose("ios", id, PHOTO);

    // O seletor leva perto de 0,35 s para sair da tela.
    await wait(350);
    expect(preview().visible).toBe(false);
    // Nesse meio tempo, o "+" não põe a folha na frente dela.
    await pressPlus();
    expect(sheet().visible).toBe(false);

    await wait(350);
    expect(preview().visible).toBe(true);
    expect(preview().images.map(({ name }) => name)).toEqual(["foto.jpg"]);
  });

  it.each(["gallery", "camera"])("no Android, a prévia de \"%s\" abre na hora", async (id) => {
    await choose("android", id, PHOTO);

    expect(preview().visible).toBe(true);
  });

  it("com a prévia já aberta, as outras fotos entram sem espera", async () => {
    await choose("ios", "gallery", PHOTO);
    await wait(700);

    // Sem esperar a resposta: com uma espera a mais, o caso falha na conferência, e não por tempo.
    await act(async () => {
      preview().onAddMore();
    });

    expect(preview().images).toHaveLength(2);
  });

  it("no iPhone, o documento é enviado sem espera", async () => {
    await choose("ios", "document", PDF);

    expect(sendAttachments).toHaveBeenCalledWith(
      expect.objectContaining({ kind: "document", items: [expect.objectContaining({ name: "escala.pdf" })] }),
    );
  });
});
