// Na web, o rascunho não guarda cópia de arquivo (SPEC-014, D3): devolve só os
// metadados, com `localUri` nulo, sem erro. Ao restaurar, a cópia conta como
// inexistente, e aparece o aviso do arquivo que sumiu (FR-018, DEC-103 q6).

export class DraftFileCopyError extends Error {
  constructor() {
    super("Não foi possível guardar a cópia do arquivo do rascunho.");
    this.name = "DraftFileCopyError";
    this.code = "DRAFT_FILE_COPY_FAILED";
  }
}

export async function copyAttachment({ field, selectedFile }) {
  return {
    field,
    localUri: null,
    fileName: selectedFile.fileName,
    contentType: selectedFile.contentType,
    sizeBytes: Number.isFinite(selectedFile.sizeBytes) ? selectedFile.sizeBytes : null,
  };
}

export function attachmentExists() {
  return false;
}

export function deleteAttachmentFile() {}

export async function deleteDraftFiles() {}

export async function deleteAllDraftFiles() {}

export async function deleteOtherUsersDraftFiles() {}
