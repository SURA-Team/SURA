process.env.EXPO_PUBLIC_MOCK_LATENCY_MS = "0";
process.env.EXPO_PUBLIC_USE_MOCKS = "true";

// Arquivos locais do aparelho, lidos pelo `expo-file-system` (TASK-ARQ-007).
const mockLocalFiles = new Map();
jest.mock("expo-file-system", () => ({
  File: class {
    constructor(uri) {
      this.entry = mockLocalFiles.get(uri);
      this.exists = Boolean(this.entry);
      this.type = this.entry?.type ?? "";
    }

    async bytes() {
      return this.entry.bytes;
    }
  },
}));

const {
  FILE_STATUS,
  getFile,
  getFilePreviewUrl,
  searchFiles,
  sendFile,
} = require("../files/files-service");
const { resetFilesMock } = require("../files/files-service.mock");
const {
  FILES_PAGE_SIZE,
  MOCK_FILE_IDS,
  MOCK_FILE_UPLOADERS,
} = require("../mocks/fixtures/files-fixtures");
const { ROLES } = require("../permissions/roles");

const ADMIN = { roles: [ROLES.ADMIN], userId: MOCK_FILE_UPLOADERS[0].id };
const MANAGER = { roles: [ROLES.MANAGER] };
const EMPLOYEE = { roles: [ROLES.EMPLOYEE] };

const PHOTO = {
  uri: "file://fachada.jpg",
  name: "Fachada nova.jpg",
  contentType: "image/jpeg",
  sizeBytes: 2_400_000,
};

beforeEach(() => {
  resetFilesMock();
  mockLocalFiles.clear();
});

afterEach(() => {
  jest.useRealTimers();
});

describe("searchFiles (TASK-ARQ-005, FEAT-ARQ-007)", () => {
  it("pagina do envio mais recente para o mais antigo", async () => {
    const { items, pagination } = await searchFiles({}, ADMIN);

    expect(items).toHaveLength(FILES_PAGE_SIZE);
    expect(pagination.page).toBe(1);
    const dates = items.map((file) => Date.parse(file.uploadedAt));
    expect([...dates].sort((a, b) => b - a)).toEqual(dates);
  });

  it("nunca devolve removidos, em verificação nem campos internos do mock", async () => {
    const { pagination } = await searchFiles({}, ADMIN);
    const { items } = await searchFiles({ pageSize: pagination.totalItems }, ADMIN);

    expect(items.every((file) => file.status === FILE_STATUS.RELEASED)).toBe(true);
    expect(items.map((file) => file.id)).not.toContain(MOCK_FILE_IDS.REMOVED);
    expect(items.map((file) => file.id)).not.toContain(MOCK_FILE_IDS.QUARANTINED);
    expect(items[0]).not.toHaveProperty("previewKey");
  });

  it("busca pelo nome sem diferenciar maiúsculas nem acentos", async () => {
    const { items } = await searchFiles({ search: "RECEPCAO" }, ADMIN);

    expect(items.map((file) => file.name)).toEqual(["Recepção principal"]);
  });

  it("cada filtro restringe o resultado", async () => {
    const byType = await searchFiles({ contentType: "image/png", pageSize: 100 }, ADMIN);
    const byUploader = await searchFiles(
      { uploadedById: MOCK_FILE_UPLOADERS[1].id, pageSize: 100 },
      ADMIN,
    );
    const all = await searchFiles({ pageSize: 100 }, ADMIN);

    expect(byType.items.every((file) => file.contentType === "image/png")).toBe(true);
    expect(byUploader.items.every((file) => file.uploadedById === MOCK_FILE_UPLOADERS[1].id)).toBe(true);
    expect(byType.items.length).toBeLessThan(all.items.length);
    expect(byUploader.items.length).toBeLessThan(all.items.length);
  });

  it("filtra pelo período de envio, com o fim exclusivo", async () => {
    const { items: all } = await searchFiles({ pageSize: 100 }, ADMIN);
    const newest = all[0];

    const { items } = await searchFiles(
      { uploadedFrom: newest.uploadedAt, uploadedTo: new Date(Date.parse(newest.uploadedAt) + 1).toISOString() },
      ADMIN,
    );

    expect(items.map((file) => file.id)).toEqual([newest.id]);
  });

  it("recusa início igual ou posterior ao fim", async () => {
    const instant = new Date().toISOString();

    await expect(
      searchFiles({ uploadedFrom: instant, uploadedTo: instant }, ADMIN),
    ).rejects.toMatchObject({ status: 400, code: "VALIDATION_ERROR" });
  });

  it("recusa quem não tem files.files.read", async () => {
    await expect(searchFiles({}, EMPLOYEE)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
      details: { requiredPermission: "files.files.read" },
    });
  });

  it("simula a falha de carregamento", async () => {
    await expect(searchFiles({ search: "falha" }, ADMIN)).rejects.toMatchObject({
      status: 503,
    });
  });
});

