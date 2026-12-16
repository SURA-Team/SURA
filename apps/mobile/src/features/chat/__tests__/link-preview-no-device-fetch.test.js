// O aparelho nunca busca o site do link (SPEC-032, T047; cenário 2.5;
// ADR-051, item 1; DEC-017 q6): com o `fetch` espionado, o pedido da prévia, o
// envio com a prévia e a imagem, no Android e no iOS e no web, só chamam o
// `chat-api`; nenhuma chamada sai para o endereço do link nem para a imagem na
// origem, e o token vai só no cabeçalho.
jest.mock("@/services/storage/token-storage", () => ({
  getAccessToken: jest.fn(async () => "access-1"),
}));
jest.mock("@/services/auth/session-activity", () => ({
  markAuthenticatedActivity: jest.fn(),
}));

const API_BASE_URL = "https://api.sura.test";

process.env.EXPO_PUBLIC_USE_MOCKS = "false";
process.env.EXPO_PUBLIC_API_BASE_URL = API_BASE_URL;

const React = require("react");
const { act, create } = require("react-test-renderer");
const chat = require("@/services/chat/chat-service");
const webImage = require("@/services/chat/link-preview-image.web");
const {
  default: useLinkPreviewDraft,
  LINK_PREVIEW_DEBOUNCE_MS,
  LINK_PREVIEW_DRAFT_STATUS,
} = require("@/features/chat/useLinkPreviewDraft");

const SITE = "https://site-externo.com.br/escala";
const SITE_IMAGE = "https://site-externo.com.br/capa.jpg";
const PREVIEW_ID = "1d6f0c3a-2b84-4e57-9c1d-8a7e5f4b3c20";
const API_PREFIX = `${API_BASE_URL}/api/v1/chat/`;

const READY = {
  status: "ready",
  url: SITE,
  preview: { id: PREVIEW_ID, url: SITE, title: "Escala", siteName: "Externo", hasImage: true },
  expiresAt: "2099-01-01T00:00:00Z",
};

function jsonResponse(data) {
  return {
    ok: true,
    status: 200,
    headers: { get: () => "application/json" },
    text: async () => JSON.stringify({ success: true, data }),
  };
}

function imageResponse() {
  return {
    ok: true,
    status: 200,
    headers: { get: (name) => (name.toLowerCase() === "content-type" ? "image/jpeg" : null) },
    arrayBuffer: async () => Uint8Array.from([0xff, 0xd8, 0xff]).buffer,
  };
}

function urlsCalled() {
  return global.fetch.mock.calls.map(([url]) => url);
}

function expectOnlyChatApi() {
  for (const url of urlsCalled()) {
    expect(url.startsWith(API_PREFIX)).toBe(true);
    expect(url).not.toContain("site-externo.com.br");
    expect(url).not.toContain("access-1");
  }
}

beforeEach(() => {
  global.fetch = jest.fn(async (url) => {
    if (url.endsWith("/chat/link-previews")) return jsonResponse(READY);
    if (url.endsWith("/image")) return imageResponse();
    return jsonResponse({ id: "msg-1", body: SITE, linkPreview: READY.preview });
  });
});

afterEach(() => {
  delete global.fetch;
  jest.useRealTimers();
});

