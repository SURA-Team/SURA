// Na web, o rascunho não guarda cópia de arquivo (SPEC-014, D3; DEC-103 q6).
const webFiles = require("../drafts/draft-files.web");

const photo = {
  uri: "blob:http://localhost/123",
  fileName: "IMG_Ana Souza.JPG",
  contentType: "image/jpeg",
  sizeBytes: 2048,
};

describe("draft-files (web)", () => {
  it("não copia, devolve os metadados com localUri nulo e responde que a cópia não existe (D3)", async () => {
    const attachment = await webFiles.copyAttachment({
      userId: "u-1",
      formType: "property",
      field: "photo",
      selectedFile: photo,
    });

    expect(attachment).toEqual({
      field: "photo",
      localUri: null,
      fileName: "IMG_Ana Souza.JPG",
      contentType: "image/jpeg",
      sizeBytes: 2048,
    });
    expect(webFiles.attachmentExists(attachment)).toBe(false);
  });
});
