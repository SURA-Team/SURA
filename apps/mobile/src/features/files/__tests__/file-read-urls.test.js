// URLs de leitura em lote para as listas (SPEC-001, T084; FR-022; ADR-049).
process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

jest.mock("expo-image", () => ({ Image: "ExpoImage" }));

const React = require("react");
const { act, create } = require("react-test-renderer");
const {
  READ_URLS_BATCH,
  READ_URL_RENEW_MARGIN_MS,
  createFileReadUrls,
} = require("@/features/files/file-read-urls");
const useFileReadUrls = require("@/features/files/useFileReadUrls").default;
const filesService = require("@/services/files/files-service");
const filesMock = require("@/services/files/files-service.mock");
const { FILE_READ_ACCESS_MS } = require("@/services/files/files-service");
const { ROLES } = require("@/services/permissions/roles");

const MINUTE = 60 * 1000;

function answer(ids, validityMs = FILE_READ_ACCESS_MS, prefix = "url") {
  const expiresAt = new Date(Date.now() + validityMs).toISOString();
  return ids.map((fileId) => ({ fileId, url: `${prefix}://${fileId}`, expiresAt }));
}

async function settle() {
  for (let index = 0; index < 4; index += 1) {
    await act(async () => {});
  }
}

describe("createFileReadUrls", () => {
  let request;
  let latest;
  let store;

  function start() {
    store = createFileReadUrls({ request, onChange: (urls) => (latest = urls) });
    return store;
  }

  beforeEach(() => {
    jest.useFakeTimers();
    latest = undefined;
    request = jest.fn(async (ids) => answer(ids));
  });

  afterEach(() => {
    store?.dispose();
    jest.useRealTimers();
  });

  it("faz uma chamada por página, só com os arquivos novos", async () => {
    start().setIds(["a", "b"]);
    await settle();
    expect(request).toHaveBeenCalledTimes(1);
    expect(request).toHaveBeenLastCalledWith(["a", "b"]);
    expect(latest).toEqual({ a: "url://a", b: "url://b" });

    // A página seguinte acrescenta "c" e "d": só eles são pedidos.
    store.setIds(["a", "b", "c", "d", "c"]);
    await settle();
    expect(request).toHaveBeenCalledTimes(2);
    expect(request).toHaveBeenLastCalledWith(["c", "d"]);
    expect(Object.keys(latest)).toEqual(["a", "b", "c", "d"]);
  });

  it("divide em lotes de até 100, o máximo do contrato", async () => {
    const ids = Array.from({ length: READ_URLS_BATCH + 5 }, (_, index) => `f${index}`);
    start().setIds(ids);
    await settle();

    expect(request.mock.calls.map(([batch]) => batch.length)).toEqual([READ_URLS_BATCH, 5]);
  });

  it("pede de novo perto do fim da validade", async () => {
    start().setIds(["a"]);
    await settle();
    request.mockImplementation(async (ids) => answer(ids, FILE_READ_ACCESS_MS, "nova"));

    await act(async () => {
      jest.advanceTimersByTime(FILE_READ_ACCESS_MS - READ_URL_RENEW_MARGIN_MS);
    });
    await settle();

    expect(request).toHaveBeenCalledTimes(2);
    expect(latest).toEqual({ a: "nova://a" });
  });

  it("não guarda a URL além de expiresAt quando a renovação falha", async () => {
    start().setIds(["a"]);
    await settle();
    request.mockRejectedValue(Object.assign(new Error("x"), { code: "NETWORK_ERROR" }));

    await act(async () => {
      jest.advanceTimersByTime(FILE_READ_ACCESS_MS - READ_URL_RENEW_MARGIN_MS);
    });
    await settle();
    expect(latest).toEqual({ a: "url://a" });

    await act(async () => {
      jest.advanceTimersByTime(READ_URL_RENEW_MARGIN_MS);
    });
    await settle();
    expect(latest).toEqual({});
  });

  it("nunca passa dos 15 minutos, mesmo que expiresAt venha maior (ADR-015)", async () => {
    request.mockImplementation(async (ids) => answer(ids, 60 * MINUTE));
    start().setIds(["a"]);
    await settle();
    request.mockRejectedValue(new Error("sem rede"));

    await act(async () => {
      jest.advanceTimersByTime(FILE_READ_ACCESS_MS);
    });
    await settle();

    expect(latest).toEqual({});
  });

  it("não pede de novo o arquivo que o servidor não devolveu, como a foto sem vínculo", async () => {
    request.mockImplementation(async (ids) => answer(ids.filter((id) => id !== "trocada")));
    start().setIds(["a", "trocada"]);
    await settle();
    expect(latest).toEqual({ a: "url://a" });

    store.setIds(["a", "trocada", "b"]);
    await settle();
    expect(request).toHaveBeenLastCalledWith(["b"]);
  });

  it("sem resposta, a lista segue sem URL, e a falha não impede outro pedido", async () => {
    request.mockRejectedValueOnce(new Error("sem rede"));
    start().setIds(["a"]);
    await settle();
    expect(latest).toEqual({});

    store.setIds(["a"]);
    await settle();
    expect(latest).toEqual({ a: "url://a" });
  });

  it("tira da memória o que saiu da lista e tudo ao descartar", async () => {
    start().setIds(["a", "b"]);
    await settle();
    store.setIds(["b"]);
    expect(latest).toEqual({ b: "url://b" });

    store.dispose();
    jest.advanceTimersByTime(FILE_READ_ACCESS_MS);
    expect(request).toHaveBeenCalledTimes(1);
  });
});

