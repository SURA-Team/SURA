import { Platform } from "react-native";
import {
  CHAT_ALBUM_MAX_IMAGES,
  CHAT_AUDIO_MAX_SECONDS,
  MESSAGE_ATTACHMENT_STATUS,
  MESSAGE_ATTACHMENT_TYPE,
} from "@/services/chat/chat-types";
import { MESSAGE_KIND } from "@/services/chat/message-change-types";
import { FILE_PURPOSES, limitFor, typesForPurpose } from "@/services/files/files-service";
import { formatFileSize, getContentTypeLabel } from "@/features/files/file-presentation";

// Anexos do Chat no aplicativo (SPEC-029, T028; pesquisa, R3 e R8): o que o
// ambiente aceita, as regras locais de resposta rápida (tipo, tamanho e
// quantidade), os estados do anexo e os textos dos frames CHAT 29.01 a 29.14.
//
// As regras valem no servidor (constituição, princípio VIII): o Serviço de
// Arquivos recusa o tipo e o tamanho na criação, e o Chat confere de novo no
// envio. Aqui elas só evitam enviar o que seria recusado.

// --- Textos dos frames -----------------------------------------------------------

/** Folha "Anexar" (CHAT 29.01). */
export const ATTACH_SHEET_TITLE = "Anexar";
export const ATTACH_SOON_LABEL = "Em breve";
/** Rodapé da folha com documento e áudio indisponíveis (CHAT 29.01; cenário 3.1). */
export const ATTACH_SOON_NOTE = "Documentos e áudio chegam em breve.";

export const ATTACH_OPTION = Object.freeze({
  CAMERA: "camera",
  GALLERY: "gallery",
  DOCUMENT: "document",
  AUDIO: "audio",
});

const OPTION_TEXTS = Object.freeze({
  [ATTACH_OPTION.CAMERA]: { title: "Câmera", description: "Tirar uma foto agora", icon: "camera-phosphor" },
  [ATTACH_OPTION.GALLERY]: { title: "Galeria", description: "Até 10 imagens de uma vez", icon: "image" },
  [ATTACH_OPTION.DOCUMENT]: {
    title: "Documento",
    description: "PDF, DOCX, XLSX, PPTX, TXT ou CSV até 25 MB",
    icon: "file-text",
  },
  [ATTACH_OPTION.AUDIO]: { title: "Áudio", description: "Gravação de até 5 minutos", icon: "mic" },
});

/** Prévia antes do envio (CHAT 29.02 e 29.03). */
export const CAPTION_PLACEHOLDER = "Adicione uma legenda…";

/** "Enviar para Ana Souza" (CHAT 29.02 e 29.03). */
export function previewTitleOf(conversationTitle) {
  return `Enviar para ${conversationTitle}`;
}

/** "4 de 10 imagens selecionadas" (CHAT 29.03). */
export function albumCountText(count) {
  return `${count} de ${CHAT_ALBUM_MAX_IMAGES} imagens selecionadas`;
}

/** "Enviando… 64%" (CHAT 29.04). */
export function sendingProgressText(fraction) {
  return `Enviando… ${Math.round(Math.min(1, Math.max(0, fraction)) * 100)}%`;
}

/** Imagem em verificação (CHAT 29.05). */
export const VERIFYING_TITLE = "Em verificação";
export const VERIFYING_DESCRIPTION = "Fica disponível em instantes";

/** Erros abaixo do balão (CHAT 29.07). */
export const ATTACHMENT_ERROR_TEXT = Object.freeze({
  TYPE: "Tipo de arquivo não aceito",
  REJECTED: "Recusado na verificação de segurança",
});

/** "Acima de 25 MB" (CHAT 29.07), pelo limite do tipo na política. */
export function sizeErrorText(maxSizeBytes) {
  return `Acima de ${formatFileSize(maxSizeBytes)}`;
}

/** Sem conexão (CHAT 29.14). */
export const ATTACH_OFFLINE_NOTICE =
  "Sem internet. Não dá para anexar agora. Os anexos já carregados continuam aqui.";

/** Sem permissão (CHAT 29.12 e 29.13). */
export const PERMISSION_TEXTS = Object.freeze({
  camera: {
    icon: "camera-phosphor",
    title: "Permita o acesso à câmera",
    description:
      "Para enviar fotos, libere a câmera e a galeria para o S.U.R.A.: Ajustes do celular › S.U.R.A. › Câmera e Fotos.",
  },
  microphone: {
    icon: "mic",
    title: "Permita o acesso ao microfone",
    description:
      "Para gravar áudio, libere o microfone para o S.U.R.A.: Ajustes do celular › S.U.R.A. › Microfone.",
  },
});
export const OPEN_SETTINGS_LABEL = "Abrir ajustes do celular";
export const NOT_NOW_LABEL = "Agora não";

