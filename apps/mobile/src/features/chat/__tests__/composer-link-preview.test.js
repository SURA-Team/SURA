// Prévia de link no campo de escrever (SPEC-032, T045, T066 e T068; CHAT
// 32.05, 32.06, 32.08 e 32.09): o link pede a prévia 600 ms depois da última
// tecla e mostra "carregando"; pronta, a prévia aparece com "remover";
// indisponível, só o link, sem erro (cenário 2.2); sem conexão, nenhum pedido;
// com dois links, só o primeiro (cenário 2.6); removida, o envio sai sem
// `linkPreviewId` e a prévia do mesmo link não volta (cenário 2.4); o toque em
// enviar durante "carregando" envia na hora, sem `linkPreviewId`, e a resposta
// tardia não volta ao campo (DEC-101 q1, N16); a prévia que vence em menos de
// 60 segundos é pedida de novo no toque em enviar (N15).
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const { Text, TextInput } = require("react-native");
const Composer = require("@/features/chat/components/Composer").default;
const { MARKDOWN_HINT } = require("@/features/chat/components/Composer");
const {
  LINK_PREVIEW_LOADING_LABEL,
  LINK_PREVIEW_REMOVE_LABEL,
} = require("@/features/chat/components/LinkPreviewCard");
const chatService = require("@/services/chat/chat-service");
const { LINK_PREVIEW_STATUS } = require("@/services/chat/chat-types");
const { LINK_PREVIEW_DEBOUNCE_MS } = require("@/features/chat/useLinkPreviewDraft");

const CONTEXT = Object.freeze({ roles: ["employee"], userId: "user-2" });
const URL_A = "https://exemplo.com.br/escala";
const URL_B = "https://outro.com.br/";
const PREVIEW_ID = "00000000-0000-4000-8000-000000000001";

let renderer;
let onSend;
let createLinkPreview;

const field = () => renderer.root.findByType(TextInput);
const sendButton = () => renderer.root.findByProps({ accessibilityLabel: "Enviar mensagem" });
const texts = () => renderer.root.findAllByType(Text).map((node) => node.props.children);
const byLabel = (label) => renderer.root.findAll((node) => node.props.accessibilityLabel === label);
const isLoading = () => byLabel(LINK_PREVIEW_LOADING_LABEL).length > 0;
const removeButtons = () =>
  renderer.root.findAll(
    (node) => node.props.accessibilityLabel === LINK_PREVIEW_REMOVE_LABEL && typeof node.props.onPress === "function",
  );

function ready(url, { id = PREVIEW_ID, expiresInMs = 60 * 60 * 1000, hasImage = false } = {}) {
  return {
    status: LINK_PREVIEW_STATUS.READY,
    url,
    preview: {
      id,
      url,
      title: "Escala da semana",
      description: "Plantões de 8 a 14 de dezembro.",
      siteName: "Exemplo",
      hasImage,
    },
    expiresAt: new Date(Date.now() + expiresInMs).toISOString(),
  };
}

function deferred() {
  let resolve;
  const promise = new Promise((ok) => {
    resolve = ok;
  });
  return { promise, resolve };
}

