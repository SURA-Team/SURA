import { formatFileSize, getContentTypeLabel } from "./file-presentation";
import { MAX_UPLOAD_ITEMS } from "./file-upload-model";

// Textos do envio de arquivo, a partir dos frames ARQ 01 (SPEC-001). Os que
// variam com a quantidade e com a política são montados aqui; os que não
// aparecem num frame estão marcados como propostos.

/** "a", "a e b", "a, b e c". */
export function joinList(parts, conjunction = "e") {
  if (parts.length <= 1) return parts.join("");
  return `${parts.slice(0, -1).join(", ")} ${conjunction} ${parts[parts.length - 1]}`;
}

function quoted(names) {
  return joinList(names.map((name) => `"${name}"`));
}

/** "JPEG · 2,4 MB", ou só o tipo quando o tamanho é desconhecido (ARQ 01.02). */
export function fileItemMeta(file) {
  const type = getContentTypeLabel(file.contentType);
  return Number.isFinite(file.sizeBytes) ? `${type} · ${formatFileSize(file.sizeBytes)}` : type;
}

/** "1 arquivo", "3 arquivos". */
export function filesCount(count) {
  return `${count} ${count === 1 ? "arquivo" : "arquivos"}`;
}

/** Linhas de "Formatos aceitos" (ARQ 01.01; FR-002), a partir da política. */
export function acceptedFormatLines(groups) {
  return [
    ...groups.map(
      (group) =>
        `${group.label}: ${joinList(group.types)}, até ${formatFileSize(group.maxSizeBytes)}`,
    ),
    `Você pode escolher até ${MAX_UPLOAD_ITEMS} arquivos de uma vez`,
    "Use nomes claros para facilitar a busca",
  ];
}

/** Recusa por tipo, sem nenhum arquivo aceito na escolha (ARQ 01.08). */
export function typeRejectionAlert(names, groups) {
  const accepted = joinList(
    groups.map((group) => group.label.toLowerCase()),
    "ou",
  );
  const subject =
    names.length === 1
      ? `O arquivo ${quoted(names)} não é de um tipo aceito.`
      : `Os arquivos ${quoted(names)} não são de um tipo aceito.`;
  return {
    title: "Tipo de arquivo não aceito",
    description: `${subject} Envie ${accepted} dos formatos abaixo.`,
  };
}

/**
 * Limites por grupo, do maior para o menor, como no ARQ 01.09: "Documentos
 * podem ter até 25 MB, e imagens, até 10 MB."
 */
export function sizeLimitsSentence(groups) {
  const sorted = [...groups].sort((a, b) => b.maxSizeBytes - a.maxSizeBytes);
  const parts = sorted.map((group, index) =>
    index === 0
      ? `${group.label} podem ter até ${formatFileSize(group.maxSizeBytes)}`
      : `${group.label.toLowerCase()}, até ${formatFileSize(group.maxSizeBytes)}`,
  );
  if (parts.length <= 1) return `${parts.join("")}.`;
  return `${parts.slice(0, -1).join(", ")}, e ${parts[parts.length - 1]}.`;
}

/** Recusa por tamanho, sem nenhum arquivo aceito na escolha (ARQ 01.09). */
export function sizeRejectionAlert(files, groups) {
  const subject =
    files.length === 1
      ? `O arquivo "${files[0].fileName}" tem ${formatFileSize(files[0].sizeBytes)}.`
      : `Os arquivos ${quoted(files.map((file) => file.fileName))} passam do tamanho máximo.`;
  return {
    title: "Arquivo acima do tamanho máximo",
    description: `${subject} ${sizeLimitsSentence(groups)}`,
  };
}

/**
 * Parte da escolha fica de fora e o resto segue (ARQ 01.12). O frame mostra um
 * arquivo de tipo não aceito; o texto para o tamanho e para vários recusados
 * é proposto, no mesmo padrão.
 *
 * @param {{ name: string, kind: "type" | "size" }[]} rejected
 * @param {number} acceptedCount
 */
export function partialRejectionWarning(rejected, acceptedCount) {
  const names = quoted(rejected.map((item) => item.name));
  const kinds = new Set(rejected.map((item) => item.kind));
  const single = rejected.length === 1;
  let reason;
  if (kinds.size > 1) reason = single ? "não pode ser enviado" : "não podem ser enviados";
  else if (kinds.has("size")) reason = single ? "passa do tamanho máximo" : "passam do tamanho máximo";
  else reason = single ? "não é de um tipo aceito" : "não são de um tipo aceito";

  const rest =
    acceptedCount === 1 ? "O outro arquivo segue." : `Os outros ${acceptedCount} arquivos seguem.`;
  return `${names} ${reason} e ${single ? "fica" : "ficam"} de fora. ${rest}`;
}

