const {
  CONTENT_TYPE_CHIP_OPTIONS,
  DATE_RANGE_ERROR,
  DEFAULT_FILE_SORT,
  EMPTY_FILE_FILTERS,
  FILE_LIST_PAGE_SIZE,
  INVALID_DATE_ERROR,
  contentTypeChipKey,
  contentTypeFromChipKey,
  describeAppliedFilters,
  describeSort,
  findDateRangeErrors,
  formatClearFiltersLabel,
  formatFileListTotal,
  formatLoadMoreLabel,
  formatLoadedSummary,
  formatPreviewLabel,
  formatSortFieldLabel,
  hasMoreFiles,
  isListNarrowed,
  maskDate,
  mergeFilePages,
  parseDisplayDate,
  removeAppliedFilter,
  toSearchParams,
  toggleSortField,
  toggleSortOrder,
} = require("../file-list-model");
const {
  acceptedContentTypes,
  acceptedFormatGroups,
  defaultUploadName,
  describeVerification,
  toSelectedDocument,
  uploadTotals,
} = require("../file-upload-model");
const texts = require("../file-upload-texts");
const {
  PREVIEW_STATE,
  msUntilAccessExpires,
  previewStateForError,
  previewKindFor,
  previewStateForFile,
} = require("../file-preview-model");
const { formatFileSize, formatFileDate } = require("../file-presentation");

describe("filtros da busca de arquivos (TASK-ARQ-005, FEAT-ARQ-007)", () => {
  it("aplica a máscara dd/mm/aaaa", () => {
    expect(maskDate("01092024")).toBe("01/09/2024");
    expect(maskDate("01/0")).toBe("01/0");
    expect(maskDate("abc")).toBe("");
  });

  it("recusa datas inexistentes", () => {
    expect(parseDisplayDate("31/02/2024")).toBeNull();
    expect(parseDisplayDate("1/2/2024")).toBeNull();
    expect(parseDisplayDate("29/02/2024")).toEqual(new Date(2024, 1, 29));
  });

  it("envia o período com o dia final incluído", () => {
    const { params } = toSearchParams({
      ...EMPTY_FILE_FILTERS,
      contentType: "image/png",
      uploadedFrom: "01/09/2024",
      uploadedTo: "30/09/2024",
    });

    expect(params).toEqual({
      contentType: "image/png",
      uploadedById: undefined,
      uploadedFrom: new Date(2024, 8, 1).toISOString(),
      uploadedTo: new Date(2024, 9, 1).toISOString(),
    });
  });

  it("recusa data inicial maior que a final (ARQ 01.9)", () => {
    expect(
      toSearchParams({ ...EMPTY_FILE_FILTERS, uploadedFrom: "30/09/2024", uploadedTo: "01/09/2024" }),
    ).toEqual({ errors: { uploadedFrom: DATE_RANGE_ERROR } });
    expect(
      toSearchParams({ ...EMPTY_FILE_FILTERS, uploadedTo: "31/13/2024" }),
    ).toEqual({ errors: { uploadedTo: INVALID_DATE_ERROR } });
  });

  it("monta e remove os chips dos filtros aplicados (ARQ 01.8)", () => {
    const applied = {
      ...EMPTY_FILE_FILTERS,
      uploadedById: "u1",
      uploadedFrom: "01/09/2024",
      uploadedTo: "30/09/2024",
    };

    expect(describeAppliedFilters(applied, [{ value: "u1", label: "Marina Souza" }])).toEqual([
      { key: "date", label: "Data de envio: 01/09/2024 – 30/09/2024" },
      { key: "uploadedById", label: "Enviado por Marina Souza" },
    ]);
    expect(removeAppliedFilter(applied, "date")).toEqual({
      ...EMPTY_FILE_FILTERS,
      uploadedById: "u1",
    });
  });

  it("sabe quando a busca ou um filtro restringem a lista", () => {
    expect(isListNarrowed("", EMPTY_FILE_FILTERS)).toBe(false);
    expect(isListNarrowed("  ", EMPTY_FILE_FILTERS)).toBe(false);
    expect(isListNarrowed("contrato", EMPTY_FILE_FILTERS)).toBe(true);
    expect(isListNarrowed("", { ...EMPTY_FILE_FILTERS, contentType: "image/png" })).toBe(true);
  });
});