describe("cliente do Chat com a prévia (cenário 2.5)", () => {
  it("createLinkPreview manda o endereço ao chat-api, sem buscar o site", async () => {
    const result = await chat.createLinkPreview({ url: SITE });

    expect(result).toEqual(READY);
    expect(urlsCalled()).toEqual([`${API_BASE_URL}/api/v1/chat/link-previews`]);
    const [, init] = global.fetch.mock.calls[0];
    expect(init.method).toBe("POST");
    expect(JSON.parse(init.body)).toEqual({ url: SITE });
    expect(init.headers.Authorization).toBe("Bearer access-1");
  });

  it("sendMessage leva só o linkPreviewId, sem título nem imagem", async () => {
    await chat.sendMessage("conv-1", {
      clientMessageId: "22222222-2222-4222-8222-222222222222",
      body: SITE,
      linkPreviewId: PREVIEW_ID,
    });

    expectOnlyChatApi();
    const [, init] = global.fetch.mock.calls[0];
    expect(JSON.parse(init.body)).toEqual({
      clientMessageId: "22222222-2222-4222-8222-222222222222",
      body: SITE,
      linkPreviewId: PREVIEW_ID,
    });
  });

  it("no Android e no iOS, a imagem vem da rota do chat-api, com o token no cabeçalho", async () => {
    const image = await chat.loadLinkPreviewImage(PREVIEW_ID);

    expect(image.source).toEqual({
      uri: `${API_BASE_URL}/api/v1/chat/link-previews/${PREVIEW_ID}/image`,
      headers: { Authorization: "Bearer access-1" },
    });
    expect(image.cachePolicy).toBe("memory");
    expect(image.source.uri).not.toContain(SITE_IMAGE);
    expect(global.fetch).not.toHaveBeenCalled();
  });

  it("no web, a imagem é buscada no chat-api e mostrada por endereço local, liberado depois", async () => {
    const createObjectURL = jest.fn(() => "blob:local-1");
    const revokeObjectURL = jest.fn();
    const original = { create: URL.createObjectURL, revoke: URL.revokeObjectURL };
    URL.createObjectURL = createObjectURL;
    URL.revokeObjectURL = revokeObjectURL;

    try {
      const image = await webImage.loadLinkPreviewImage(PREVIEW_ID);

      expect(urlsCalled()).toEqual([`${API_BASE_URL}/api/v1/chat/link-previews/${PREVIEW_ID}/image`]);
      expect(global.fetch.mock.calls[0][1].headers.Authorization).toBe("Bearer access-1");
      expect(image).toMatchObject({ source: { uri: "blob:local-1" }, cachePolicy: "memory" });

      image.release();
      image.release();
      expect(revokeObjectURL).toHaveBeenCalledTimes(1);
      expect(revokeObjectURL).toHaveBeenCalledWith("blob:local-1");
    } finally {
      URL.createObjectURL = original.create;
      URL.revokeObjectURL = original.revoke;
    }
  });

  it("no web, a imagem ausente (404) falha, para a prévia aparecer sem ela", async () => {
    global.fetch = jest.fn(async () => ({
      ok: false,
      status: 404,
      headers: { get: () => "application/json" },
      text: async () =>
        JSON.stringify({ success: false, error: { code: "LINK_PREVIEW_NOT_FOUND", message: "x" } }),
    }));

    await expect(webImage.loadLinkPreviewImage(PREVIEW_ID)).rejects.toMatchObject({
      status: 404,
      code: "LINK_PREVIEW_NOT_FOUND",
    });
  });
});

describe("campo de escrever com a prévia (cenário 2.5)", () => {
  it("digitar e enviar um link só chama o chat-api", async () => {
    jest.useFakeTimers();
    let current;
    function Harness({ text }) {
      current = useLinkPreviewDraft(text);
      return null;
    }

    let renderer;
    await act(async () => {
      renderer = create(React.createElement(Harness, { text: `veja ${SITE}` }));
    });
    await act(async () => {
      jest.advanceTimersByTime(LINK_PREVIEW_DEBOUNCE_MS);
    });
    await act(async () => {
      await Promise.resolve();
      await Promise.resolve();
      await Promise.resolve();
    });
    expect(current.status).toBe(LINK_PREVIEW_DRAFT_STATUS.READY);

    let linkPreviewId;
    await act(async () => {
      linkPreviewId = await current.takeForSend(`veja ${SITE}`);
    });
    await chat.sendMessage("conv-1", {
      clientMessageId: "22222222-2222-4222-8222-222222222222",
      body: `veja ${SITE}`,
      linkPreviewId,
    });

    expect(global.fetch).toHaveBeenCalledTimes(2);
    expectOnlyChatApi();
    act(() => renderer.unmount());
  });
});