async function render(props = {}) {
  await act(async () => {
    renderer = create(React.createElement(Composer, { onSend, context: CONTEXT, ...props }));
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

async function flush() {
  await act(async () => {
    for (let round = 0; round < 5; round += 1) await Promise.resolve();
  });
}

async function pressSend() {
  await act(async () => {
    sendButton().props.onPress();
  });
  await flush();
}

beforeEach(() => {
  jest.useFakeTimers();
  onSend = jest.fn(() => true);
  createLinkPreview = jest.spyOn(chatService, "createLinkPreview");
  jest.spyOn(chatService, "loadLinkPreviewImage").mockRejectedValue(new Error("sem imagem"));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("prévia de link no campo de escrever", () => {
  it("(CHAT 32.05) pede 600 ms depois da última tecla e mostra 'carregando' com remover", async () => {
    const pending = deferred();
    createLinkPreview.mockReturnValue(pending.promise);
    await render();

    await type(`Veja: ${URL_A}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS - 1);
    expect(createLinkPreview).not.toHaveBeenCalled();
    expect(isLoading()).toBe(false);

    await advance(1);
    expect(createLinkPreview).toHaveBeenCalledWith({ url: URL_A }, CONTEXT);
    expect(isLoading()).toBe(true);
    expect(removeButtons()).toHaveLength(1);

    await act(async () => pending.resolve(ready(URL_A)));
    expect(isLoading()).toBe(false);
  });

  it("(CHAT 32.06) pronta, mostra título, descrição, site e remover; envia com linkPreviewId", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render();
    await type(`Veja: ${URL_A}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(texts()).toEqual(
      expect.arrayContaining(["Escala da semana", "Plantões de 8 a 14 de dezembro.", "Exemplo"]),
    );
    expect(removeButtons()).toHaveLength(1);

    await pressSend();
    expect(onSend).toHaveBeenCalledWith(`Veja: ${URL_A}`, { linkPreviewId: PREVIEW_ID });
    expect(field().props.value).toBe("");
    expect(texts()).not.toContain("Escala da semana");
  });

  it("(DEC-101 q2) sem imagem, o cartão fica sem a área da imagem", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A, { hasImage: false }));
    await render();
    await type(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(texts()).toContain("Escala da semana");
    expect(renderer.root.findAllByProps({ testID: "link-preview-image-area" })).toHaveLength(0);
  });

  it("(cenário 2.2, CHAT 32.08) indisponível, só o link, sem erro e sem prévia no envio", async () => {
    createLinkPreview.mockResolvedValue({ status: LINK_PREVIEW_STATUS.UNAVAILABLE, url: URL_B });
    await render();
    await type(URL_B);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(isLoading()).toBe(false);
    expect(removeButtons()).toHaveLength(0);
    expect(texts().filter((value) => typeof value === "string" && /erro|falh/i.test(value))).toEqual([]);

    // A nota "Sem prévia" da conversa (CHAT 32.08) depende deste aviso.
    await pressSend();
    expect(onSend).toHaveBeenCalledWith(URL_B, { linkPreviewUnavailable: true });
  });

  it("(CHAT 32.03, 32.05 e 32.06) a dica da marcação some enquanto a prévia aparece", async () => {
    const pending = deferred();
    createLinkPreview.mockReturnValue(pending.promise);
    await render();
    await act(async () => field().props.onFocus());
    await type(`Veja: ${URL_A}`);
    expect(texts()).toContain(MARKDOWN_HINT);

    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(isLoading()).toBe(true);
    expect(texts()).not.toContain(MARKDOWN_HINT);

    await act(async () => pending.resolve(ready(URL_A)));
    await flush();
    expect(texts()).toContain("Escala da semana");
    expect(texts()).not.toContain(MARKDOWN_HINT);
  });

  it("(CHAT 32.09) sem conexão, nenhum pedido e nenhuma prévia", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render({ isOffline: true });
    await type(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS * 2);
    await flush();

    expect(createLinkPreview).not.toHaveBeenCalled();
    expect(isLoading()).toBe(false);
    expect(removeButtons()).toHaveLength(0);
  });

  it("(cenário 2.6) com dois links, só o primeiro é pedido", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render();
    await type(`${URL_A} e ${URL_B}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(createLinkPreview).toHaveBeenCalledTimes(1);
    expect(createLinkPreview).toHaveBeenCalledWith({ url: URL_A }, CONTEXT);
  });

  it("(cenário 2.4) removida, some, não volta para o mesmo link e o envio sai sem linkPreviewId", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render();
    await type(`Veja: ${URL_A}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    await act(async () => {
      removeButtons()[0].props.onPress();
    });
    expect(texts()).not.toContain("Escala da semana");

    await type(`Veja: ${URL_A} hoje`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS * 2);
    await flush();
    expect(createLinkPreview).toHaveBeenCalledTimes(1);
    expect(texts()).not.toContain("Escala da semana");

    await pressSend();
    expect(onSend).toHaveBeenCalledWith(`Veja: ${URL_A} hoje`);
  });

  it("(DEC-101 q1, N16) enviar durante 'carregando' sai na hora sem linkPreviewId, e a resposta tardia não volta", async () => {
    const pending = deferred();
    createLinkPreview.mockReturnValue(pending.promise);
    await render();
    await type(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(isLoading()).toBe(true);

    await pressSend();
    expect(onSend).toHaveBeenCalledTimes(1);
    expect(onSend).toHaveBeenCalledWith(URL_A);
    expect(isLoading()).toBe(false);

    await act(async () => pending.resolve(ready(URL_A)));
    await flush();
    expect(texts()).not.toContain("Escala da semana");
    expect(removeButtons()).toHaveLength(0);
  });

  it("(N15) a prévia que vence em menos de 60 s é pedida de novo no toque em enviar", async () => {
    const renewedId = "00000000-0000-4000-8000-000000000002";
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { expiresInMs: 30 * 1000 }))
      .mockResolvedValueOnce(ready(URL_A, { id: renewedId }));
    await render();
    await type(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    await pressSend();
    expect(createLinkPreview).toHaveBeenCalledTimes(2);
    expect(onSend).toHaveBeenCalledWith(URL_A, { linkPreviewId: renewedId });
  });

  it("os envios saem na ordem dos toques, mesmo quando o primeiro espera a prévia (N15)", async () => {
    const renewal = deferred();
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { expiresInMs: 30 * 1000 }))
      .mockReturnValueOnce(renewal.promise);
    await render();
    await type(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    await pressSend();
    await type("segunda");
    await pressSend();
    expect(onSend).not.toHaveBeenCalled();

    await act(async () => renewal.resolve(ready(URL_A, { id: PREVIEW_ID })));
    await flush();
    expect(onSend.mock.calls).toEqual([[URL_A, { linkPreviewId: PREVIEW_ID }], ["segunda"]]);
  });
});
