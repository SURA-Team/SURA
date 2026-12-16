// Prévia de link no modo de edição do campo de escrever (SPEC-032, T077; N12;
// pesquisa, R10): com o mesmo primeiro link, o campo mostra a prévia atual da
// mensagem, sem pedir de novo, e o salvar manda `linkPreviewId` ausente;
// removida, manda `null`; com um link novo, a prévia dele é pedida e o salvar
// manda o `id` novo, ou `null` quando ela não ficou pronta. O estado da edição
// leva `linkPreviewId` ao `editMessage` só quando a chave vem.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const {
  LINK_PREVIEW_LOADING_LABEL,
  LINK_PREVIEW_REMOVE_LABEL,
} = require("@/features/chat/components/LinkPreviewCard");
const chatService = require("@/services/chat/chat-service");
const { LINK_PREVIEW_STATUS } = require("@/services/chat/chat-types");
const { LINK_PREVIEW_DEBOUNCE_MS } = require("@/features/chat/useLinkPreviewDraft");
const { createMessageEditDraftStore } = require("@/features/chat/useMessageEditDraft");

const CONTEXT = Object.freeze({ roles: ["employee"], userId: "user-1" });
const URL_A = "https://exemplo.com.br/escala";
const URL_B = "https://exemplo.com.br/plantao";
const ORIGINAL_ID = "00000000-0000-4000-8000-0000000000a1";
const NEW_ID = "00000000-0000-4000-8000-0000000000b2";

const ORIGINAL_PREVIEW = Object.freeze({
  id: ORIGINAL_ID,
  url: URL_A,
  title: "Escala da semana",
  description: "Plantões de 8 a 14 de dezembro.",
  siteName: "Exemplo",
  hasImage: false,
});

let renderer;
let save;
let createLinkPreview;

const field = () => renderer.root.findByType(TextInput);
const saveButton = () => renderer.root.findByProps({ accessibilityLabel: "Salvar edição" });
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const byLabel = (label) => renderer.root.findAll((node) => node.props.accessibilityLabel === label);
const isLoading = () => byLabel(LINK_PREVIEW_LOADING_LABEL).length > 0;
const removeButtons = () =>
  renderer.root.findAll(
    (node) => node.props.accessibilityLabel === LINK_PREVIEW_REMOVE_LABEL && typeof node.props.onPress === "function",
  );

function ready(url, id = NEW_ID) {
  return {
    status: LINK_PREVIEW_STATUS.READY,
    url,
    preview: { id, url, title: "Plantão do fim de semana", hasImage: false },
    expiresAt: new Date(Date.now() + 60 * 60 * 1000).toISOString(),
  };
}

/** O `edit` de `useMessageEditDraft`, com o rascunho guardado no próprio teste. */
function EditHarness({ original, originalLinkPreview }) {
  const [draft, setDraft] = React.useState(original);
  const edit = {
    isEditing: true,
    isSaving: false,
    messageId: "msg-1",
    original,
    draft,
    originalLinkPreview,
    error: null,
    canSave: draft !== original && draft.trim().length > 0,
    setDraft,
    save,
    cancel: jest.fn(),
  };

  return React.createElement(Composer, { onSend: jest.fn(), edit, context: CONTEXT });
}

async function render({ original = `Escala: ${URL_A}`, originalLinkPreview = ORIGINAL_PREVIEW } = {}) {
  await act(async () => {
    renderer = create(React.createElement(EditHarness, { original, originalLinkPreview }));
  });
}

async function type(text) {
  await act(async () => {
    field().props.onChangeText(text);
  });
}

async function advance(ms) {
  await act(async () => {
    jest.advanceTimersByTime(ms);
  });
}

async function press(node) {
  await act(async () => {
    node.props.onPress();
  });
}

