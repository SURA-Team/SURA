import {
  FILE_PURPOSES,
  FILE_STATUS,
  limitFor,
  resolveContentType,
  typesForPurpose,
} from "@/services/files/files-service";
import { getContentTypeLabel } from "./file-presentation";

// Envio de arquivo em três etapas (SPEC-001, ARQ 01.01 a 01.06).
export const UPLOAD_STEPS = Object.freeze([
  { key: "file", label: "Arquivo" },
  { key: "details", label: "Detalhes" },
  { key: "review", label: "Revisão" },
]);

export const UPLOAD_STEP = Object.freeze({ FILE: 0, DETAILS: 1, REVIEW: 2 });

/**
 * Arquivo escolhido no `expo-document-picker` (`name` e `size`) ou no
 * `expo-image-picker` (`fileName` e `fileSize`) (SPEC-001, pesquisa R11), no
 * formato usado pelo envio. O tipo vem do seletor ou, se ele não souber, da
 * extensão; o servidor confere o conteúdo real na verificação.
 */
export function toSelectedDocument(asset) {
  const fileName =
    asset.name || asset.fileName || String(asset.uri ?? "").split("/").pop() || "arquivo";
  const size = asset.size ?? asset.fileSize;

  return {
    uri: asset.uri,
    fileName,
    sizeBytes: Number.isFinite(size) ? size : null,
    contentType: resolveContentType({ mimeType: asset.mimeType, fileName }),
  };
}

/**
 * Textos do resultado da verificação de um arquivo (ARQ 01.19 a 01.21). Com
 * `isUnconfirmed`, a consulta terminou sem resultado e a tela deixa de dizer
 * que está conferindo.
 */
export function describeVerification(status, name, { isUnconfirmed = false } = {}) {
  // Arquivo que deixou de existir durante o acompanhamento: até a tela do ARQ
  // 01.30, vale o texto da consulta sem resultado.
  if (status === "unavailable") isUnconfirmed = true;

  if (status === FILE_STATUS.RELEASED) {
    return {
      tone: "success",
      icon: "check-circle",
      title: "Arquivo liberado",
      description: `"${name}" foi aprovado e já aparece na lista de arquivos.`,
    };
  }

  // Texto genérico, sem o motivo da recusa (FR-012; DEC-065 q2).
  if (status === FILE_STATUS.REMOVED) {
    return {
      tone: "danger",
      icon: "file-rejected",
      title: "Arquivo recusado",
      description: "O arquivo não passou na verificação e foi removido.",
    };
  }

  // Mensagem proposta, sem frame: a consulta terminou sem resultado.
  if (isUnconfirmed) {
    return {
      tone: "warning",
      icon: "clock",
      title: "Arquivo enviado",
      description: `Ainda não foi possível confirmar a verificação de "${name}". Consulte a lista de arquivos mais tarde.`,
    };
  }

  // ARQ 01.19, com o texto da DEC-079 q3.
  return {
    tone: "warning",
    icon: "clock",
    title: "Arquivo enviado",
    description: `Estamos conferindo "${name}". Ele aparece em "Ver arquivos" quando for liberado.`,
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
    name: defaultUploadName(file.fileName),
    fileId: null,
    pendingUpload: null,
    sentBytes: 0,
    totalBytes: Number.isFinite(file.sizeBytes) ? file.sizeBytes : null,
    status: UPLOAD_ITEM_STATUS.PENDING,
    error: null,
  });
}

/**
 * Nome sugerido na etapa Detalhes: o do arquivo escolhido, sem a extensão, como
 * nos frames ARQ 01.03 e 01.04 ("Fachada Hotel Batel.jpg" vira "Fachada Hotel
 * Batel"). Um nome que só tem extensão, como ".env", fica como está.
 */
export function defaultUploadName(fileName) {
  const name = String(fileName ?? "").trim();
  const dot = name.lastIndexOf(".");
  return dot > 0 ? name.slice(0, dot).trim() : name;
}

