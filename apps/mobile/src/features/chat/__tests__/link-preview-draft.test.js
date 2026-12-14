// Lógica da prévia no campo de escrever (SPEC-032, T064 e T068; parte de
// comportamento da T045, sem o desenho): o pedido sai 600 ms depois da última
// tecla, só do primeiro link e só com conexão; `unavailable` ou falha é só o
// link, sem erro; a resposta de um link antigo é descartada; removida, a
// prévia do mesmo link não volta e o envio sai sem `linkPreviewId`; o toque em
// enviar durante "carregando" sai na hora, sem `linkPreviewId`, e a resposta
// tardia não volta (DEC-101 q1, N16); a prévia que vence em menos de 60
// segundos é pedida de novo no toque (N15), com a espera limitada ao tempo da
// busca: falha ou demora sai só com o link. Os estados na tela (CHAT 32.05 a
// 32.09) ficam para a T045 com o desenho.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const chatService = require("@/services/chat/chat-service");
const { LINK_PREVIEW_STATUS } = require("@/services/chat/chat-types");
const {
  default: useLinkPreviewDraft,
  LINK_PREVIEW_DEBOUNCE_MS,
  LINK_PREVIEW_DRAFT_STATUS: STATUS,
  LINK_PREVIEW_SEND_WAIT_MS,
} = require("@/features/chat/useLinkPreviewDraft");

const CONTEXT = Object.freeze({ roles: ["employee"], userId: "user-2" });
const NOW = Date.parse("2026-12-14T12:00:00Z");
const URL_A = "https://exemplo.com.br/escala";
const URL_B = "https://outro.com.br/";

let renderer;
const hookRef = { current: null };
let props;

// O componente de teste guarda o resultado do gancho em `holder.current`.
function createHarness(holder) {
  return function Harness({ text, isOffline }) {
    holder.current = useLinkPreviewDraft(text, { isOffline, context: CONTEXT, now: () => NOW });
    return null;
  };
}

const Harness = createHarness(hookRef);

async function render(text, { isOffline = false } = {}) {
  props = { text, isOffline };
  await act(async () => {
    renderer = create(React.createElement(Harness, props));
  });
}

async function type(text, { isOffline = props.isOffline } = {}) {
  props = { text, isOffline };
  await act(async () => {
    renderer.update(React.createElement(Harness, props));
  });
}

async function advance(ms) {
  await act(async () => {
    jest.advanceTimersByTime(ms);
  });
}

/** Toque em enviar: o id que vai no envio. */
async function send(body) {
  let id;
  await act(async () => {
    id = await hookRef.current.takeForSend(body);
  });
  return id;
}

async function flush() {
  await act(async () => {
    await Promise.resolve();
    await Promise.resolve();
  });
}

function ready(url, { id = "00000000-0000-4000-8000-000000000001", expiresInMs = 3600000 } = {}) {
  return {
    status: LINK_PREVIEW_STATUS.READY,
    url,
    preview: { id, url, title: "Escala da semana", hasImage: true },
    expiresAt: new Date(NOW + expiresInMs).toISOString(),
  };
}

/** Pedido controlado pelo teste: devolve `resolve` e `reject`. */
function deferred() {
  let resolve;
  let reject;
  const promise = new Promise((ok, fail) => {
    resolve = ok;
    reject = fail;
  });
  return { promise, resolve, reject };
}

let createLinkPreview;

beforeEach(() => {
  jest.useFakeTimers();
  createLinkPreview = jest.spyOn(chatService, "createLinkPreview");
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
  jest.useRealTimers();
});