// Com latência zero, a verificação simulada termina 1 ms depois do envio. O
// relógio fica parado para cada teste decidir quando ela termina.
function finishVerification() {
  jest.setSystemTime(Date.now() + 1);
}

describe("sendFile (FEAT-ARQ-001, ADR-015 e ADR-023)", () => {
  beforeEach(() => {
    jest.useFakeTimers({ now: Date.now() });
  });

  it("cria o registro em verificação e o libera depois da verificação", async () => {
    const { fileId, status } = await sendFile(PHOTO, ADMIN);

    expect(status).toBe(FILE_STATUS.QUARANTINED);
    await expect(getFilePreviewUrl(fileId, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "FILE_IN_QUARANTINE",
    });

    finishVerification();
    await expect(getFile(fileId, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.RELEASED,
      name: PHOTO.name,
      uploadedById: ADMIN.userId,
    });
    await expect(getFilePreviewUrl(fileId, ADMIN)).resolves.toMatchObject({
      url: PHOTO.uri,
    });
  });

  it("um arquivo liberado passa a aparecer na busca", async () => {
    const { fileId } = await sendFile(PHOTO, ADMIN);
    finishVerification();

    const { items } = await searchFiles({ search: "Fachada nova" }, ADMIN);
    expect(items.map((file) => file.id)).toContain(fileId);
  });

  it("remove o arquivo reprovado na verificação", async () => {
    const { fileId } = await sendFile({ ...PHOTO, name: "Foto recusada.jpg" }, ADMIN);
    finishVerification();

    await expect(getFile(fileId, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.REMOVED,
    });
    await expect(getFilePreviewUrl(fileId, ADMIN)).rejects.toMatchObject({
      code: "FILE_NOT_FOUND",
    });
  });

  it("recusa tipo não aceito e imagem acima de 10 MB", async () => {
    await expect(
      sendFile({ ...PHOTO, contentType: "application/zip" }, ADMIN),
    ).rejects.toMatchObject({ code: "VALIDATION_ERROR", details: { field: "contentType" } });
    await expect(
      sendFile({ ...PHOTO, sizeBytes: 10 * 1024 * 1024 + 1 }, ADMIN),
    ).rejects.toMatchObject({ code: "VALIDATION_ERROR", details: { field: "sizeBytes" } });
  });

  it("recusa quem não tem files.files.create", async () => {
    await expect(sendFile(PHOTO, MANAGER)).rejects.toMatchObject({
      status: 403,
      code: "FORBIDDEN",
    });
  });

  it("simula a falha do envio do conteúdo", async () => {
    await expect(
      sendFile({ ...PHOTO, name: "falha-envio.jpg" }, ADMIN),
    ).rejects.toMatchObject({ code: "NETWORK_ERROR" });
  });

  it("repete o envio do conteúdo sobre o mesmo registro enquanto a URL vale", async () => {
    const failing = { ...PHOTO, name: "falha-envio.jpg" };
    const first = await sendFile(failing, ADMIN).catch((error) => error);
    expect(first.pendingUpload.fileId).toBeTruthy();

    const second = await sendFile(failing, ADMIN, {
      pendingUpload: first.pendingUpload,
    }).catch((error) => error);
    expect(second.pendingUpload.fileId).toBe(first.pendingUpload.fileId);
  });

  it("cria outro registro quando o anterior não existe mais", async () => {
    const { fileId } = await sendFile(PHOTO, ADMIN, {
      pendingUpload: {
        fileId: "file-antigo",
        status: FILE_STATUS.QUARANTINED,
        uploadUrl: "mock-upload://files/file-antigo",
        uploadUrlExpiresAt: new Date(Date.now() + 10 * 60 * 1000).toISOString(),
      },
    });

    expect(fileId).not.toBe("file-antigo");
  });

  it("pede outra URL para o mesmo registro quando a anterior está para vencer", async () => {
    // SPEC-001, pesquisa R2 (T065): confirma antes; sem conteúdo, renova a URL.
    const failing = { ...PHOTO, name: "falha-envio.jpg" };
    const first = await sendFile(failing, ADMIN).catch((error) => error);
    const expiring = {
      ...first.pendingUpload,
      uploadUrlExpiresAt: new Date(Date.now() + 30 * 1000).toISOString(),
    };

    const second = await sendFile(failing, ADMIN, { pendingUpload: expiring }).catch(
      (error) => error,
    );

    expect(second.pendingUpload.fileId).toBe(first.pendingUpload.fileId);
    expect(Date.parse(second.pendingUpload.uploadUrlExpiresAt)).toBeGreaterThan(
      Date.parse(expiring.uploadUrlExpiresAt),
    );
  });

  it("lê o tamanho do próprio arquivo quando o seletor não o informa", async () => {
    mockLocalFiles.set(PHOTO.uri, { bytes: new Uint8Array(2048), type: "image/jpeg" });

    const { fileId } = await sendFile({ ...PHOTO, sizeBytes: null }, ADMIN);
    await expect(getFile(fileId, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.QUARANTINED,
    });
  });

  it("sem tamanho legível, falha antes de criar o registro", async () => {
    await expect(
      sendFile({ ...PHOTO, sizeBytes: undefined }, ADMIN),
    ).rejects.toMatchObject({ code: "FILE_READ_FAILED" });
  });

  it("foto de perfil nunca aparece na busca", async () => {
    const { fileId } = await sendFile({ ...PHOTO, purpose: "profilePhoto" }, ADMIN);
    finishVerification();
    await expect(getFile(fileId, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.RELEASED,
    });

    const { items } = await searchFiles({ search: "Fachada nova" }, ADMIN);
    expect(items).toHaveLength(0);
  });
});