describe("carga, ordem e contagens da lista de arquivos (TASK-ARQ-008)", () => {
  it("abre em \"Data\" dos mais recentes, troca o critério e inverte a seta", () => {
    expect(DEFAULT_FILE_SORT).toEqual({ sortBy: "uploadedAt", sortOrder: "desc" });
    expect(formatSortFieldLabel(DEFAULT_FILE_SORT)).toBe("Data");
    expect(describeSort(DEFAULT_FILE_SORT)).toBe("Data, mais recentes primeiro");

    const byName = toggleSortField(DEFAULT_FILE_SORT);
    expect(byName).toEqual({ sortBy: "name", sortOrder: "asc" });
    expect(describeSort(byName)).toBe("Nome, de A a Z");
    expect(toggleSortOrder(byName)).toEqual({ sortBy: "name", sortOrder: "desc" });
    expect(toggleSortField(byName)).toEqual(DEFAULT_FILE_SORT);
    expect(describeSort(toggleSortOrder(DEFAULT_FILE_SORT))).toBe("Data, mais antigos primeiro");
  });

  it("monta o total, a contagem acumulada e o \"Mostrar mais\" com 10 por vez", () => {
    expect(FILE_LIST_PAGE_SIZE).toBe(10);
    expect(formatFileListTotal(48)).toBe("48 arquivos");
    expect(formatFileListTotal(1)).toBe("1 arquivo");
    expect(formatLoadedSummary(10, 48)).toBe("Mostrando 10 de 48 arquivos");
    expect(formatLoadMoreLabel(1, 48)).toBe("Mostrar mais 10");
    expect(formatLoadMoreLabel(4, 48)).toBe("Mostrar mais 8");
    expect(hasMoreFiles(4, 5)).toBe(true);
    expect(hasMoreFiles(5, 5)).toBe(false);
  });

  it("junta as páginas sem repetir arquivos", () => {
    expect(mergeFilePages([{ id: "a" }, { id: "b" }], [{ id: "b" }, { id: "c" }])).toEqual([
      { id: "a" },
      { id: "b" },
      { id: "c" },
    ]);
  });

  it("descreve o botão do painel e o limpar com a contagem de filtros", () => {
    expect(formatPreviewLabel(48)).toBe("Ver 48 arquivos");
    expect(formatPreviewLabel(1)).toBe("Ver 1 arquivo");
    expect(formatPreviewLabel(0)).toBe("Ver 0 arquivos");
    expect(formatPreviewLabel(null)).toBe("Ver arquivos");

    expect(formatClearFiltersLabel(EMPTY_FILE_FILTERS)).toBe("Limpar");
    // As duas datas contam como um filtro só (ARQ 01.9).
    expect(
      formatClearFiltersLabel({
        ...EMPTY_FILE_FILTERS,
        uploadedFrom: "30/09/2026",
        uploadedTo: "01/09/2026",
      }),
    ).toBe("Limpar (1)");
    expect(
      formatClearFiltersLabel({
        contentType: "image/png",
        uploadedById: "u1",
        uploadedFrom: "01/09/2026",
        uploadedTo: "",
      }),
    ).toBe("Limpar (3)");
  });

  it("aponta o período inválido só com as duas datas completas (ARQ 01.9)", () => {
    expect(
      findDateRangeErrors({ ...EMPTY_FILE_FILTERS, uploadedFrom: "30/09/2026", uploadedTo: "01/09/2026" }),
    ).toEqual({ uploadedFrom: DATE_RANGE_ERROR });
    expect(
      findDateRangeErrors({ ...EMPTY_FILE_FILTERS, uploadedFrom: "30/09/2026", uploadedTo: "01/09" }),
    ).toEqual({});
    expect(
      findDateRangeErrors({ ...EMPTY_FILE_FILTERS, uploadedFrom: "01/09/2026", uploadedTo: "30/09/2026" }),
    ).toEqual({});
  });

  it("traduz os chips de tipo de arquivo, com \"Todos\" como padrão (ARQ 01.7)", () => {
    expect(CONTENT_TYPE_CHIP_OPTIONS.map((option) => option.label)).toEqual([
      "Todos",
      "JPEG",
      "PNG",
      "WebP",
      "HEIC",
    ]);
    expect(contentTypeFromChipKey(contentTypeChipKey(""))).toBe("");
    expect(contentTypeFromChipKey(contentTypeChipKey("image/png"))).toBe("image/png");
  });
});

