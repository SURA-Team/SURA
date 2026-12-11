import {
  FILE_MAX_BYTES,
  FILE_PURPOSES,
  FILE_STATUS,
  isAcceptedContentType,
  limitFor,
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

/**
 * Documento escolhido no `expo-document-picker` (SPEC-001, pesquisa R11), no
 * mesmo formato de `toSelectedFile`.
 */
export function toSelectedDocument(asset) {
  const fileName = asset.name || String(asset.uri ?? "").split("/").pop() || "arquivo";

  return {
    uri: asset.uri,
    fileName,
    sizeBytes: Number.isFinite(asset.size) ? asset.size : null,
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
  // Arquivo que deixou de existir durante o acompanhamento: até a tela do ARQ
  // 01.30, vale o texto da consulta sem resultado, sem prometer aviso.
  if (status === "unavailable") isUnconfirmed = true;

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

// ---------------------------------------------------------------------------
// Envio de vários arquivos (SPEC-001, FR-003; pesquisa R11; plano, M6)
//
// Cada arquivo escolhido é um item do envio, com o próprio nome, a própria
// validação, o próprio andamento e o próprio resultado. Os itens vão um por vez,
// na ordem da escolha, e a falha de um não interrompe os seguintes nem desfaz os
// já enviados. Este bloco não traz texto de tela: as telas montam as mensagens
// a partir dos frames do Figma.

/** Limite de arquivos por envio, contado sobre o envio inteiro (DEC-079 q1; M6). */
export const MAX_UPLOAD_ITEMS = 10;

/** Situação do item do envio (modelo de dados da SPEC-001, "Item do envio"). */
export const UPLOAD_ITEM_STATUS = Object.freeze({
  PENDING: "pending",
  UPLOADING: "uploading",
  UPLOADED: "uploaded",
  FAILED: "failed",
  QUARANTINED: FILE_STATUS.QUARANTINED,
  RELEASED: FILE_STATUS.RELEASED,
  REMOVED: FILE_STATUS.REMOVED,
  UNAVAILABLE: "unavailable",
});

// Itens que o próximo "Enviar" (ou "Tentar de novo") manda: os que ainda não
// foram e os que falharam no envio.
const SENDABLE_STATUSES = new Set([UPLOAD_ITEM_STATUS.PENDING, UPLOAD_ITEM_STATUS.FAILED]);

/** Item novo a partir do arquivo escolhido (`toSelectedFile`). */
export function createUploadItem(file, id) {
  return Object.freeze({
    id,
    file,
    name: file.fileName,
    fileId: null,
    pendingUpload: null,
    sentBytes: 0,
    totalBytes: Number.isFinite(file.sizeBytes) ? file.sizeBytes : null,
    status: UPLOAD_ITEM_STATUS.PENDING,
    error: null,
  });
}

/** Vagas que restam até o limite, para o `selectionLimit` do seletor de imagens (M6). */
export function remainingUploadSlots(items) {
  return Math.max(0, MAX_UPLOAD_ITEMS - items.length);
}

/**
 * Acrescenta a seleção aos itens já escolhidos. Quando o total passa de 10, ficam
 * os 10 primeiros, na ordem da escolha, e `limitExceeded` pede o aviso do
 * ARQ 01.34 (DEC-079 q1; M6).
 *
 * @returns {{ items: object[], limitExceeded: boolean }}
 */
export function addSelectedFiles(items, selectedFiles, makeId) {
  const slots = remainingUploadSlots(items);
  const accepted = selectedFiles.slice(0, slots);
  return {
    items: [...items, ...accepted.map((file) => createUploadItem(file, makeId()))],
    limitExceeded: selectedFiles.length > slots,
  };
}

/** Tira um item do envio, antes de enviar. */
export function removeUploadItem(items, itemId) {
  return items.filter((item) => item.id !== itemId);
}

/**
 * Recusa local do arquivo pela política de envio (FR-005): tipo fora da lista da
 * finalidade ou tamanho acima do limite do tipo. Tamanho desconhecido segue para
 * o servidor, que confere de novo.
 *
 * @returns {{ kind: "type" } | { kind: "size", sizeBytes: number, maxSizeBytes: number } | null}
 */
export function validateUploadItem(item, policy, purpose = FILE_PURPOSES.GENERAL) {
  const limit = limitFor(policy, purpose, item.file.contentType);
  if (!limit) return { kind: "type" };
  if (Number.isFinite(item.file.sizeBytes) && item.file.sizeBytes > limit.maxSizeBytes) {
    return { kind: "size", sizeBytes: item.file.sizeBytes, maxSizeBytes: limit.maxSizeBytes };
  }
  return null;
}

/** Itens recusados pela política, com o motivo (ARQ 01.08, 01.09 e 01.12). */
export function rejectedUploadItems(items, policy, purpose) {
  return items
    .map((item) => ({ item, rejection: validateUploadItem(item, policy, purpose) }))
    .filter(({ rejection }) => rejection);
}

/** Itens cujo nome não passa na conferência do aplicativo (ARQ 01.10). */
export function invalidNameItems(items) {
  return items.filter((item) => !isValidUploadName(item.name));
}

/**
 * O nome é obrigatório na biblioteca, de 1 a 255 caracteres, sem caractere de
 * controle; o servidor confere de novo (contrato de Arquivos; SPEC-001, T4).
 */
export function isValidUploadName(name) {
  const trimmed = String(name ?? "").trim();
  return trimmed.length > 0 && trimmed.length <= 255 && !/[\u0000-\u001f\u007f]/.test(trimmed);
}

/** Andamento do item em porcentagem inteira e bytes (FR-008), sem tempo restante. */
export function uploadItemProgress(item) {
  const total = Number.isFinite(item.totalBytes) && item.totalBytes > 0 ? item.totalBytes : null;
  if (!total) return { percent: 0, sentBytes: item.sentBytes, totalBytes: null };
  const sentBytes = Math.min(item.sentBytes, total);
  return { percent: Math.floor((sentBytes / total) * 100), sentBytes, totalBytes: total };
}

/** Itens que o próximo envio manda: os pendentes e os que falharam. */
export function sendableUploadItems(items) {
  return items.filter((item) => SENDABLE_STATUSES.has(item.status));
}

/**
 * Envia os itens pendentes e os que falharam, um por vez, na ordem da escolha
 * (pesquisa R11). Cada item passa por `createFile` → `PUT` → `completeFileUpload`
 * em `send`; a falha de um não interrompe os seguintes. A nova tentativa de um
 * item que falhou reaproveita o registro dele (`pendingUpload`, FR-009).
 *
 * @param {object[]} items
 * @param {{ send: (item: object, options: { pendingUpload?: object,
 *   onProgress: (progress: { sentBytes: number, totalBytes: number }) => void }) =>
 *   Promise<{ fileId: string, status: string }>,
 *   onUpdate: (itemId: string, patch: object) => void,
 *   shouldContinue?: () => boolean }} options `shouldContinue` falso para o
 *   envio entre um item e outro, como ao cancelar ou sair da tela.
 * @returns {Promise<void>}
 */
export async function sendUploadItems(items, { send, onUpdate, shouldContinue = () => true }) {
  for (const item of sendableUploadItems(items)) {
    if (!shouldContinue()) return;

    // A nova tentativa recomeça o andamento do zero, salvo quando o conteúdo já
    // chegou e falta só a confirmação.
    onUpdate(item.id, {
      status: UPLOAD_ITEM_STATUS.UPLOADING,
      error: null,
      sentBytes: item.pendingUpload?.contentSent ? item.sentBytes : 0,
    });
    try {
      const result = await send(item, {
        pendingUpload: item.pendingUpload ?? undefined,
        onProgress: ({ sentBytes, totalBytes }) =>
          onUpdate(item.id, { sentBytes, totalBytes: totalBytes || item.totalBytes }),
      });
      onUpdate(item.id, {
        status: result.status ?? UPLOAD_ITEM_STATUS.QUARANTINED,
        fileId: result.fileId,
        pendingUpload: null,
        error: null,
      });
    } catch (error) {
      onUpdate(item.id, {
        status: UPLOAD_ITEM_STATUS.FAILED,
        pendingUpload: error?.pendingUpload ?? null,
        error: uploadItemError(error),
      });
      // Sessão encerrada ou sem permissão valem para todos: o envio para aqui.
      if (error?.code === "SESSION_ENDED" || error?.code === "FORBIDDEN") return;
    }
  }
}

/**
 * Falha do item, sem texto de tela: o código, o campo recusado (`VALIDATION_ERROR`,
 * ADR-011) e o status. As telas montam a mensagem a partir dos frames.
 */
export function uploadItemError(error) {
  return Object.freeze({
    code: error?.code ?? null,
    field: error?.details?.field ?? null,
    status: Number.isFinite(error?.status) ? error.status : null,
  });
}

/** Aplica a atualização de um item, para o `setState` da tela. */
export function applyUploadItemUpdate(items, itemId, patch) {
  return items.map((item) => (item.id === itemId ? Object.freeze({ ...item, ...patch }) : item));
}

/** Resumo do envio: quantos foram, quantos falharam e quantos faltam (ARQ 01.16). */
export function summarizeUploadItems(items) {
  const failed = items.filter((item) => item.status === UPLOAD_ITEM_STATUS.FAILED).length;
  const sent = items.filter((item) => item.fileId).length;
  return { total: items.length, sent, failed, pending: items.length - sent - failed };
}