describe("pedido da prévia", () => {
  it("sai 600 ms depois da última tecla, com 'carregando' até a resposta", async () => {
    const pending = deferred();
    createLinkPreview.mockReturnValue(pending.promise);
    await render(`veja ${URL_A}`);

    await advance(LINK_PREVIEW_DEBOUNCE_MS - 100);
    await type(`veja ${URL_A} agora`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS - 1);
    expect(createLinkPreview).not.toHaveBeenCalled();
    expect(hookRef.current.status).toBe(STATUS.IDLE);

    await advance(1);
    expect(createLinkPreview).toHaveBeenCalledTimes(1);
    expect(createLinkPreview).toHaveBeenCalledWith({ url: URL_A }, CONTEXT);
    expect(hookRef.current.status).toBe(STATUS.LOADING);

    await act(async () => pending.resolve(ready(URL_A)));
    expect(hookRef.current.status).toBe(STATUS.READY);
    expect(hookRef.current.preview).toMatchObject({ url: URL_A, title: "Escala da semana" });
  });

  it("não pede de novo enquanto o primeiro link é o mesmo", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    await type(`${URL_A} e mais texto`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(createLinkPreview).toHaveBeenCalledTimes(1);
    expect(hookRef.current.status).toBe(STATUS.READY);
  });

  it("com dois links, só o primeiro é pedido (cenário 2.6)", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(`${URL_A} e ${URL_B}`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(createLinkPreview).toHaveBeenCalledTimes(1);
    expect(createLinkPreview).toHaveBeenCalledWith({ url: URL_A }, CONTEXT);
  });

  it("www. é pedido com https://, e o link em código não é pedido", async () => {
    createLinkPreview.mockResolvedValue({ status: LINK_PREVIEW_STATUS.UNAVAILABLE, url: "x" });
    await render("`https://dentro.com.br` e www.exemplo.com.br");
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(createLinkPreview).toHaveBeenCalledWith({ url: "https://www.exemplo.com.br" }, CONTEXT);
  });

  it("sem link, nenhum pedido", async () => {
    await render("só texto, 5 * 3");
    await advance(LINK_PREVIEW_DEBOUNCE_MS * 2);

    expect(createLinkPreview).not.toHaveBeenCalled();
    expect(hookRef.current.link).toBeNull();
  });

  it("sem conexão, nenhum pedido; com a conexão de volta, pede (CHAT 32.09)", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(URL_A, { isOffline: true });
    await advance(LINK_PREVIEW_DEBOUNCE_MS * 2);
    expect(createLinkPreview).not.toHaveBeenCalled();
    expect(hookRef.current.status).toBe(STATUS.IDLE);

    await type(URL_A, { isOffline: false });
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(createLinkPreview).toHaveBeenCalledTimes(1);
  });

  it("unavailable fica só com o link, sem erro (cenário 2.2, CHAT 32.08)", async () => {
    createLinkPreview.mockResolvedValue({ status: LINK_PREVIEW_STATUS.UNAVAILABLE, url: URL_B });
    await render(URL_B);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(hookRef.current.status).toBe(STATUS.UNAVAILABLE);
    expect(hookRef.current.preview).toBeNull();
  });

  it("falha do pedido também fica só com o link, sem erro", async () => {
    createLinkPreview.mockRejectedValue(new Error("rede"));
    await render(URL_B);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(hookRef.current.status).toBe(STATUS.UNAVAILABLE);
    expect(await send(URL_B)).toBeNull();
  });

  it("descarta a resposta de um link que deixou de ser o primeiro", async () => {
    const first = deferred();
    createLinkPreview.mockReturnValueOnce(first.promise).mockResolvedValueOnce({
      status: LINK_PREVIEW_STATUS.UNAVAILABLE,
      url: URL_B,
    });
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(hookRef.current.status).toBe(STATUS.LOADING);

    await type(URL_B);
    expect(hookRef.current.status).toBe(STATUS.IDLE);
    await act(async () => first.resolve(ready(URL_A)));
    expect(hookRef.current.status).toBe(STATUS.IDLE);
    expect(hookRef.current.preview).toBeNull();

    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();
    expect(hookRef.current.status).toBe(STATUS.UNAVAILABLE);
  });
});

describe("remover a prévia (cenário 2.4, CHAT 32.06)", () => {
  it("tira a prévia, que não volta para o mesmo link, e o envio sai sem linkPreviewId", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();
    expect(hookRef.current.status).toBe(STATUS.READY);

    await act(async () => hookRef.current.remove());
    expect(hookRef.current.status).toBe(STATUS.IDLE);
    expect(hookRef.current.preview).toBeNull();

    await type(`${URL_A} com mais texto`);
    await advance(LINK_PREVIEW_DEBOUNCE_MS * 2);
    expect(createLinkPreview).toHaveBeenCalledTimes(1);

    let id;
    await act(async () => {
      id = await hookRef.current.takeForSend(`${URL_A} com mais texto`);
    });
    expect(id).toBeNull();
  });

  it("um link novo volta a ter prévia", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();
    await act(async () => hookRef.current.remove());

    await type(URL_B);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);

    expect(createLinkPreview).toHaveBeenCalledTimes(2);
    expect(createLinkPreview).toHaveBeenLastCalledWith({ url: URL_B }, CONTEXT);
  });
});

