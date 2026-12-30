// Só o envio de foto mais recente vale, mesmo entre instâncias da etapa de foto
// (TASK-ORG-012).
const {
  cancelPhotoUploads,
  isLatestPhotoUpload,
  lastUploadedPhoto,
  propertyPhotoUploadRequest,
  startPhotoUpload,
} = require("../photo-upload-sequence");

describe("sequência dos envios de foto", () => {
  it("o envio mais recente vale", () => {
    const upload = startPhotoUpload();

    expect(isLatestPhotoUpload(upload)).toBe(true);
  });

  it("um envio novo invalida o anterior, mesmo vindo de outra instância da etapa", () => {
    // Instância anterior da etapa, desmontada ao trocar de etapa.
    const fromPreviousStep = startPhotoUpload();
    // A etapa remonta, e a pessoa escolhe outra foto.
    const fromCurrentStep = startPhotoUpload();

    expect(isLatestPhotoUpload(fromPreviousStep)).toBe(false);
    expect(isLatestPhotoUpload(fromCurrentStep)).toBe(true);
  });

  it("remover a foto descarta o envio em andamento", () => {
    const upload = startPhotoUpload();

    cancelPhotoUploads();

    expect(isLatestPhotoUpload(upload)).toBe(false);
  });
});

describe("última foto já enviada (AJUSTE-036)", () => {
  const sent = { fileId: "file-1", uri: "file:///a.jpg" };

  it("é a do formulário, quando ela já tem `fileId`", () => {
    expect(lastUploadedPhoto(sent)).toBe(sent);
  });

  it("com um envio em andamento, é a que o rascunho guardou", () => {
    expect(lastUploadedPhoto({ fileId: null, uri: "file:///b.jpg", previous: sent })).toBe(sent);
  });

  it("nunca é um rascunho sem `fileId`", () => {
    expect(lastUploadedPhoto({ fileId: null, uri: "file:///b.jpg", previous: null })).toBeNull();
    expect(lastUploadedPhoto(null)).toBeNull();
  });
});

describe("pedido de envio da foto da propriedade (SPEC-001, D1)", () => {
  it("envia com a finalidade propertyPhoto", () => {
    expect(
      propertyPhotoUploadRequest({
        uri: "file:///fachada.jpg",
        fileName: "fachada.jpg",
        mimeType: "image/jpeg",
        fileSize: 2048,
      }),
    ).toEqual({
      uri: "file:///fachada.jpg",
      name: "fachada.jpg",
      contentType: "image/jpeg",
      sizeBytes: 2048,
      purpose: "propertyPhoto",
    });
  });

  it("sem nome informado pela galeria, o nome fica ausente", () => {
    expect(propertyPhotoUploadRequest({ uri: "file:///x", fileName: null }).name).toBeUndefined();
  });
});