describe("envio de arquivo (SPEC-001)", () => {
  it("deduz o tipo pela extensão quando o seletor não informa", () => {
    expect(toSelectedDocument({ uri: "file://a/foto.HEIC", name: "foto.HEIC", size: 10 })).toEqual({
      uri: "file://a/foto.HEIC",
      fileName: "foto.HEIC",
      sizeBytes: 10,
      contentType: "image/heic",
    });
  });

  it("normaliza o tipo informado e usa a extensão quando ele é genérico", () => {
    const typeOf = (asset) => toSelectedDocument({ size: 10, ...asset }).contentType;

    expect(typeOf({ name: "foto.jpg", mimeType: " image/pjpeg " })).toBe("image/jpeg");
    expect(typeOf({ name: "foto.jpg", mimeType: "application/octet-stream" })).toBe("image/jpeg");
    expect(typeOf({ name: "contrato.pdf", mimeType: "application/pdf" })).toBe(
      "application/pdf",
    );
  });

  it("sugere o nome sem a extensão (ARQ 01.03 e 01.04)", () => {
    expect(defaultUploadName("Fachada Hotel Batel.jpg")).toBe("Fachada Hotel Batel");
    expect(defaultUploadName("relatorio.final.pdf")).toBe("relatorio.final");
    expect(defaultUploadName(".env")).toBe(".env");
    expect(defaultUploadName("sem-extensao")).toBe("sem-extensao");
  });

  it("dá às fotos da galeria e da câmera o nome sugerido, sem repetir", () => {
    const { renamePhotos } = require("../file-upload-model");
    const { photoName } = require("../file-upload-texts");
    const base = photoName(new Date(2026, 0, 5, 8, 3));
    expect(base).toBe("Foto de 05/01/2026 08:03");

    const files = [
      { fileName: "39.png", uri: "a" },
      { fileName: "ca3f11b5.jpg", uri: "b" },
      { fileName: "sem-extensao", uri: "c" },
    ];
    expect(renamePhotos(files, base, [base]).map((file) => file.fileName)).toEqual([
      "Foto de 05/01/2026 08:03 (2).png",
      "Foto de 05/01/2026 08:03 (3).jpg",
      "Foto de 05/01/2026 08:03 (4)",
    ]);
    expect(renamePhotos(files, base).every((file) => file.hasSuggestedName)).toBe(true);
    expect(renamePhotos([files[0]], base).map((file) => file.fileName)).toEqual([
      "Foto de 05/01/2026 08:03.png",
    ]);
  });

  it("monta os formatos aceitos a partir da política (ARQ 01.01; FR-002)", () => {
    const MB = 1024 * 1024;
    const policy = {
      purposes: [
        {
          purpose: "general",
          types: [
            { contentType: "image/jpeg", maxSizeBytes: 10 * MB },
            { contentType: "image/png", maxSizeBytes: 10 * MB },
            { contentType: "application/pdf", maxSizeBytes: 25 * MB },
            { contentType: "text/csv", maxSizeBytes: 25 * MB },
          ],
        },
      ],
    };
    const groups = acceptedFormatGroups(policy, "general");

    expect(texts.acceptedFormatLines(groups)).toEqual([
      "Imagens: JPEG e PNG, até 10 MB",
      "Documentos: PDF e CSV, até 25 MB",
      "Você pode escolher até 10 arquivos de uma vez",
      "Use nomes claros para facilitar a busca",
    ]);
    expect(acceptedContentTypes(policy, "general")).toHaveLength(4);
    expect(texts.sizeLimitsSentence(groups)).toBe(
      "Documentos podem ter até 25 MB, e imagens, até 10 MB.",
    );
  });

  it("monta as recusas e os avisos dos frames ARQ 01.08, 01.09, 01.12 e 01.16", () => {
    const groups = [
      { label: "Imagens", types: ["JPEG"], maxSizeBytes: 10 * 1024 * 1024 },
      { label: "Documentos", types: ["PDF"], maxSizeBytes: 25 * 1024 * 1024 },
    ];

    expect(texts.typeRejectionAlert(["fotos-evento.zip"], groups).description).toBe(
      'O arquivo "fotos-evento.zip" não é de um tipo aceito. Envie imagens ou documentos dos formatos abaixo.',
    );
    expect(
      texts.sizeRejectionAlert(
        [{ fileName: "Planta completa.pdf", sizeBytes: 32 * 1024 * 1024 }],
        groups,
      ).description,
    ).toBe(
      'O arquivo "Planta completa.pdf" tem 32 MB. Documentos podem ter até 25 MB, e imagens, até 10 MB.',
    );
    expect(texts.partialRejectionWarning([{ name: "fotos-evento.zip", kind: "type" }], 2)).toBe(
      '"fotos-evento.zip" não é de um tipo aceito e fica de fora. Os outros 2 arquivos seguem.',
    );
    expect(texts.partialFailureAlert(1, 3).description).toBe(
      "1 de 3 arquivos não foi enviado. Os outros 2 foram enviados e estão em verificação.",
    );
    expect(texts.partialFailureAlert(3, 3).description).toBe(
      "3 de 3 arquivos não foram enviados.",
    );
  });

  it("nomeia os botões das etapas como nos frames", () => {
    expect(
      texts.fileStepContinueLabel({ acceptedCount: 3, hasRejected: false, limitExceeded: false }),
    ).toBe("Continuar: Detalhes");
    expect(
      texts.fileStepContinueLabel({ acceptedCount: 2, hasRejected: true, limitExceeded: false }),
    ).toBe("Continuar com 2 arquivos");
    expect(
      texts.fileStepContinueLabel({ acceptedCount: 10, hasRejected: false, limitExceeded: true }),
    ).toBe("Continuar com 10");
    expect(texts.sendLabel(1)).toBe("Enviar arquivo");
    expect(texts.sendLabel(3)).toBe("Enviar 3 arquivos");
  });

  it("soma o andamento do envio inteiro (ARQ 01.14)", () => {
    expect(
      uploadTotals([
        { fileId: "f-1", totalBytes: 100, sentBytes: 100 },
        { fileId: null, totalBytes: 200, sentBytes: 50 },
        { fileId: null, totalBytes: 100, sentBytes: 0 },
      ]),
    ).toEqual({ totalBytes: 400, sentBytes: 150, sentCount: 1, percent: 37 });
  });

  it("descreve cada resultado da verificação (ARQ 01.19 a 01.21)", () => {
    expect(describeVerification("quarantined", "a.jpg").description).toBe(
      'Estamos conferindo "a.jpg". Ele aparece em "Ver arquivos" quando for liberado.',
    );
    expect(describeVerification("released", "a.jpg").title).toBe("Arquivo liberado");
    expect(
      describeVerification("quarantined", "a.jpg", { isUnconfirmed: true }).description,
    ).toBe(
      'Ainda não foi possível confirmar a verificação de "a.jpg". Consulte a lista de arquivos mais tarde.',
    );
    expect(describeVerification("removed", "a.jpg").description).toBe(
      "O arquivo não passou na verificação e foi removido.",
    );
  });

  it("arquivo que deixou de existir não promete aviso", () => {
    expect(describeVerification("unavailable", "a.jpg")).toEqual(
      describeVerification("quarantined", "a.jpg", { isUnconfirmed: true }),
    );
  });
});