describe("envio", () => {
  it("leva o id da prévia pronta do primeiro link e limpa o campo", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A, { id: "00000000-0000-4000-8000-0000000000aa" }));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    let id;
    await act(async () => {
      id = await hookRef.current.takeForSend(`veja ${URL_A}`);
    });

    expect(id).toBe("00000000-0000-4000-8000-0000000000aa");
    expect(hookRef.current.status).toBe(STATUS.IDLE);
    expect(createLinkPreview).toHaveBeenCalledTimes(1);
  });

  it("não leva o id quando o primeiro link do texto enviado é outro", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(await send(`${URL_B} ${URL_A}`)).toBeNull();
  });

  it("durante 'carregando', sai na hora sem id, e a resposta tardia não volta (DEC-101 q1, N16)", async () => {
    const pending = deferred();
    createLinkPreview.mockReturnValue(pending.promise);
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    expect(hookRef.current.status).toBe(STATUS.LOADING);

    let id = "não respondeu";
    await act(async () => {
      id = await hookRef.current.takeForSend(URL_A);
    });
    expect(id).toBeNull();
    // O pedido HTTP não é cancelado: segue, e a resposta é descartada.
    expect(createLinkPreview).toHaveBeenCalledTimes(1);

    // O campo esvaziado e escrito de novo com o mesmo link.
    await type("");
    await type(URL_A);
    await act(async () => pending.resolve(ready(URL_A)));
    expect(hookRef.current.status).toBe(STATUS.IDLE);
    expect(hookRef.current.preview).toBeNull();
  });

  it("com o texto ainda no campo depois do toque, a prévia é pedida de novo", async () => {
    // Revisão da SPEC-032: `takeForSend` limpava a prévia, mas o efeito do
    // pedido só rodava de novo com o texto mudado; envio recusado deixava o
    // campo com o link e sem prévia até a próxima tecla.
    createLinkPreview.mockResolvedValue(ready(URL_A));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();
    await send(URL_A);
    expect(hookRef.current.status).toBe(STATUS.IDLE);

    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(createLinkPreview).toHaveBeenCalledTimes(2);
    expect(hookRef.current.status).toBe(STATUS.READY);
  });

  it("pede de novo no toque a prévia que vence em menos de 60 segundos (N15)", async () => {
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { id: "00000000-0000-4000-8000-000000000001", expiresInMs: 59000 }))
      .mockResolvedValueOnce(ready(URL_A, { id: "00000000-0000-4000-8000-000000000002" }));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    let id;
    await act(async () => {
      id = await hookRef.current.takeForSend(URL_A);
    });

    expect(createLinkPreview).toHaveBeenCalledTimes(2);
    expect(createLinkPreview).toHaveBeenLastCalledWith({ url: URL_A }, CONTEXT);
    expect(id).toBe("00000000-0000-4000-8000-000000000002");
  });

  it("o pedido renovado que não fica pronto sai sem id", async () => {
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { expiresInMs: 1000 }))
      .mockResolvedValueOnce({ status: LINK_PREVIEW_STATUS.UNAVAILABLE, url: URL_A });
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(await send(URL_A)).toBeNull();
  });

  it("o pedido renovado que falha sai sem id (N15)", async () => {
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { expiresInMs: 1000 }))
      .mockRejectedValueOnce(new Error("rede"));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(await send(URL_A)).toBeNull();
  });

  it("o pedido renovado que passa do teto sai sem id, e a resposta tardia é descartada (N15)", async () => {
    // Decisão da Tech Lead de 2026-12-14: a espera do envio tem teto no tempo
    // da busca, para a prévia nunca impedir o envio (ADR-051, item 4).
    const slow = deferred();
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { expiresInMs: 1000 }))
      .mockReturnValueOnce(slow.promise);
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    let settled = false;
    let id = "não respondeu";
    let taking;
    await act(async () => {
      taking = hookRef.current.takeForSend(URL_A).then((value) => {
        settled = true;
        id = value;
      });
    });
    // O envio esvazia o campo.
    await type("");
    await advance(LINK_PREVIEW_SEND_WAIT_MS - 1);
    expect(settled).toBe(false);

    await advance(1);
    await act(async () => taking);
    expect(settled).toBe(true);
    expect(id).toBeNull();

    await act(async () => slow.resolve(ready(URL_A, { id: "00000000-0000-4000-8000-000000000009" })));
    expect(id).toBeNull();
    expect(hookRef.current.preview).toBeNull();
  });

  it("o pedido renovado que volta antes do teto leva o id novo (N15)", async () => {
    const quick = deferred();
    createLinkPreview
      .mockResolvedValueOnce(ready(URL_A, { expiresInMs: 1000 }))
      .mockReturnValueOnce(quick.promise);
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    let id;
    let taking;
    await act(async () => {
      taking = hookRef.current.takeForSend(URL_A).then((value) => {
        id = value;
      });
    });
    await type("");
    await advance(LINK_PREVIEW_SEND_WAIT_MS - 100);
    await act(async () => quick.resolve(ready(URL_A, { id: "00000000-0000-4000-8000-000000000003" })));
    await act(async () => taking);

    expect(id).toBe("00000000-0000-4000-8000-000000000003");
    expect(createLinkPreview).toHaveBeenCalledTimes(2);
  });

  it("a prévia que vence depois dos 60 segundos não é pedida de novo", async () => {
    createLinkPreview.mockResolvedValue(ready(URL_A, { expiresInMs: 61000 }));
    await render(URL_A);
    await advance(LINK_PREVIEW_DEBOUNCE_MS);
    await flush();

    expect(await send(URL_A)).toBe("00000000-0000-4000-8000-000000000001");
    expect(createLinkPreview).toHaveBeenCalledTimes(1);
  });
});