describe("getFilePreviewUrl (FEAT-ARQ-002)", () => {
  it("emite acesso de leitura válido por 15 minutos", async () => {
    jest.useFakeTimers({ now: Date.parse("2026-10-06T13:00:00Z") });
    const { url, expiresAt } = await getFilePreviewUrl("file-001", ADMIN);

    expect(typeof url).toBe("string");
    expect(expiresAt).toBe("2026-10-06T13:15:00.000Z");
  });

  it("responde 404 para arquivo inexistente ou removido", async () => {
    await expect(getFilePreviewUrl("nao-existe", ADMIN)).rejects.toMatchObject({
      status: 404,
      code: "FILE_NOT_FOUND",
    });
    await expect(getFilePreviewUrl(MOCK_FILE_IDS.REMOVED, ADMIN)).rejects.toMatchObject({
      code: "FILE_NOT_FOUND",
    });
  });

  it("o detalhe responde em qualquer situação", async () => {
    await expect(getFile(MOCK_FILE_IDS.QUARANTINED, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.QUARANTINED,
    });
    await expect(getFile(MOCK_FILE_IDS.REMOVED, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.REMOVED,
    });
  });
});

// SPEC-001 (T022): o mock de cliente responde como o contrato novo (ADR-021).
describe("mock de Arquivos da SPEC-001", () => {
  const {
    completeFileUpload,
    getFileReadUrls,
    getFileUploadPolicy,
    getFileUploaderOptions,
    renewFileUploadUrl,
    resetUploadPolicyCache,
  } = require("../files/files-service");
  // O `createFile` sozinho não sai pela fachada: as telas usam `sendFile`.
  const { MOCK_UPLOAD_POLICY, createFile } = require("../files/files-service.mock");
  const PDF = {
    uri: "file://relatorio.pdf",
    name: "Relatório.pdf",
    contentType: "application/pdf",
    sizeBytes: 20 * 1024 * 1024,
  };

  beforeEach(() => {
    jest.useFakeTimers({ now: Date.now() });
    resetUploadPolicyCache();
  });

  it("a política do ambiente local aceita documento na biblioteca e áudio só no Chat", async () => {
    const policy = await getFileUploadPolicy(ADMIN);
    const types = (purpose) =>
      policy.purposes.find((item) => item.purpose === purpose).types.map((t) => t.contentType);

    expect(policy).toBe(MOCK_UPLOAD_POLICY);
    expect(types("general")).toContain("application/pdf");
    expect(types("general")).not.toContain("audio/mp4");
    expect(types("propertyPhoto")).toEqual(["image/jpeg", "image/png", "image/webp", "image/heic"]);
    expect(types("chatAttachment")).toContain("audio/mp4");
  });

  it("envia um documento de 20 MB com o andamento em passos e o confirma", async () => {
    const progress = [];

    const { fileId, status } = await sendFile(PDF, ADMIN, {
      onProgress: (value) => progress.push(value),
    });

    expect(status).toBe(FILE_STATUS.QUARANTINED);
    expect(progress.map((value) => value.sentBytes)).toEqual([
      PDF.sizeBytes / 4,
      PDF.sizeBytes / 2,
      (PDF.sizeBytes * 3) / 4,
      PDF.sizeBytes,
    ]);
    finishVerification();
    await expect(getFile(fileId, ADMIN)).resolves.toMatchObject({ status: FILE_STATUS.RELEASED });
  });

  it("a falha simulada cai no meio do envio, depois de metade dos bytes", async () => {
    const progress = [];

    const error = await sendFile({ ...PDF, name: "falha-envio.pdf" }, ADMIN, {
      onProgress: (value) => progress.push(value.sentBytes),
    }).catch((caught) => caught);

    expect(error).toMatchObject({ code: "NETWORK_ERROR" });
    expect(progress).toEqual([PDF.sizeBytes / 4, PDF.sizeBytes / 2]);
    expect(error.pendingUpload.fileId).toBeTruthy();
  });

  it("sem confirmação, o arquivo não é verificado nem liberado", async () => {
    const created = await createFile(
      { name: "Sem confirmar.jpg", contentType: "image/jpeg", sizeBytes: 10 },
      ADMIN,
    );
    finishVerification();

    await expect(getFile(created.fileId, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.QUARANTINED,
    });
    await expect(completeFileUpload(created.fileId, ADMIN)).rejects.toMatchObject({
      status: 409,
      code: "FILE_CONTENT_NOT_RECEIVED",
    });
  });

  it("documento acima de 25 MB, nome ausente na biblioteca e finalidade errada são recusados", async () => {
    await expect(
      sendFile({ ...PDF, sizeBytes: 25 * 1024 * 1024 + 1 }, ADMIN),
    ).rejects.toMatchObject({ details: { field: "sizeBytes" } });
    await expect(sendFile({ ...PDF, name: undefined }, ADMIN)).rejects.toMatchObject({
      details: { field: "name" },
    });
    await expect(sendFile({ ...PDF, purpose: "propertyPhoto" }, ADMIN)).rejects.toMatchObject({
      details: { field: "contentType" },
    });
  });

  it("foto da propriedade vai sem nome e fica fora da busca", async () => {
    const { fileId } = await sendFile(
      { ...PHOTO, name: undefined, purpose: "propertyPhoto" },
      ADMIN,
    );
    finishVerification();

    const { items } = await searchFiles({ pageSize: 100 }, ADMIN);
    expect(items.map((file) => file.id)).not.toContain(fileId);
  });

  it("anexo do Chat exige a permissão própria", async () => {
    // SPEC-029: no mock, só o administrador a tem (ADR-054, item 4); o gerente
    // não envia em Arquivos e também não anexa no Chat.
    await expect(sendFile({ ...PHOTO, purpose: "chatAttachment" }, MANAGER)).rejects.toMatchObject({
      status: 403,
      details: { requiredPermission: "files.chatAttachments.create" },
    });
    await expect(sendFile({ ...PHOTO, purpose: "chatAttachment" }, ADMIN)).resolves.toMatchObject({
      fileId: expect.any(String),
    });
  });

  it("renova a URL do mesmo registro enquanto aguarda o conteúdo", async () => {
    const created = await createFile(
      { name: "Renovar.jpg", contentType: "image/jpeg", sizeBytes: 10 },
      ADMIN,
    );

    await expect(renewFileUploadUrl(created.fileId, ADMIN)).resolves.toMatchObject({
      fileId: created.fileId,
      uploadUrl: created.uploadUrl,
    });
  });

  it("lista quem enviou e entrega URLs em lote só dos liberados", async () => {
    const { fileId } = await sendFile(PHOTO, ADMIN);
    const pending = await createFile(
      { name: "Pendente.jpg", contentType: "image/jpeg", sizeBytes: 10 },
      ADMIN,
    );
    finishVerification();

    const uploaders = await getFileUploaderOptions({}, ADMIN);
    expect(uploaders.items).toContainEqual({ id: ADMIN.userId, name: MOCK_FILE_UPLOADERS[0].name });

    const urls = await getFileReadUrls([fileId, pending.fileId, fileId], ADMIN);
    expect(urls.map((item) => item.fileId)).toEqual([fileId]);
  });

  it("sem resposta da política, o envio aceita só imagens", async () => {
    const mock = require("../files/files-service.mock");
    const spy = jest.spyOn(mock, "getFileUploadPolicy").mockRejectedValueOnce(new Error("rede"));

    const policy = await getFileUploadPolicy(ADMIN);

    expect(policy.purposes.find((item) => item.purpose === "general").types).toHaveLength(4);
    spy.mockRestore();
  });
});