describe("useFileReadUrls", () => {
  const CONTEXT = { roles: [ROLES.ADMIN], userId: "user-1" };
  let renderer;
  let result;

  function Probe({ ids }) {
    result = useFileReadUrls(ids, CONTEXT);
    return null;
  }

  afterEach(() => {
    act(() => renderer?.unmount());
    renderer = null;
    jest.restoreAllMocks();
  });

  it("começa vazio, com as iniciais, e traz as URLs sem repetir a chamada a cada renderização", async () => {
    const spy = jest
      .spyOn(filesService, "getFileReadUrls")
      .mockImplementation(async (ids) => answer(ids));
    await act(async () => {
      renderer = create(React.createElement(Probe, { ids: ["a", null, "b"] }));
    });
    // Antes da resposta, nenhuma URL: o Avatar mostra as iniciais (ADR-049).
    await settle();

    expect(result).toEqual({ a: "url://a", b: "url://b" });
    expect(spy).toHaveBeenCalledWith(["a", "b"], CONTEXT);

    // Lista igual num array novo não gera chamada.
    await act(async () => {
      renderer.update(React.createElement(Probe, { ids: ["a", "b"] }));
    });
    await settle();
    expect(spy).toHaveBeenCalledTimes(1);
  });
});

describe("getFileReadUrls no mock (US5-c3, FR-022)", () => {
  beforeEach(() => filesMock.resetFilesMock());

  async function releasedProfilePhoto(ownerId) {
    // No mock, criar pede files.files.create; quem lê depois não tem files.*.
    const owner = { roles: [ROLES.ADMIN], userId: ownerId };
    const created = await filesMock.createFile(
      { name: "minha-foto", contentType: "image/jpeg", sizeBytes: 10, purpose: "profilePhoto" },
      owner,
    );
    await filesMock.sendFileContent({
      uploadUrl: created.uploadUrl,
      uri: "file://foto.jpg",
      sizeBytes: 10,
    });
    await filesMock.completeFileUpload(created.fileId, owner);
    // A verificação simulada termina em 1 ms.
    await new Promise((resolve) => setTimeout(resolve, 5));
    return created.fileId;
  }

  it("entrega a foto de perfil liberada de outra pessoa, sem permissão files.*", async () => {
    const fileId = await releasedProfilePhoto("dona-da-foto");

    const items = await filesMock.getFileReadUrls([fileId], {
      roles: [ROLES.EMPLOYEE],
      userId: "outra-pessoa",
    });

    expect(items).toHaveLength(1);
    expect(items[0].fileId).toBe(fileId);
    const validity = Date.parse(items[0].expiresAt) - Date.now();
    expect(validity).toBeLessThanOrEqual(FILE_READ_ACCESS_MS);
    expect(validity).toBeGreaterThan(FILE_READ_ACCESS_MS - MINUTE);
  });

  it("não entrega sem sessão nem arquivo da biblioteca sem files.files.read", async () => {
    const fileId = await releasedProfilePhoto("dona-da-foto");

    await expect(filesMock.getFileReadUrls([fileId], { roles: [] })).resolves.toEqual([]);
    await expect(
      filesMock.getFileReadUrls(["file-001"], { roles: [ROLES.EMPLOYEE], userId: "outra" }),
    ).resolves.toEqual([]);
  });
});