describe("pré-visualização (FEAT-ARQ-002)", () => {
  it("só oferece pré-visualização a imagem e PDF liberados (SPEC-001, FR-015)", () => {
    expect(previewStateForFile({ status: "quarantined", contentType: "image/jpeg" })).toBe(
      PREVIEW_STATE.QUARANTINED,
    );
    expect(previewStateForFile({ status: "removed", contentType: "image/jpeg" })).toBe(
      PREVIEW_STATE.UNAVAILABLE,
    );
    expect(previewStateForFile({ status: "released", contentType: "application/pdf" })).toBeNull();
    expect(previewStateForFile({ status: "released", contentType: "image/png" })).toBeNull();
    const xlsx = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet";
    expect(previewStateForFile({ status: "released", contentType: xlsx })).toBe(
      PREVIEW_STATE.UNSUPPORTED,
    );
    expect(previewKindFor("image/jpeg")).toBe("image");
    expect(previewKindFor("application/pdf")).toBe("pdf");
    expect(previewKindFor(xlsx)).toBeNull();
  });

  it("mapeia as recusas do servidor para os estados da tela", () => {
    expect(previewStateForError({ code: "FORBIDDEN" })).toBe(PREVIEW_STATE.FORBIDDEN);
    expect(previewStateForError({ code: "FILE_NOT_FOUND" })).toBe(PREVIEW_STATE.UNAVAILABLE);
    expect(previewStateForError({ code: "FILE_IN_QUARANTINE" })).toBe(PREVIEW_STATE.QUARANTINED);
    expect(previewStateForError({ code: "SERVICE_UNAVAILABLE" })).toBe(PREVIEW_STATE.ERROR);
  });

  it("nunca guarda o acesso de leitura além de 15 minutos (ADR-015)", () => {
    const now = Date.parse("2026-10-06T13:00:00Z");

    expect(msUntilAccessExpires("2026-10-06T13:10:00Z", now)).toBe(10 * 60 * 1000);
    expect(msUntilAccessExpires("2026-10-06T15:00:00Z", now)).toBe(15 * 60 * 1000);
    expect(msUntilAccessExpires("2026-10-06T12:00:00Z", now)).toBe(0);
  });
});

