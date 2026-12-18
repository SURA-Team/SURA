// Lógica da imagem da prévia (SPEC-032, parte de comportamento da T046, sem o
// desenho; T067 e T069): sem `hasImage`, nada é pedido; a imagem que não vem
// (404) ou que o `Image` não mostra deixa a prévia sem a área da imagem
// (DEC-101 q2); a de uma mensagem que chegou pelo tempo real só é pedida
// depois de interação do colaborador (N10, ADR-043, item 4); e o endereço
// local do web é liberado ao sair da tela.
process.env.EXPO_PUBLIC_USE_MOCKS = "true";
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";

const React = require("react");
const { act, create } = require("react-test-renderer");
const chatService = require("@/services/chat/chat-service");
const { ApiRequestError } = require("@/services/http/errors");
const {
  markUserInteraction,
  resetUserActivity,
} = require("@/services/chat/realtime/user-activity");
const { default: useLinkPreviewImage } = require("@/features/chat/useLinkPreviewImage");

const PREVIEW = Object.freeze({ id: "00000000-0000-4000-8000-000000000001", url: "https://exemplo.com.br", hasImage: true });
const CONTEXT = Object.freeze({ roles: ["employee"], userId: "user-2" });
const hookRef = { current: null };

// O componente de teste guarda o resultado do gancho em `holder.current`.
function createHarness(holder) {
  return function Harness({ linkPreview, deferUntilInteraction }) {
    holder.current = useLinkPreviewImage(linkPreview, { deferUntilInteraction, context: CONTEXT });
    return null;
  };
}

const Harness = createHarness(hookRef);
let renderer;

async function render(linkPreview, { deferUntilInteraction = false } = {}) {
  await act(async () => {
    renderer = create(React.createElement(Harness, { linkPreview, deferUntilInteraction }));
  });
}

let loadImage;
let release;

beforeEach(() => {
  resetUserActivity();
  release = jest.fn();
  loadImage = jest
    .spyOn(chatService, "loadLinkPreviewImage")
    .mockImplementation(async () => ({ source: { uri: "blob:1" }, cachePolicy: "memory", release }));
});

afterEach(() => {
  act(() => renderer?.unmount());
  renderer = null;
  jest.restoreAllMocks();
});

describe("imagem da prévia", () => {
  it("pede a imagem da prévia com hasImage e a entrega com cachePolicy memory", async () => {
    await render(PREVIEW);

    expect(loadImage).toHaveBeenCalledWith(PREVIEW.id, CONTEXT);
    expect(hookRef.current.image).toEqual({ source: { uri: "blob:1" }, cachePolicy: "memory" });
    expect(hookRef.current.failed).toBe(false);
  });

  it("sem hasImage, não pede, e a prévia fica sem a área da imagem (DEC-101 q2)", async () => {
    await render({ ...PREVIEW, hasImage: false });

    expect(loadImage).not.toHaveBeenCalled();
    expect(hookRef.current.image).toBeNull();
  });

  it("sem prévia, não pede", async () => {
    await render(undefined);

    expect(loadImage).not.toHaveBeenCalled();
    expect(hookRef.current).toMatchObject({ image: null, failed: false });
  });

  it("a imagem com 404 deixa a prévia sem a área da imagem (DEC-101 q2)", async () => {
    loadImage.mockRejectedValue(
      new ApiRequestError("x", { status: 404, code: "LINK_PREVIEW_NOT_FOUND" }),
    );
    await render(PREVIEW);

    expect(hookRef.current).toMatchObject({ image: null, failed: true });
  });

  it("o erro do Image, no Android e no iOS, também tira a imagem", async () => {
    await render(PREVIEW);

    await act(async () => hookRef.current.markFailed());

    expect(hookRef.current).toMatchObject({ image: null, failed: true });
  });

  it("libera o endereço local ao sair da tela", async () => {
    await render(PREVIEW);

    act(() => renderer.unmount());
    renderer = null;

    expect(release).toHaveBeenCalledTimes(1);
  });
});

describe("mensagem que chegou pelo tempo real (N10, ADR-043, item 4)", () => {
  it("sem interação recente, espera a próxima para pedir a imagem", async () => {
    await render(PREVIEW, { deferUntilInteraction: true });
    expect(loadImage).not.toHaveBeenCalled();
    expect(hookRef.current.image).toBeNull();

    await act(async () => markUserInteraction());

    expect(loadImage).toHaveBeenCalledTimes(1);
    expect(hookRef.current.image).not.toBeNull();
  });

  it("com interação recente, pede na hora", async () => {
    markUserInteraction();
    await render(PREVIEW, { deferUntilInteraction: true });

    expect(loadImage).toHaveBeenCalledTimes(1);
  });

  it("saindo da tela antes da interação, não pede depois", async () => {
    await render(PREVIEW, { deferUntilInteraction: true });
    act(() => renderer.unmount());
    renderer = null;

    markUserInteraction();

    expect(loadImage).not.toHaveBeenCalled();
  });
});