// Revisão de código da SPEC-001: nova tentativa sem registro duplicado, cancelamento
// entre as etapas e envio sem confirmação (plano, M8).
describe("nova tentativa e cancelamento do envio (SPEC-001)", () => {
  const filesMock = require("../files/files-service.mock");
  const { getFileUploadPolicy, IMAGES_ONLY_POLICY, resetUploadPolicyCache } = require(
    "../files/files-service",
  );

  beforeEach(() => {
    jest.useFakeTimers({ now: Date.now() });
    resetFilesMock();
    resetUploadPolicyCache();
  });

  afterEach(() => {
    jest.restoreAllMocks();
    jest.useRealTimers();
  });

  it("confirmação que falha sem código (504 do gateway) mantém o registro", async () => {
    jest
      .spyOn(filesMock, "completeFileUpload")
      .mockRejectedValueOnce(Object.assign(new Error("gateway"), { status: 504 }));
    const sendContent = jest.spyOn(filesMock, "sendFileContent");
    const createFile = jest.spyOn(filesMock, "createFile");

    const first = await sendFile(PHOTO, ADMIN).catch((error) => error);
    expect(first.pendingUpload).toMatchObject({ contentSent: true });

    const { fileId } = await sendFile(PHOTO, ADMIN, { pendingUpload: first.pendingUpload });

    // A nova tentativa só confirma: o conteúdo já tinha chegado.
    expect(fileId).toBe(first.pendingUpload.fileId);
    expect(createFile).toHaveBeenCalledTimes(1);
    expect(sendContent).toHaveBeenCalledTimes(1);
  });

  it("nova tentativa confirma antes de reenviar e não cria outro registro", async () => {
    const failing = { ...PHOTO, name: "falha-envio.jpg" };
    const first = await sendFile(failing, ADMIN).catch((error) => error);
    const createFile = jest.spyOn(filesMock, "createFile");
    const complete = jest.spyOn(filesMock, "completeFileUpload");

    await sendFile(failing, ADMIN, { pendingUpload: first.pendingUpload }).catch(() => {});

    expect(complete).toHaveBeenCalledWith(first.pendingUpload.fileId, ADMIN);
    expect(createFile).not.toHaveBeenCalled();
  });

  it("cancelado antes do envio não cria o registro nem envia o conteúdo", async () => {
    const controller = new AbortController();
    controller.abort();
    const createFile = jest.spyOn(filesMock, "createFile");

    await expect(sendFile(PHOTO, ADMIN, { signal: controller.signal })).rejects.toMatchObject({
      code: "UPLOAD_CANCELED",
    });
    expect(createFile).not.toHaveBeenCalled();
  });

  it("cancelado durante o createFile não envia o conteúdo nem confirma", async () => {
    const controller = new AbortController();
    const realCreate = filesMock.createFile;
    jest.spyOn(filesMock, "createFile").mockImplementation(async (...args) => {
      const created = await realCreate(...args);
      controller.abort();
      return created;
    });
    const sendContent = jest.spyOn(filesMock, "sendFileContent");
    const complete = jest.spyOn(filesMock, "completeFileUpload");

    const error = await sendFile(PHOTO, ADMIN, { signal: controller.signal }).catch(
      (caught) => caught,
    );

    expect(error.code).toBe("UPLOAD_CANCELED");
    expect(error.pendingUpload.fileId).toBeTruthy();
    expect(sendContent).not.toHaveBeenCalled();
    expect(complete).not.toHaveBeenCalled();
  });

  it("conteúdo enviado sem confirmação é verificado pela rotina de contingência", async () => {
    const created = await filesMock.createFile(
      { name: "Sem confirmar.jpg", contentType: "image/jpeg", sizeBytes: 10 },
      ADMIN,
    );
    await filesMock.sendFileContent({ uploadUrl: created.uploadUrl, uri: PHOTO.uri, sizeBytes: 10 });

    jest.setSystemTime(Date.now() + 10);

    await expect(getFile(created.fileId, ADMIN)).resolves.toMatchObject({
      status: FILE_STATUS.RELEASED,
    });
  });

  it("a reserva só de imagens não fica guardada na sessão", async () => {
    jest.spyOn(filesMock, "getFileUploadPolicy").mockResolvedValueOnce(IMAGES_ONLY_POLICY);

    await expect(getFileUploadPolicy(ADMIN)).resolves.toBe(IMAGES_ONLY_POLICY);
    await expect(getFileUploadPolicy(ADMIN)).resolves.toBe(filesMock.MOCK_UPLOAD_POLICY);
  });
});
