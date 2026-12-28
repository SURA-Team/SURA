// SPEC-014: textos do aviso "Continuar de onde parou?" (ARQ 14.01 e USR 14.01;
// DEC-112 q1 e q2).
const { OFFER_BODY } = require("../draft-messages");

const savedAt = new Date(2026, 11, 7, 15, 40).getTime();

describe("envio de arquivo (ARQ 14.01; DEC-112 q1)", () => {
  it("usa o singular com 1 arquivo", () => {
    expect(OFFER_BODY.fileUpload({ fileCount: 1, savedAt })).toBe(
      "Encontramos um envio com 1 arquivo, salvo neste celular em 07/12/2026, às 15:40.",
    );
  });

  it("usa o plural do frame a partir de 2 arquivos", () => {
    expect(OFFER_BODY.fileUpload({ fileCount: 3, savedAt })).toBe(
      "Encontramos um envio com 3 arquivos, salvo neste celular em 07/12/2026, às 15:40.",
    );
  });
});

describe("convite (USR 14.01; DEC-112 q2)", () => {
  it("segue o modelo dos outros cadastros", () => {
    expect(OFFER_BODY.invitation({ label: "ana@exemplo.com", savedAt })).toBe(
      'Encontramos um rascunho do convite para "ana@exemplo.com", salvo neste celular em 07/12/2026, às 15:40.',
    );
  });
});