/** Detalhe do arquivo recusado na lista (ARQ 01.12). */
export function rejectedItemDetail(kind) {
  return kind === "size"
    ? "Acima do tamanho máximo · não será enviado"
    : "Tipo não aceito · não será enviado";
}

/** Aviso do limite de arquivos (ARQ 01.34; `DEC-079` q1). */
export const LIMIT_WARNING = `Você pode enviar até ${MAX_UPLOAD_ITEMS} arquivos por vez. Ficaram os ${MAX_UPLOAD_ITEMS} primeiros que você escolheu.`;

/**
 * Folha com a origem dos arquivos (T040). Sem frame: textos propostos, no padrão
 * da folha de imagem da foto da propriedade.
 */
export const FILE_SOURCE_SHEET_TEXTS = Object.freeze({
  title: "Adicionar arquivos",
  library: "Escolher da galeria",
  files: "Escolher arquivos",
  camera: "Tirar foto",
  cancel: "Cancelar",
  dismiss: "Fechar opções de arquivo",
});

/**
 * Nome sugerido das fotos da galeria e da câmera, com a data e a hora da
 * escolha: "Foto de 11/12/2026 16:59".
 */
export function photoName(date) {
  const pad = (value) => String(value).padStart(2, "0");
  const day = `${pad(date.getDate())}/${pad(date.getMonth() + 1)}/${date.getFullYear()}`;
  return `Foto de ${day} ${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

/**
 * Dica do nome na etapa Detalhes (ARQ 01.03). Para a foto da galeria ou da
 * câmera, o nome é sugerido, e não vem do arquivo.
 */
export function nameHint(file) {
  return file.hasSuggestedName
    ? "Sugerimos um nome com a data e a hora. Você pode mudar."
    : "Usamos o nome do arquivo escolhido. Você pode mudar.";
}

/** Câmera sem permissão (proposto, como na foto da propriedade). */
export const CAMERA_PERMISSION_ERROR =
  "Permita o acesso à câmera nas configurações do aparelho para tirar a foto.";

/** Falha ao abrir um seletor (proposto). */
export const PICKER_ERROR = "Não foi possível abrir os arquivos. Tente novamente.";

/** Sem arquivo escolhido (ARQ 01.07). */
export const MISSING_FILE_ERROR = "Selecione um arquivo.";

/** Nome recusado pela conferência ou pelo servidor (ARQ 01.10). */
export const FILE_NAME_ERROR = "Revise o nome do arquivo.";

/** Recusa do servidor sem campo identificado (ARQ 01.11). */
export const GENERIC_VALIDATION_ERROR = "Revise os dados do arquivo e tente novamente.";

/** Botão principal da etapa Arquivo (ARQ 01.01, 01.12 e 01.34). */
export function fileStepContinueLabel({ acceptedCount, hasRejected, limitExceeded }) {
  if (limitExceeded) return `Continuar com ${acceptedCount}`;
  if (hasRejected) return `Continuar com ${filesCount(acceptedCount)}`;
  return "Continuar: Detalhes";
}

/** Botão de envio da Revisão (ARQ 01.05 e 01.06). */
export function sendLabel(count) {
  return count === 1 ? "Enviar arquivo" : `Enviar ${count} arquivos`;
}

/** Envio com parte dos arquivos sem chegar (ARQ 01.16). */
export function partialFailureAlert(failedCount, total) {
  const sent = total - failedCount;
  const failedText =
    failedCount === 1
      ? `${failedCount} de ${total} arquivos não foi enviado.`
      : `${failedCount} de ${total} arquivos não foram enviados.`;
  let sentText = "";
  if (sent === 1) sentText = " O outro foi enviado e está em verificação.";
  else if (sent > 1) sentText = ` Os outros ${sent} foram enviados e estão em verificação.`;
  return { title: "Envio incompleto", description: `${failedText}${sentText}` };
}

/** Falha do envio de um arquivo só (ARQ 01.15). */
export const SINGLE_FAILURE_ALERT = Object.freeze({
  title: "Não foi possível enviar o arquivo",
  description: "Confira sua internet e tente novamente. O que você preencheu continua aqui.",
});

/**
 * Promessa do aviso no resultado do envio, de volta com as notificações
 * (SPEC-040, FR-016; DEC-065 q1).
 */
export const NOTIFICATION_PROMISE = "Você será avisado nas notificações quando o arquivo for liberado.";

/** Detalhe do item que falhou na lista (ARQ 01.16). */
export const FAILED_ITEM_DETAIL = "Não foi possível enviar. O que você preencheu continua aqui.";