/**
 * Dá às fotos da galeria e da câmera o nome sugerido, que nenhum dos dois
 * seletores traz legível (a câmera devolve um código; a galeria do Android, um
 * número). Mantém a extensão e, quando o nome já está no envio ou se repete na
 * escolha, acrescenta " (2)", " (3)" e assim por diante. `hasSuggestedName`
 * marca o nome como sugerido, para a dica da etapa Detalhes.
 *
 * @param {object[]} files arquivos no formato de `toSelectedDocument`.
 * @param {string} baseName nome sugerido, sem extensão.
 * @param {string[]} takenNames nomes já usados no envio, sem extensão.
 */
export function renamePhotos(files, baseName, takenNames = []) {
  const taken = new Set(takenNames);
  return files.map((file) => {
    let name = baseName;
    for (let copy = 2; taken.has(name); copy += 1) name = `${baseName} (${copy})`;
    taken.add(name);

    const original = String(file.fileName ?? "");
    const dot = original.lastIndexOf(".");
    const extension = dot > 0 ? original.slice(dot) : "";
    return { ...file, fileName: `${name}${extension}`, hasSuggestedName: true };
  });
}

/** Imagem ou não, para o ícone do item (ARQ 01.02: imagem ou documento). */
export function isImageContentType(contentType) {
  return String(contentType ?? "").startsWith("image/");
}

// Grupos dos formatos aceitos, na ordem dos frames ARQ 01.01 e 01.09.
const FORMAT_GROUPS = Object.freeze([
  { key: "image", label: "Imagens", match: (type) => type.startsWith("image/") },
  { key: "audio", label: "Áudios", match: (type) => type.startsWith("audio/") },
  { key: "document", label: "Documentos", match: () => true },
]);

/**
 * Formatos aceitos na finalidade, agrupados em imagens, documentos e áudios,
 * com o maior tamanho de cada grupo (ARQ 01.01 e 01.09; FR-002). Vêm da
 * política de envio, e não de uma lista fixa no aplicativo.
 *
 * @returns {{ key: string, label: string, types: string[], maxSizeBytes: number }[]}
 */
export function acceptedFormatGroups(policy, purpose = FILE_PURPOSES.GENERAL) {
  const groups = new Map();
  for (const type of typesForPurpose(policy, purpose)) {
    const group = FORMAT_GROUPS.find((item) => item.match(type.contentType));
    const current = groups.get(group.key) ?? {
      key: group.key,
      label: group.label,
      types: [],
      maxSizeBytes: 0,
    };
    current.types.push(getContentTypeLabel(type.contentType));
    current.maxSizeBytes = Math.max(current.maxSizeBytes, type.maxSizeBytes ?? 0);
    groups.set(group.key, current);
  }
  // Imagens primeiro, depois documentos e áudios, como no ARQ 01.01.
  return ["image", "document", "audio"].map((key) => groups.get(key)).filter(Boolean);
}

/** Tipos da finalidade, para o filtro do seletor de documentos (pesquisa R11). */
export function acceptedContentTypes(policy, purpose = FILE_PURPOSES.GENERAL) {
  return typesForPurpose(policy, purpose).map((type) => type.contentType);
}

/**
 * Andamento do envio inteiro (ARQ 01.13 e 01.14): bytes enviados e totais,
 * porcentagem inteira e quantos itens já chegaram.
 */
export function uploadTotals(items) {
  let totalBytes = 0;
  let sentBytes = 0;
  let sentCount = 0;
  for (const item of items) {
    const total = Number.isFinite(item.totalBytes) ? item.totalBytes : 0;
    totalBytes += total;
    if (item.fileId) {
      sentBytes += total;
      sentCount += 1;
    } else {
      sentBytes += Math.min(item.sentBytes ?? 0, total);
    }
  }
  return {
    totalBytes,
    sentBytes,
    sentCount,
    percent: totalBytes > 0 ? Math.floor((sentBytes / totalBytes) * 100) : 0,
  };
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