beforeEach(() => {
  jest.useFakeTimers();
  save = jest.fn(() => true);
  createLinkPreview = jest.spyOn(chatService, "createLinkPreview");
  jest.spyOn(chatService, "loadLinkPreviewImage").mockRejectedValue(new Error("sem imagem"));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("prévia de link na edição (N12)", () => {
  it("mostra a prévia atual sem pedir de novo e, com o mesmo link, salva sem linkPreviewId", async () => {
    await render();
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(texts()).toContain(ORIGINAL_PREVIEW.title);
    expect(removeButtons()).toHaveLength(1);
    expect(createLinkPreview).not.toHaveBeenCalled();

    await type(`Escala nova: ${URL_A}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(createLinkPreview).not.toHaveBeenCalled();
    await press(saveButton());

    expect(save).toHaveBeenCalledTimes(1);
    expect(save.mock.calls[0][0]).toEqual({});
  });

  it("removida a prévia atual, ela não volta com o mesmo link e o salvar manda null", async () => {
    await render();

    await press(removeButtons()[0]);
    expect(texts()).not.toContain(ORIGINAL_PREVIEW.title);

    await type(`Escala nova: ${URL_A}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(texts()).not.toContain(ORIGINAL_PREVIEW.title);
    expect(createLinkPreview).not.toHaveBeenCalled();
    await press(saveButton());

    expect(save.mock.calls[0][0]).toEqual({ linkPreviewId: null });
  });

  it("com um link novo, pede a prévia dele e salva com o id novo", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_B));
    await render();

    await type(`Escala: ${URL_B}`);
    expect(texts()).not.toContain(ORIGINAL_PREVIEW.title);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(createLinkPreview).toHaveBeenCalledWith({ url: URL_B }, CONTEXT);
    expect(texts()).toContain("Plantão do fim de semana");
    await press(saveButton());

    expect(save.mock.calls[0][0]).toEqual({ linkPreviewId: NEW_ID });
  });

  it("com um link novo ainda carregando ou sem prévia, salva com null", async () => {
    createLinkPreview.mockReturnValue(new Promise(() => {}));
    await render();

    await type(`Escala: ${URL_B}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(isLoading()).toBe(true);
    await press(saveButton());

    expect(save.mock.calls[0][0]).toEqual({ linkPreviewId: null });
  });

  it("sem link no texto novo, a prévia sai e o salvar manda null", async () => {
    await render();

    await type("Escala sem link");
    expect(removeButtons()).toHaveLength(0);
    await press(saveButton());

    expect(save.mock.calls[0][0]).toEqual({ linkPreviewId: null });
  });

  it("sem prévia na mensagem e sem prévia nova, salva sem linkPreviewId", async () => {
    createLinkPreview.mockResolvedValue({ status: LINK_PREVIEW_STATUS.UNAVAILABLE, url: URL_B });
    await render({ original: "Bom dia", originalLinkPreview: null });

    await type(`Bom dia ${URL_B}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await press(saveButton());

    expect(save.mock.calls[0][0]).toEqual({});
  });
});

describe("estado da edição com a prévia", () => {
  const START = Date.now();
  const message = {
    id: "msg-1",
    conversationId: "conv-1",
    seq: 3,
    author: { id: "user-1", name: "Ana Lima", status: "active" },
    kind: "text",
    body: `Escala: ${URL_A}`,
    createdAt: new Date(START).toISOString(),
    editableUntil: new Date(START + 15 * 60 * 1000).toISOString(),
    linkPreview: ORIGINAL_PREVIEW,
  };

  function store(editMessage) {
    const created = createMessageEditDraftStore("conv-1", CONTEXT, {
      deps: {
        editMessage,
        now: () => START,
        getRealtimeSnapshot: () => ({ isOffline: false }),
        subscribeRealtimeStatus: () => () => {},
      },
    });
    created.mount();
    return created;
  }

  it("guarda a prévia atual e manda linkPreviewId só quando a chave vem", async () => {
    const editMessage = jest.fn(async (_c, id, input) => ({ ...message, id, body: input.body }));
    const edit = store(editMessage);

    expect(edit.start(message, { canPublish: true })).toBe(true);
    expect(edit.getSnapshot().originalLinkPreview).toEqual(ORIGINAL_PREVIEW);

    edit.setDraft(`Escala nova: ${URL_A}`);
    expect(edit.save()).toBe(true);
    expect(editMessage).toHaveBeenLastCalledWith(
      "conv-1",
      "msg-1",
      { body: `Escala nova: ${URL_A}` },
      CONTEXT,
    );
    await act(async () => {});

    edit.start(message, { canPublish: true });
    edit.setDraft("Escala sem link");
    edit.save({ linkPreviewId: null });
    expect(editMessage).toHaveBeenLastCalledWith(
      "conv-1",
      "msg-1",
      { body: "Escala sem link", linkPreviewId: null },
      CONTEXT,
    );
    edit.dispose();
  });
});
