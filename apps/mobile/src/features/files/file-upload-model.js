import {
  FILE_MAX_BYTES,
  FILE_STATUS,
  isAcceptedContentType,
  resolveContentType,
} from "@/services/files/files-service";
import { formatFileSize } from "./file-presentation";

// Envio de arquivo com detalhes (FEAT-ARQ-001), nas três etapas da
// especificação de UX/UI de Arquivos, seção 5.
export const UPLOAD_STEPS = Object.freeze([
  { key: "file", label: "Arquivo" },
  { key: "details", label: "Detalhes" },
  { key: "review", label: "Revisão" },
]);

export const UPLOAD_STEP = Object.freeze({ FILE: 0, DETAILS: 1, REVIEW: 2 });

export const FILE_NAME_ERROR = "Revise o nome do arquivo.";
// Mensagens marcadas "(proposto)" na especificação, sem frame.
export const MISSING_FILE_ERROR = "Selecione um arquivo.";
export const GENERIC_VALIDATION_ERROR =
  "Revise os dados do arquivo e tente novamente.";

/** Arquivo escolhido no seletor de imagens, no formato usado pelo envio. */
export function toSelectedFile(asset) {
  const fileName =
    asset.fileName || String(asset.uri ?? "").split("/").pop() || "arquivo";

  return {
    uri: asset.uri,
    fileName,
    sizeBytes: Number.isFinite(asset.fileSize) ? asset.fileSize : null,
    contentType: resolveContentType({ mimeType: asset.mimeType, fileName }),
  };
}

/** Alerta da recusa por tipo (ARQ 02.5). */
export function typeRejection(fileName) {
  return {
    kind: "type",
    title: "Tipo de arquivo não aceito",
    description: "Envie JPEG, PNG, WebP ou HEIC.",
    detail: `O arquivo "${fileName}" não é de um tipo aceito.`,
  };
}

/** Alerta da recusa por tamanho (ARQ 02.6). */
export function sizeRejection(fileName, sizeBytes) {
  const size = Number.isFinite(sizeBytes)
    ? `tem ${formatFileSize(sizeBytes)}`
    : "passa do limite";

  return {
    kind: "size",
    title: "Arquivo acima do tamanho máximo",
    description: "O máximo é 10 MB por arquivo.",
    detail: `O arquivo "${fileName}" ${size}. Escolha um arquivo de até 10 MB.`,
  };
}

/**
 * Conferência feita pelo app antes do envio; o servidor confere de novo. O
 * tamanho desconhecido segue para o servidor, que o recusa se passar do limite.
 */
export function validateSelectedFile(file) {
  if (!file) return null;
  if (!isAcceptedContentType(file.contentType)) return typeRejection(file.fileName);
  if (file.sizeBytes !== null && file.sizeBytes > FILE_MAX_BYTES) {
    return sizeRejection(file.fileName, file.sizeBytes);
  }
  return null;
}

/**
 * O contrato pede no mínimo 1 caractere em `name`. A obrigatoriedade está
 * pendente (`INV-001`); como o nome vem preenchido, o app recusa só o vazio.
 */
export function validateFileName(name) {
  return String(name ?? "").trim() ? null : FILE_NAME_ERROR;
}

/**
 * Como a tela trata a recusa de `sendFile` (especificação, seções 4.2, 5.3 e
 * 5.4). `VALIDATION_ERROR` identifica o campo, mas nunca devolve o valor.
 */
export function describeSendError(error, file) {
  if (error?.code === "SESSION_ENDED") return { kind: "session-ended" };
  if (error?.code === "FORBIDDEN") return { kind: "forbidden" };

  if (error?.code === "VALIDATION_ERROR") {
    const field = error.details?.field;
    if (field === "contentType") {
      return { ...typeRejection(file.fileName), step: UPLOAD_STEP.FILE };
    }
    if (field === "sizeBytes") {
      return { ...sizeRejection(file.fileName, file.sizeBytes), step: UPLOAD_STEP.FILE };
    }
    if (field === "name") return { kind: "name", step: UPLOAD_STEP.DETAILS };
    return { kind: "validation", message: GENERIC_VALIDATION_ERROR };
  }

  return { kind: "failure" };
}

/**
 * Textos do resultado da verificação (ARQ 02.9 a 02.11). Com `isUnconfirmed`,
 * a consulta terminou sem resultado e a tela deixa de prometer o aviso.
 */
export function describeVerification(status, name, { isUnconfirmed = false } = {}) {
  if (status === FILE_STATUS.RELEASED) {
    return {
      tone: "success",
      icon: "check-circle",
      title: "Arquivo liberado",
      description: `"${name}" foi aprovado e já aparece na lista de arquivos.`,
    };
  }

  if (status === FILE_STATUS.REMOVED) {
    return {
      tone: "danger",
      icon: "close",
      title: "Arquivo recusado",
      description: `A verificação não aprovou "${name}". Envie outro arquivo.`,
    };
  }

  // Mensagem proposta, sem frame: a especificação de UX/UI de Arquivos (seção
  // 5.4) não define o que a tela mostra quando a consulta termina sem resultado.
  if (isUnconfirmed) {
    return {
      tone: "warning",
      icon: "alert",
      title: "Arquivo enviado",
      description: `Ainda não foi possível confirmar a verificação de "${name}". Consulte a lista de arquivos mais tarde.`,
    };
  }

  return {
    tone: "warning",
    icon: "alert",
    title: "Arquivo enviado",
    description: `Estamos verificando "${name}". Você será avisado quando ele for liberado.`,
  };
}