describe("apresentação", () => {
  it("formata tamanho e data como nos frames", () => {
    expect(formatFileSize(2.4 * 1024 * 1024)).toBe("2,4 MB");
    expect(formatFileSize(10 * 1024 * 1024)).toBe("10 MB");
    expect(formatFileSize(512)).toBe("512 bytes");
    expect(formatFileSize(1024 * 1024 - 1)).toBe("1 MB");
    expect(formatFileDate(new Date(2024, 8, 12).toISOString())).toBe("12/09/2024");
  });
});

// SPEC-001, T024: política de envio e tipos de documento e áudio (FR-001 a FR-005).
describe("política de envio da SPEC-001", () => {
  const {
    FILE_PURPOSES,
    IMAGES_ONLY_POLICY,
    limitFor,
    normalizeUploadPolicy,
    typesForPurpose,
  } = require("../../../services/files/upload-policy");
  const { resolveContentType } = require("../../../services/files/file-types");
  const { toSelectedDocument } = require("../file-upload-model");

  const MB = 1024 * 1024;
  const policy = normalizeUploadPolicy({
    purposes: [
      {
        purpose: "general",
        types: [
          { contentType: "image/jpeg", maxSizeBytes: 10 * MB },
          { contentType: "application/pdf", maxSizeBytes: 25 * MB, ignored: true },
        ],
      },
      {
        purpose: "chatAttachment",
        types: [{ contentType: "audio/mp4", maxSizeBytes: 25 * MB, maxDurationSeconds: 600 }],
      },
    ],
  });

  it("guarda só o que o aplicativo usa, na ordem da política", () => {
    expect(typesForPurpose(policy, FILE_PURPOSES.GENERAL)).toEqual([
      { contentType: "image/jpeg", maxSizeBytes: 10 * MB },
      { contentType: "application/pdf", maxSizeBytes: 25 * MB },
    ]);
    expect(typesForPurpose(policy, FILE_PURPOSES.CHAT_ATTACHMENT)).toEqual([
      { contentType: "audio/mp4", maxSizeBytes: 25 * MB, maxDurationSeconds: 600 },
    ]);
  });

  it("finalidade ausente na política não aceita nenhum tipo", () => {
    expect(typesForPurpose(policy, FILE_PURPOSES.PROPERTY_PHOTO)).toEqual([]);
    expect(limitFor(policy, FILE_PURPOSES.PROPERTY_PHOTO, "image/jpeg")).toBeNull();
  });

  it("devolve o limite do tipo na finalidade, ou nulo se o tipo não é aceito nela", () => {
    expect(limitFor(policy, FILE_PURPOSES.GENERAL, "application/pdf")).toEqual({
      contentType: "application/pdf",
      maxSizeBytes: 25 * MB,
    });
    expect(limitFor(policy, FILE_PURPOSES.GENERAL, "IMAGE/JPG")?.contentType).toBe("image/jpeg");
    expect(limitFor(policy, FILE_PURPOSES.GENERAL, "audio/mp4")).toBeNull();
  });

  it("resposta sem a lista de finalidades leva à reserva só com imagens", () => {
    expect(normalizeUploadPolicy(null)).toBe(IMAGES_ONLY_POLICY);
    expect(normalizeUploadPolicy({ purposes: "x" })).toBe(IMAGES_ONLY_POLICY);

    const reserva = typesForPurpose(IMAGES_ONLY_POLICY, FILE_PURPOSES.GENERAL);
    expect(reserva.map((type) => type.contentType)).toEqual([
      "image/jpeg",
      "image/png",
      "image/webp",
      "image/heic",
    ]);
    expect(limitFor(IMAGES_ONLY_POLICY, FILE_PURPOSES.GENERAL, "application/pdf")).toBeNull();
  });

  it("deduz o tipo do documento pela extensão quando o seletor não o informa", () => {
    expect(resolveContentType({ mimeType: "", fileName: "Contrato.PDF" })).toBe("application/pdf");
    expect(resolveContentType({ mimeType: "application/octet-stream", fileName: "a.xlsx" })).toBe(
      "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    );
    expect(resolveContentType({ fileName: "relatorio.docx" })).toBe(
      "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    );
    expect(resolveContentType({ fileName: "slides.pptx" })).toBe(
      "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    );
    expect(resolveContentType({ fileName: "nota.m4a" })).toBe("audio/mp4");
  });

  it("tira os parâmetros do tipo e troca as grafias alternativas", () => {
    expect(resolveContentType({ mimeType: "text/plain; charset=utf-8" })).toBe("text/plain");
    expect(resolveContentType({ mimeType: "text/comma-separated-values" })).toBe("text/csv");
    expect(resolveContentType({ mimeType: "application/csv" })).toBe("text/csv");
    expect(resolveContentType({ mimeType: "audio/x-m4a" })).toBe("audio/mp4");
  });

  it("converte o documento escolhido no formato do envio", () => {
    expect(
      toSelectedDocument({
        uri: "file:///docs/contrato.pdf",
        name: "contrato.pdf",
        size: 2048,
        mimeType: "application/pdf",
      }),
    ).toEqual({
      uri: "file:///docs/contrato.pdf",
      fileName: "contrato.pdf",
      sizeBytes: 2048,
      contentType: "application/pdf",
    });

    expect(toSelectedDocument({ uri: "file:///docs/planilha.csv" })).toEqual({
      uri: "file:///docs/planilha.csv",
      fileName: "planilha.csv",
      sizeBytes: null,
      contentType: "text/csv",
    });
  });
});

// SPEC-001, T031: itens do envio de vários arquivos (FR-006 a FR-009; DEC-079 q1; M6).
describe("itens do envio da SPEC-001", () => {
  const {
    MAX_UPLOAD_ITEMS,
    UPLOAD_ITEM_STATUS,
    addSelectedFiles,
    applyUploadItemUpdate,
    createUploadItem,
    invalidNameItems,
    isValidUploadName,
    rejectedUploadItems,
    remainingUploadSlots,
    removeUploadItem,
    sendUploadItems,
    summarizeUploadItems,
    uploadItemError,
    uploadItemProgress,
    validateUploadItem,
  } = require("../file-upload-model");
  const { normalizeUploadPolicy } = require("../../../services/files/upload-policy");

  const MB = 1024 * 1024;
  const policy = normalizeUploadPolicy({
    purposes: [
      {
        purpose: "general",
        types: [
          { contentType: "image/jpeg", maxSizeBytes: 10 * MB },
          { contentType: "application/pdf", maxSizeBytes: 25 * MB },
        ],
      },
    ],
  });

  function file(name, overrides = {}) {
    return {
      uri: `file:///${name}`,
      fileName: name,
      sizeBytes: MB,
      contentType: "image/jpeg",
      ...overrides,
    };
  }

  function idFactory() {
    let next = 0;
    return () => `item-${++next}`;
  }

  it("aceita até 10 arquivos e mantém os primeiros, na ordem da escolha", () => {
    const makeId = idFactory();
    const selecao = Array.from({ length: 12 }, (_, index) => file(`foto-${index + 1}.jpg`));

    const { items, limitExceeded } = addSelectedFiles([], selecao, makeId);

    expect(MAX_UPLOAD_ITEMS).toBe(10);
    expect(limitExceeded).toBe(true);
    expect(items).toHaveLength(10);
    expect(items.map((item) => item.file.fileName)).toEqual(
      selecao.slice(0, 10).map((selected) => selected.fileName),
    );
    expect(remainingUploadSlots(items)).toBe(0);
  });

  it("conta o limite sobre o envio inteiro ao acrescentar arquivos", () => {
    const makeId = idFactory();
    const primeira = addSelectedFiles(
      [],
      Array.from({ length: 8 }, (_, index) => file(`a-${index}.jpg`)),
      makeId,
    );
    expect(primeira.limitExceeded).toBe(false);
    expect(remainingUploadSlots(primeira.items)).toBe(2);

    const segunda = addSelectedFiles(
      primeira.items,
      [file("b-1.jpg"), file("b-2.jpg"), file("b-3.jpg")],
      makeId,
    );
    expect(segunda.limitExceeded).toBe(true);
    expect(segunda.items.map((item) => item.file.fileName).slice(-2)).toEqual(["b-1.jpg", "b-2.jpg"]);

    const semUm = removeUploadItem(segunda.items, segunda.items[0].id);
    expect(semUm).toHaveLength(9);
    expect(remainingUploadSlots(semUm)).toBe(1);
  });

  it("recusa pela política o tipo fora da finalidade e o tamanho acima do limite", () => {
    const zip = createUploadItem(file("pacote.zip", { contentType: "application/zip" }), "1");
    const grande = createUploadItem(file("foto.jpg", { sizeBytes: 11 * MB }), "2");
    const pdf = createUploadItem(
      file("contrato.pdf", { contentType: "application/pdf", sizeBytes: 20 * MB }),
      "3",
    );
    const semTamanho = createUploadItem(file("foto2.jpg", { sizeBytes: null }), "4");

    expect(validateUploadItem(zip, policy)).toEqual({ kind: "type" });
    expect(validateUploadItem(grande, policy)).toEqual({
      kind: "size",
      sizeBytes: 11 * MB,
      maxSizeBytes: 10 * MB,
    });
    expect(validateUploadItem(pdf, policy)).toBeNull();
    // Tamanho desconhecido segue para o servidor, que confere de novo.
    expect(validateUploadItem(semTamanho, policy)).toBeNull();

    expect(
      rejectedUploadItems([zip, grande, pdf], policy, "general").map(({ item }) => item.id),
    ).toEqual(["1", "2"]);
  });

  it("confere o nome: obrigatório, até 255 caracteres e sem caractere de controle", () => {
    expect(isValidUploadName("Contrato de locação")).toBe(true);
    expect(isValidUploadName("   ")).toBe(false);
    expect(isValidUploadName("a".repeat(255))).toBe(true);
    expect(isValidUploadName("a".repeat(256))).toBe(false);
    expect(isValidUploadName("linha\nquebrada")).toBe(false);

    const items = [
      createUploadItem(file("ok.jpg"), "1"),
      { ...createUploadItem(file("x.jpg"), "2"), name: "" },
    ];
    expect(invalidNameItems(items).map((item) => item.id)).toEqual(["2"]);
  });

  it("mostra o andamento em porcentagem inteira e bytes", () => {
    const item = { ...createUploadItem(file("foto.jpg", { sizeBytes: 3000 }), "1"), sentBytes: 1000 };
    expect(uploadItemProgress(item)).toEqual({ percent: 33, sentBytes: 1000, totalBytes: 3000 });

    const semTotal = createUploadItem(file("foto.jpg", { sizeBytes: null }), "2");
    expect(uploadItemProgress(semTotal)).toEqual({ percent: 0, sentBytes: 0, totalBytes: null });
  });

  async function runSend(items, send) {
    let state = items;
    await sendUploadItems(items, {
      send,
      onUpdate: (itemId, patch) => {
        state = applyUploadItemUpdate(state, itemId, patch);
      },
    });
    return state;
  }

  it("envia um por vez, na ordem, e a falha de um não interrompe os seguintes", async () => {
    const items = ["a.jpg", "b.jpg", "c.jpg"].map((name, index) =>
      createUploadItem(file(name), `item-${index + 1}`),
    );
    const order = [];
    const send = jest.fn(async (item, { onProgress }) => {
      order.push(item.id);
      onProgress({ sentBytes: MB / 2, totalBytes: MB });
      if (item.id === "item-2") {
        throw Object.assign(new Error("falha"), {
          code: "NETWORK_ERROR",
          pendingUpload: { fileId: "f-2", uploadUrl: "https://s3/x" },
        });
      }
      return { fileId: `f-${item.id}`, status: "quarantined" };
    });

    const state = await runSend(items, send);

    expect(order).toEqual(["item-1", "item-2", "item-3"]);
    expect(state.map((item) => item.status)).toEqual([
      UPLOAD_ITEM_STATUS.QUARANTINED,
      UPLOAD_ITEM_STATUS.FAILED,
      UPLOAD_ITEM_STATUS.QUARANTINED,
    ]);
    expect(state[1].pendingUpload).toEqual({ fileId: "f-2", uploadUrl: "https://s3/x" });
    expect(state[1].sentBytes).toBe(MB / 2);
    expect(summarizeUploadItems(state)).toEqual({ total: 3, sent: 2, failed: 1, pending: 0 });

    // "Tentar de novo" manda só o que falhou e reaproveita o registro dele (FR-009).
    send.mockClear();
    send.mockResolvedValueOnce({ fileId: "f-2", status: "quarantined" });
    const retried = await runSend(state, send);

    expect(send).toHaveBeenCalledTimes(1);
    expect(send.mock.calls[0][0].id).toBe("item-2");
    expect(send.mock.calls[0][1].pendingUpload).toEqual({
      fileId: "f-2",
      uploadUrl: "https://s3/x",
    });
    expect(summarizeUploadItems(retried)).toEqual({ total: 3, sent: 3, failed: 0, pending: 0 });
  });

  it("para o envio quando a sessão termina ou falta permissão", async () => {
    const items = ["a.jpg", "b.jpg"].map((name, index) =>
      createUploadItem(file(name), `item-${index + 1}`),
    );
    const send = jest.fn(async () => {
      throw Object.assign(new Error("sessão"), { code: "SESSION_ENDED" });
    });

    const state = await runSend(items, send);

    expect(send).toHaveBeenCalledTimes(1);
    expect(state.map((item) => item.status)).toEqual([
      UPLOAD_ITEM_STATUS.FAILED,
      UPLOAD_ITEM_STATUS.PENDING,
    ]);
  });

  it("não começa o próximo item depois do cancelamento", async () => {
    const items = ["a.jpg", "b.jpg"].map((name, index) =>
      createUploadItem(file(name), `item-${index + 1}`),
    );
    let canceled = false;
    const send = jest.fn(async () => {
      canceled = true;
      return { fileId: "f-1", status: "quarantined" };
    });

    let state = items;
    await sendUploadItems(items, {
      send,
      onUpdate: (itemId, patch) => {
        state = applyUploadItemUpdate(state, itemId, patch);
      },
      shouldContinue: () => !canceled,
    });

    expect(send).toHaveBeenCalledTimes(1);
    expect(state[1].status).toBe(UPLOAD_ITEM_STATUS.PENDING);
  });

  it("a nova tentativa recomeça o andamento do zero, salvo quando o conteúdo já chegou", async () => {
    const reenvio = {
      ...createUploadItem(file("a.jpg"), "item-1"),
      status: UPLOAD_ITEM_STATUS.FAILED,
      sentBytes: MB / 2,
      pendingUpload: { fileId: "f-1", contentSent: false },
    };
    const confirmacao = {
      ...createUploadItem(file("b.jpg"), "item-2"),
      status: UPLOAD_ITEM_STATUS.FAILED,
      sentBytes: MB,
      pendingUpload: { fileId: "f-2", contentSent: true },
    };
    const seen = {};
    let state = [reenvio, confirmacao];
    await sendUploadItems(state, {
      send: async (item) => {
        seen[item.id] = state.find((current) => current.id === item.id).sentBytes;
        return { fileId: item.pendingUpload.fileId, status: "quarantined" };
      },
      onUpdate: (itemId, patch) => {
        state = applyUploadItemUpdate(state, itemId, patch);
      },
    });

    expect(seen).toEqual({ "item-1": 0, "item-2": MB });
  });

  it("guarda a falha do item sem texto de tela", async () => {
    const items = [createUploadItem(file("a.jpg"), "item-1")];
    const state = await runSend(items, async () => {
      throw Object.assign(new Error("recusado"), {
        code: "VALIDATION_ERROR",
        status: 400,
        details: { field: "sizeBytes", value: "nunca devolvido" },
      });
    });

    expect(state[0].error).toEqual({ code: "VALIDATION_ERROR", field: "sizeBytes", status: 400 });
    expect(Object.isFrozen(state[0].error)).toBe(true);
    expect(uploadItemError(undefined)).toEqual({ code: null, field: null, status: null });
    expect(uploadItemError({ code: "NETWORK_ERROR", status: 0 })).toEqual({
      code: "NETWORK_ERROR",
      field: null,
      status: 0,
    });
  });
});
