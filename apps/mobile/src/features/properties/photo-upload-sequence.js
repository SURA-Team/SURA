// Sequência dos envios da foto da propriedade.
//
// Só o envio mais recente vale. A sequência fica no módulo, e não em cada
// instância da etapa de foto: a etapa desmonta e remonta ao navegar entre as
// etapas ou seções, e um contador por instância deixaria o envio de uma
// instância anterior gravar a foto antiga por cima da escolhida depois.

let latestUploadId = 0;

/** Registra um envio novo e devolve o identificador dele. */
export function startPhotoUpload() {
  latestUploadId += 1;
  return latestUploadId;
}

/** Descarta o resultado de qualquer envio em andamento (remoção da foto). */
export function cancelPhotoUploads() {
  latestUploadId += 1;
}

export function isLatestPhotoUpload(uploadId) {
  return uploadId === latestUploadId;
}

/**
 * A última foto que já tem `fileId`: a do formulário ou, com um envio em
 * andamento, a que o rascunho guarda em `previous`. É ela que volta quando o
 * envio falha. Fica no formulário, e não na etapa de foto, porque a etapa
 * desmonta e remonta no meio do envio.
 */
export function lastUploadedPhoto(photo) {
  return photo?.fileId ? photo : (photo?.previous ?? null);
}

/**
 * Pedido de envio da foto escolhida ao Serviço de Arquivos, com a finalidade
 * própria da foto da propriedade (`propertyPhoto`, D1 da SPEC-001): fora da
 * biblioteca, sem nome obrigatório e só com imagem.
 */
export function propertyPhotoUploadRequest(asset) {
  return {
    uri: asset.uri,
    name: asset.fileName ?? undefined,
    contentType: asset.mimeType,
    sizeBytes: asset.fileSize,
    purpose: "propertyPhoto",
  };
}
