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
  FILE_NAME_ERROR,
  UPLOAD_STEP,
  describeSendError,
  describeVerification,
  toSelectedFile,
  validateFileName,
  validateSelectedFile,
} = require("../file-upload-model");
const {
  PREVIEW_STATE,
  msUntilAccessExpires,
  previewStateForError,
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

describe("envio de arquivo (FEAT-ARQ-001)", () => {
  it("deduz o tipo pela extensão quando o seletor não informa", () => {
    expect(toSelectedFile({ uri: "file://a/foto.HEIC", fileSize: 10 })).toEqual({
      uri: "file://a/foto.HEIC",
      fileName: "foto.HEIC",
      sizeBytes: 10,
      contentType: "image/heic",
    });
  });

  it("normaliza o tipo informado e usa a extensão quando ele é genérico", () => {
    const typeOf = (asset) => toSelectedFile({ fileSize: 10, ...asset }).contentType;

    expect(typeOf({ uri: "file://a/foto.jpg", mimeType: " image/pjpeg " })).toBe("image/jpeg");
    expect(
      typeOf({ uri: "file://a/foto.jpg", mimeType: "application/octet-stream" }),
    ).toBe("image/jpeg");
    expect(typeOf({ uri: "file://a/contrato.pdf", mimeType: "application/pdf" })).toBe(
      "application/pdf",
    );
  });

  it("recusa tipo não aceito e tamanho acima de 10 MB com o motivo (ARQ 02.5 e 02.6)", () => {
    const pdf = { fileName: "contrato.pdf", contentType: "application/pdf", sizeBytes: 100 };
    const big = { fileName: "foto.jpg", contentType: "image/jpeg", sizeBytes: 12 * 1024 * 1024 };

    expect(validateSelectedFile(pdf)).toMatchObject({
      kind: "type",
      title: "Tipo de arquivo não aceito",
      detail: 'O arquivo "contrato.pdf" não é de um tipo aceito.',
    });
    expect(validateSelectedFile(big)).toMatchObject({
      kind: "size",
      detail: 'O arquivo "foto.jpg" tem 12 MB. Escolha um arquivo de até 10 MB.',
    });
    expect(validateSelectedFile({ ...big, sizeBytes: 1024 })).toBeNull();
  });

  it("recusa nome vazio (ARQ 02.7)", () => {
    expect(validateFileName("   ")).toBe(FILE_NAME_ERROR);
    expect(validateFileName("Fachada")).toBeNull();
  });

  it("traduz as recusas do servidor", () => {
    const file = { fileName: "a.jpg", sizeBytes: 1 };

    expect(describeSendError({ code: "FORBIDDEN" }, file)).toEqual({ kind: "forbidden" });
    expect(
      describeSendError({ code: "VALIDATION_ERROR", details: { field: "contentType" } }, file),
    ).toMatchObject({ kind: "type", step: UPLOAD_STEP.FILE });
    expect(
      describeSendError({ code: "VALIDATION_ERROR", details: { field: "name" } }, file),
    ).toMatchObject({ kind: "name", step: UPLOAD_STEP.DETAILS });
    expect(describeSendError({ code: "VALIDATION_ERROR" }, file)).toMatchObject({
      kind: "validation",
    });
    expect(describeSendError({ code: "NETWORK_ERROR", status: 0 }, file)).toEqual({
      kind: "failure",
    });
  });

  it("descreve cada resultado da verificação (ARQ 02.9 a 02.11)", () => {
    expect(describeVerification("quarantined", "a.jpg").title).toBe("Arquivo enviado");
    expect(describeVerification("released", "a.jpg").title).toBe("Arquivo liberado");
    expect(
      describeVerification("quarantined", "a.jpg", { isUnconfirmed: true }).description,
    ).toBe(
      'Ainda não foi possível confirmar a verificação de "a.jpg". Consulte a lista de arquivos mais tarde.',
    );
    expect(describeVerification("removed", "a.jpg").description).toBe(
      'A verificação não aprovou "a.jpg". Envie outro arquivo.',
    );
  });
});

describe("pré-visualização (FEAT-ARQ-002)", () => {
  it("não oferece pré-visualização a arquivo em verificação ou removido", () => {
    expect(previewStateForFile({ status: "quarantined", contentType: "image/jpeg" })).toBe(
      PREVIEW_STATE.QUARANTINED,
    );
    expect(previewStateForFile({ status: "removed", contentType: "image/jpeg" })).toBe(
      PREVIEW_STATE.UNAVAILABLE,
    );
    expect(previewStateForFile({ status: "released", contentType: "application/pdf" })).toBe(
      PREVIEW_STATE.UNSUPPORTED,
    );
    expect(previewStateForFile({ status: "released", contentType: "image/png" })).toBeNull();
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