/** Gravação (CHAT 29.09 e 29.11). */
export const RECORDING_CANCEL_HINT = "‹ Deslize para cancelar";
export const RECORDING_LIMIT_NOTICE = "A gravação parou em 5:00, o limite do Chat.";

// --- Política do ambiente -------------------------------------------------------

const IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/heic", "image/webp"]);
const DOCUMENT_TYPES = new Set([
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
  "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
  "application/vnd.openxmlformats-officedocument.presentationml.presentation",
  "text/plain",
  "text/csv",
]);
/** O formato que o gravador do aplicativo produz (AAC em MPEG-4; ADR-053). */
export const AUDIO_CONTENT_TYPE = "audio/mp4";

const TYPES_BY_KIND = Object.freeze({
  [MESSAGE_ATTACHMENT_TYPE.IMAGE]: IMAGE_TYPES,
  [MESSAGE_ATTACHMENT_TYPE.DOCUMENT]: DOCUMENT_TYPES,
  [MESSAGE_ATTACHMENT_TYPE.AUDIO]: new Set([AUDIO_CONTENT_TYPE]),
});

/** Os tipos de `chatAttachment` que o ambiente aceita, de um `kind`. */
export function acceptedTypesOf(policy, kind) {
  return typesForPurpose(policy, FILE_PURPOSES.CHAT_ATTACHMENT).filter((type) =>
    TYPES_BY_KIND[kind].has(type.contentType),
  );
}

/**
 * Gravar áudio só no Android e no iOS: na web, a opção não aparece, e o áudio
 * recebido só toca (plano, pendência 6 da PO, com a recomendação).
 */
export function canRecordOnThisDevice(platform = Platform.OS) {
  return platform === "android" || platform === "ios";
}

/**
 * As opções da folha "Anexar" (CHAT 29.01), na ordem do frame. Documento e
 * áudio ficam "Em breve" onde o ambiente não os aceita (`getFileUploadPolicy`
 * para `chatAttachment`; ADR-053; cenários 2.1 e 3.1). Sem a política, só
 * imagem, que todo ambiente aceita.
 *
 * @returns {{ options: { id: string, title: string, description: string,
 *   icon: string, available: boolean }[], showsSoonNote: boolean }}
 */
export function attachOptionsOf(policy, { platform = Platform.OS } = {}) {
  const imagesAvailable = acceptedTypesOf(policy, MESSAGE_ATTACHMENT_TYPE.IMAGE).length > 0;
  const documentsAvailable = acceptedTypesOf(policy, MESSAGE_ATTACHMENT_TYPE.DOCUMENT).length > 0;
  const audioAvailable = acceptedTypesOf(policy, MESSAGE_ATTACHMENT_TYPE.AUDIO).length > 0;
  const availability = {
    [ATTACH_OPTION.CAMERA]: imagesAvailable && platform !== "web",
    [ATTACH_OPTION.GALLERY]: imagesAvailable,
    [ATTACH_OPTION.DOCUMENT]: documentsAvailable,
    [ATTACH_OPTION.AUDIO]: audioAvailable,
  };
  const ids = [ATTACH_OPTION.CAMERA, ATTACH_OPTION.GALLERY, ATTACH_OPTION.DOCUMENT, ATTACH_OPTION.AUDIO].filter(
    // Na web, sem câmera do sistema nem gravação (pendência 6 da PO).
    (id) => platform !== "web" || (id !== ATTACH_OPTION.CAMERA && id !== ATTACH_OPTION.AUDIO),
  );

  return {
    options: ids.map((id) => ({ id, ...OPTION_TEXTS[id], available: availability[id] })),
    // O frame só tem o texto para os dois indisponíveis juntos.
    showsSoonNote: !documentsAvailable && !audioAvailable,
  };
}

// --- Regras locais ---------------------------------------------------------------

export const ATTACHMENT_REJECTION = Object.freeze({
  TYPE: "type",
  SIZE: "size",
});

