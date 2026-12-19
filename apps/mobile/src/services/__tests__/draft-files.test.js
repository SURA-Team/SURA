// Cópia da foto e dos arquivos do rascunho (SPEC-014, D2 e D12; data-model.md,
// Cópia de arquivo).
const mockFiles = new Map();
const mockState = { failCopy: false, uuid: 0 };

function mockJoin(base, segments) {
  const root = typeof base === "string" ? base : base.uri;
  return [root.replace(/\/$/, ""), ...segments].join("/");
}

jest.mock("expo-crypto", () => ({
  randomUUID: () => {
    mockState.uuid += 1;
    return `uuid-${mockState.uuid}`;
  },
}));

jest.mock("expo-file-system", () => {
  class File {
    constructor(base, ...segments) {
      this.uri = segments.length ? mockJoin(base, segments) : base;
    }

    get exists() {
      return mockFiles.has(this.uri);
    }

    async copy(destination) {
      if (mockState.failCopy) throw new Error("ENOSPC: no space left on device");
      if (!mockFiles.has(this.uri)) throw new Error("not found");
      mockFiles.set(destination.uri, mockFiles.get(this.uri));
    }

    delete() {
      mockFiles.delete(this.uri);
    }
  }

  class Directory {
    constructor(base, ...segments) {
      this.uri = mockJoin(base, segments);
    }

    get exists() {
      return [...mockFiles.keys()].some((uri) => uri.startsWith(`${this.uri}/`));
    }

    create() {}

    delete() {
      [...mockFiles.keys()]
        .filter((uri) => uri.startsWith(`${this.uri}/`))
        .forEach((uri) => mockFiles.delete(uri));
    }
  }

  return { File, Directory, Paths: { cache: { uri: "file:///cache" } } };
});

const files = require("../drafts/draft-files");

const photo = {
  uri: "file:///picker/IMG_Ana Souza.JPG",
  fileName: "IMG_Ana Souza.JPG",
  contentType: "image/jpeg",
  sizeBytes: 2048,
};

beforeEach(() => {
  mockFiles.clear();
  mockState.failCopy = false;
  mockState.uuid = 0;
  mockFiles.set(photo.uri, "bytes");
});

describe("draft-files (Android e iOS)", () => {
  it("copia para o cache com nome gerado e guarda o nome original só nos metadados", async () => {
    const attachment = await files.copyAttachment({
      userId: "u-1",
      formType: "property",
      field: "photo",
      selectedFile: photo,
    });

    expect(attachment).toEqual({
      field: "photo",
      localUri: "file:///cache/sura-drafts/u-1/property/uuid-1.jpg",
      fileName: "IMG_Ana Souza.JPG",
      contentType: "image/jpeg",
      sizeBytes: 2048,
    });
    expect(attachment.localUri).not.toContain("Ana");
    expect(files.attachmentExists(attachment)).toBe(true);
  });

  it("confere se a cópia ainda existe", async () => {
    const attachment = await files.copyAttachment({
      userId: "u-1",
      formType: "property",
      field: "photo",
      selectedFile: photo,
    });
    mockFiles.delete(attachment.localUri);

    expect(files.attachmentExists(attachment)).toBe(false);
    expect(files.attachmentExists({ ...attachment, localUri: null })).toBe(false);
  });

  it("a falha da cópia vira erro próprio, sem o conteúdo do arquivo", async () => {
    mockState.failCopy = true;

    const result = files.copyAttachment({
      userId: "u-1",
      formType: "property",
      field: "photo",
      selectedFile: photo,
    });

    await expect(result).rejects.toBeInstanceOf(files.DraftFileCopyError);
    await expect(result).rejects.toMatchObject({ code: "DRAFT_FILE_COPY_FAILED" });
    await expect(result).rejects.not.toHaveProperty("message", expect.stringContaining("ENOSPC"));
  });

  it("com keepFileCopies em false, não copia e devolve localUri nulo (D12)", async () => {
    const attachment = await files.copyAttachment(
      { userId: "u-1", formType: "property", field: "photo", selectedFile: photo },
      { keepFileCopies: false },
    );

    expect(attachment.localUri).toBeNull();
    expect(attachment.fileName).toBe("IMG_Ana Souza.JPG");
    expect(mockFiles.size).toBe(1);
  });

  it("apaga a pasta do tipo e a do usuário", async () => {
    const copy = (userId, formType) =>
      files.copyAttachment({ userId, formType, field: "f", selectedFile: photo });
    const property = await copy("u-1", "property");
    const upload = await copy("u-1", "fileUpload");
    const other = await copy("u-2", "property");

    await files.deleteDraftFiles("u-1", "property");
    expect(files.attachmentExists(property)).toBe(false);
    expect(files.attachmentExists(upload)).toBe(true);

    await files.deleteAllDraftFiles("u-1");
    expect(files.attachmentExists(upload)).toBe(false);
    expect(files.attachmentExists(other)).toBe(true);

    await files.deleteAllDraftFiles();
    expect(files.attachmentExists(other)).toBe(false);
    expect(mockFiles.has(photo.uri)).toBe(true);
  });

  it("apaga a cópia de um anexo", async () => {
    const attachment = await files.copyAttachment({
      userId: "u-1",
      formType: "property",
      field: "photo",
      selectedFile: photo,
    });

    files.deleteAttachmentFile(attachment);

    expect(files.attachmentExists(attachment)).toBe(false);
  });
});