/**
 * Recusa local do arquivo escolhido, antes de enviar (pesquisa, R8): `null`
 * quando o ambiente aceita o tipo no `kind` e o tamanho cabe no limite, ou
 * `{ reason, text }` com o texto do CHAT 29.07. Tamanho desconhecido passa: o
 * servidor confere.
 */
export function localRejectionOf(file, policy, kind) {
  const limit = TYPES_BY_KIND[kind]?.has(file.contentType)
    ? limitFor(policy, FILE_PURPOSES.CHAT_ATTACHMENT, file.contentType)
    : null;
  if (!limit) return { reason: ATTACHMENT_REJECTION.TYPE, text: ATTACHMENT_ERROR_TEXT.TYPE };
  if (Number.isFinite(file.sizeBytes) && file.sizeBytes > limit.maxSizeBytes) {
    return { reason: ATTACHMENT_REJECTION.SIZE, text: sizeErrorText(limit.maxSizeBytes) };
  }

  return null;
}

/** As imagens que cabem no álbum: no máximo 10 (FR-001; cenário 1.9). */
export function albumOf(images) {
  return images.slice(0, CHAT_ALBUM_MAX_IMAGES);
}

/** Vagas que restam no álbum, ao menos 1 para o seletor (o 0 o deixaria sem limite). */
export function remainingAlbumSlots(count) {
  return Math.max(1, CHAT_ALBUM_MAX_IMAGES - count);
}

// --- Apresentação ----------------------------------------------------------------

/** "IMG_2041.jpg · 2,4 MB" (CHAT 29.02). */
export function previewFileLine(file) {
  const size = Number.isFinite(file?.sizeBytes) ? formatFileSize(file.sizeBytes) : null;
  return [file?.name, size].filter(Boolean).join(" · ");
}

/** "PDF · 1,2 MB" (CHAT 29.06 e 29.07). */
export function documentMetaOf(attachment) {
  const type = getContentTypeLabel(attachment.contentType);
  return Number.isFinite(attachment.sizeBytes) ? `${type} · ${formatFileSize(attachment.sizeBytes)}` : type;
}

/** "1:12" (CHAT 29.06, 29.09 a 29.11). */
export function formatDuration(totalSeconds) {
  const seconds = Math.max(0, Math.floor(Number(totalSeconds) || 0));
  return `${Math.floor(seconds / 60)}:${String(seconds % 60).padStart(2, "0")}`;
}

/** "/ 5:00" (CHAT 29.09). */
export const RECORDING_LIMIT_LABEL = `/ ${formatDuration(CHAT_AUDIO_MAX_SECONDS)}`;

/** A mensagem é de anexo (`image`, `document` ou `audio`). */
export function isAttachmentMessage(message) {
  const kind = message?.kind;
  return kind === MESSAGE_KIND.IMAGE || kind === MESSAGE_KIND.DOCUMENT || kind === MESSAGE_KIND.AUDIO;
}

/** Os anexos que a mensagem traz, na ordem do servidor. */
export function attachmentsOf(message) {
  return Array.isArray(message?.attachments) ? message.attachments : [];
}

/** O anexo está em verificação (CHAT 29.05) ou reprovado (CHAT 29.07, só para o autor). */
export function isVerifying(attachment) {
  return attachment?.status === MESSAGE_ATTACHMENT_STATUS.VERIFYING;
}

export function isRejected(attachment) {
  return attachment?.status === MESSAGE_ATTACHMENT_STATUS.REJECTED;
}

/** Fração enviada dos anexos ainda não confirmados, pela soma dos bytes (CHAT 29.04). */
export function uploadFractionOf(items = []) {
  const total = items.reduce((sum, item) => sum + (item.totalBytes || item.sizeBytes || 0), 0);
  if (total <= 0) return 0;
  const sent = items.reduce(
    (sum, item) => sum + (item.fileId ? item.totalBytes || item.sizeBytes || 0 : item.sentBytes || 0),
    0,
  );

  return sent / total;
}

/** O nome do arquivo para o leitor de tela, sem o caminho. */
export function spokenAttachmentOf(message) {
  const items = attachmentsOf(message);
  if (message?.kind === MESSAGE_KIND.DOCUMENT) return items[0]?.name ?? OPTION_TEXTS[ATTACH_OPTION.DOCUMENT].title;
  if (message?.kind === MESSAGE_KIND.AUDIO) {
    return `${OPTION_TEXTS[ATTACH_OPTION.AUDIO].title} ${formatDuration(items[0]?.durationSeconds)}`;
  }

  return items.length > 1 ? `${items.length} imagens` : "Imagem";
}
