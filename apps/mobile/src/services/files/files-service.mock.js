import { Asset } from "expo-asset";
import { getMockLatencyMs } from "../../config/env";
import { ApiRequestError } from "../http/errors";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import {
  FILES_PAGE_SIZE,
  MOCK_FILE_IDS,
  MOCK_FILE_REJECTED_PATTERN,
  MOCK_FILE_SEARCH_ERROR,
  MOCK_FILE_UPLOADERS,
  MOCK_FILE_UPLOAD_FAILURE_PATTERN,
  MOCK_SHORT_ACCESS_MS,
  MOCK_UPLOAD_PROGRESS_STEPS,
  buildInitialFiles,
} from "../mocks/fixtures/files-fixtures";
import { buildFolderFiles } from "../mocks/fixtures/folders-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { PERMISSIONS } from "../permissions/permissions-service";
import {
  FILE_CONTENT_TYPES,
  FILE_READ_ACCESS_MS,
  FILE_STATUS,
} from "./file-types";
import {
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
} from "./file-rules";
import { canReadFolderFile, folderDecision, mockFolders } from "./folders-mock-state";
import { readLocalFileSize } from "./local-file";
import { FILE_PURPOSES, limitFor, normalizeUploadPolicy } from "./upload-policy";

// Política do ambiente local, com a varredura simulada configurada: documento na
// biblioteca e no Chat, áudio só no Chat (contrato de Arquivos; ADR-053, item 2).
const IMAGE_LIMIT = 10485760;
const DOCUMENT_LIMIT = 26214400;
const IMAGE_TYPES = [
  FILE_CONTENT_TYPES.JPEG,
  FILE_CONTENT_TYPES.PNG,
  FILE_CONTENT_TYPES.WEBP,
  FILE_CONTENT_TYPES.HEIC,
].map((contentType) => ({ contentType, maxSizeBytes: IMAGE_LIMIT }));
const DOCUMENT_TYPES = [
  FILE_CONTENT_TYPES.PDF,
  FILE_CONTENT_TYPES.DOCX,
  FILE_CONTENT_TYPES.XLSX,
  FILE_CONTENT_TYPES.PPTX,
  FILE_CONTENT_TYPES.TXT,
  FILE_CONTENT_TYPES.CSV,
].map((contentType) => ({ contentType, maxSizeBytes: DOCUMENT_LIMIT }));
export const MOCK_UPLOAD_POLICY = normalizeUploadPolicy({
  purposes: [
    { purpose: FILE_PURPOSES.GENERAL, types: [...IMAGE_TYPES, ...DOCUMENT_TYPES] },
    { purpose: FILE_PURPOSES.PROFILE_PHOTO, types: IMAGE_TYPES },
    { purpose: FILE_PURPOSES.PROPERTY_PHOTO, types: IMAGE_TYPES },
    {
      purpose: FILE_PURPOSES.CHAT_ATTACHMENT,
      types: [
        ...IMAGE_TYPES,
        ...DOCUMENT_TYPES,
        {
          contentType: FILE_CONTENT_TYPES.AUDIO_MP4,
          maxSizeBytes: DOCUMENT_LIMIT,
          maxDurationSeconds: 300,
        },
      ],
    },
  ],
});
const CHAT_ATTACHMENTS_CREATE = "files.chatAttachments.create";

// Conteúdo servido pelos arquivos das fixtures. O Metro precisa enxergar cada
// `require` estaticamente para incluir a imagem no bundle.
const PREVIEW_IMAGES = Object.freeze({
  "headquarters-1": require("../../../assets/images/properties/sede-1.png"),
  "headquarters-2": require("../../../assets/images/properties/sede-2.png"),
  "headquarters-3": require("../../../assets/images/properties/sede-3.png"),
  "headquarters-4": require("../../../assets/images/properties/sede-4.png"),
  "hotel-1": require("../../../assets/images/properties/hotel-1.png"),
  "hotel-2": require("../../../assets/images/properties/hotel-2.png"),
  "hotel-3": require("../../../assets/images/properties/hotel-3.png"),
  "hotel-4": require("../../../assets/images/properties/hotel-4.png"),
  "hotel-5": require("../../../assets/images/properties/hotel-5.png"),
  "hotel-6": require("../../../assets/images/properties/hotel-6.png"),
});

/**
 * Endereço da imagem local servida como conteúdo. `Asset` resolve o módulo no
 * Android, no iOS e na web; o `Image.resolveAssetSource` do React Native não
 * existe no react-native-web. Nos testes o asset não tem endereço, e a URL só
 * precisa existir.
 */
function previewImageUrl(previewKey) {
  try {
    if (previewKey === "manual") {
      return Asset.fromModule(require("../../../assets/mocks/manual-do-colaborador.pdf")).uri;
    }
    return Asset.fromModule(PREVIEW_IMAGES[previewKey]).uri;
  } catch {
    return `mock-asset://${previewKey}`;
  }
}

const UPLOAD_URL_PREFIX = "mock-upload://files/";
// A URL de escrita não tem validade definida no contrato (pendência); o mock
// usa a mesma do acesso de leitura.
const UPLOAD_URL_VALIDITY_MS = FILE_READ_ACCESS_MS;
// A verificação do ADR-023 leva até 15 minutos; no mock ela termina depois de
// 20 vezes a latência configurada (5 s com o padrão de 250 ms).
const VERIFICATION_LATENCY_FACTOR = 20;

// Base da execução atual. Como no restante do mock, nada persiste entre
// execuções do app.
// Os arquivos de pasta (SPEC-002) entram junto com os da biblioteca.
let files = [...buildInitialFiles(), ...buildFolderFiles()];
// Conteúdo recebido de cada arquivo enviado nesta execução: a `uri` local que
// o mock serve como leitura, o instante em que chegou (`sentAt`) e o da
// confirmação (`receivedAt`), quando a verificação começa (SPEC-001, R1). Sem
// confirmação, a rotina de contingência do servidor verifica o arquivo mais
// tarde: no mock, `CONTINGENCY_DELAY_FACTOR` vezes a latência depois da chegada.
let uploadedContent = new Map();
const CONTINGENCY_DELAY_FACTOR = 40;

/** Volta o mock ao estado das fixtures. Usado pelos testes. */
export function resetFilesMock() {
  files = [...buildInitialFiles(), ...buildFolderFiles()];
  uploadedContent = new Map();
  uploadBatchIds = new Map();
}

// Envio de cada arquivo criado, como o servidor grava em `files.upload_batch_id`
// (SPEC-040, D5). Não volta nas respostas.
let uploadBatchIds = new Map();

/** Envio informado na criação do arquivo; só para os testes. */
export function getMockUploadBatchId(fileId) {
  return uploadBatchIds.get(fileId) ?? null;
}

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function validationError(field) {
  return error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", {
    field,
  });
}

function requirePermission(context, permission) {
  if (findPermissionsByRoles(context?.roles).includes(permission)) return;

  throw error(403, "FORBIDDEN", "Você não tem permissão para esta ação.", {
    requiredPermission: permission,
  });
}

function fileNotFound() {
  return error(404, "FILE_NOT_FOUND", "Arquivo não encontrado.");
}

// Respostas da regra de pasta (SPEC-002; ADR-019, segunda exceção do 403).
export function folderAccessDenied(reason = "folderAccess") {
  return error(403, "FOLDER_ACCESS_DENIED", "Você não tem acesso a esta pasta.", { reason });
}

export function folderNotFound() {
  return error(404, "FOLDER_NOT_FOUND", "Pasta não encontrada.");
}

function requireFolderFileAccess(file, context) {
  if (!canReadFolderFile(file, context)) throw folderAccessDenied();
}

/** Arquivo do mock pelo identificador, para as operações de pasta. */
export function findMockFile(fileId) {
  return findFile(fileId);
}

/** Arquivos ainda não removidos da pasta, inclusive os em verificação. */
export function listMockFilesInFolder(folderId) {
  return files.filter((file) => file.folderId === folderId && file.status !== FILE_STATUS.REMOVED);
}

export function setMockFileAccessMode(fileId, accessMode) {
  files = files.map((file) => (file.id === fileId ? Object.freeze({ ...file, accessMode }) : file));
  return findFile(fileId);
}

/** Conclui a verificação dos arquivos cujo prazo simulado já passou. */
function settleVerification(file) {
  const content = uploadedContent.get(file.id);
  if (file.status !== FILE_STATUS.QUARANTINED || !content) return file;

  // Ao menos 1 ms: mesmo sem latência, o envio volta em verificação.
  const verificationMs = Math.max(1, getMockLatencyMs() * VERIFICATION_LATENCY_FACTOR);
  // Sem a confirmação, a verificação começa quando a rotina de contingência passa.
  const startedAt =
    content.receivedAt ??
    content.sentAt + Math.max(1, getMockLatencyMs() * CONTINGENCY_DELAY_FACTOR);
  if (Date.now() - startedAt < verificationMs) return file;

  const settled = Object.freeze({
    ...file,
    status: MOCK_FILE_REJECTED_PATTERN.test(file.name ?? "")
      ? FILE_STATUS.REMOVED
      : FILE_STATUS.RELEASED,
  });
  files = files.map((current) => (current.id === file.id ? settled : current));

  return settled;
}

function findFile(fileId) {
  const file = files.find((current) => current.id === String(fileId ?? ""));
  return file ? settleVerification(file) : null;
}

/** Nome de quem enviou, ou `undefined` quando o Serviço de Usuários não o informa. */
function uploaderName(userId) {
  return MOCK_FILE_UPLOADERS.find((uploader) => uploader.id === userId)?.name;
}

/** Registro como o contrato o devolve, sem os campos internos do mock. */
function present(file) {
  const { previewKey, ...publicFields } = file;
  return publicFields;
}

/** Registro de `getFile` e `searchFiles`, com `uploadedByName` quando houver. */
function presentWithUploader(file) {
  const name = uploaderName(file.uploadedById);
  return { ...present(file), ...(name ? { uploadedByName: name } : {}) };
}

function normalizeSearchValue(value = "") {
  return value
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .trim()
    .toLowerCase();
}

function parseInstant(value, field) {
  if (value === undefined || value === "") return null;

  const instant = Date.parse(value);
  if (Number.isNaN(instant)) throw validationError(field);
  return instant;
}

// `searchFiles`
export async function searchFiles(
  {
    page = 1,
    pageSize = FILES_PAGE_SIZE,
    search = "",
    contentType,
    uploadedById,
    uploadedFrom,
    uploadedTo,
    sortBy = "uploadedAt",
    sortOrder = "desc",
    folderId,
    withoutFolder,
  } = {},
  context,
) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);
  const onlyWithoutFolder = withoutFolder === true || withoutFolder === "true";
  if (folderId && onlyWithoutFolder) throw validationError("withoutFolder");
  if (folderId) {
    const folder = mockFolders.find(folderId);
    if (!folder) throw folderNotFound();
    if (!folderDecision(folder, context).allowed) throw folderAccessDenied();
  }

  const normalizedSearch = normalizeSearchValue(search);
  if (normalizedSearch === MOCK_FILE_SEARCH_ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço indisponível.");
  }

  const from = parseInstant(uploadedFrom, "uploadedFrom");
  const to = parseInstant(uploadedTo, "uploadedTo");
  if (from !== null && to !== null && from >= to) {
    throw validationError("uploadedFrom");
  }

  const matches = files
    .map(settleVerification)
    .filter((file) => {
      const uploadedAt = Date.parse(file.uploadedAt);

      // Só arquivos liberados da biblioteca (`general`) aparecem: fotos e anexos
      // do Chat ficam de fora (contrato; SPEC-001).
      return (
        file.status === FILE_STATUS.RELEASED &&
        file.purpose === "general" &&
        (folderId ? file.folderId === folderId : !onlyWithoutFolder || !file.folderId) &&
        canReadFolderFile(file, context) &&
        (!normalizedSearch ||
          normalizeSearchValue(file.name).includes(normalizedSearch)) &&
        (!contentType || file.contentType === contentType) &&
        (!uploadedById || file.uploadedById === uploadedById) &&
        (from === null || uploadedAt >= from) &&
        (to === null || uploadedAt < to)
      );
    })
    .sort((first, second) => {
      const direction = sortOrder === "asc" ? 1 : -1;
      if (sortBy === "name") {
        return direction * (first.name ?? "").localeCompare(second.name ?? "");
      }
      return direction * (Date.parse(first.uploadedAt) - Date.parse(second.uploadedAt));
    });

  const totalItems = matches.length;
  const totalPages = Math.max(1, Math.ceil(totalItems / pageSize));
  // Página além da última devolve a última, como no contrato.
  const safePage = Math.min(Math.max(page, 1), totalPages);
  const start = (safePage - 1) * pageSize;

  return {
    items: matches.slice(start, start + pageSize).map(presentWithUploader),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

// `getFile`: responde em qualquer situação, inclusive `quarantined` e `removed`.
export async function getFile(fileId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);

  const file = findFile(fileId);
  if (!file) throw fileNotFound();
  requireFolderFileAccess(file, context);

  return presentWithUploader(file);
}

// `getFilePreviewUrl`
export async function getFilePreviewUrl(fileId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);

  if (fileId === MOCK_FILE_IDS.LOAD_ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço indisponível.");
  }

  const file = findFile(fileId);
  if (!file || file.status === FILE_STATUS.REMOVED) throw fileNotFound();
  // A regra de pasta vem antes da quarentena, como no servidor (SPEC-002).
  requireFolderFileAccess(file, context);
  if (file.status === FILE_STATUS.QUARANTINED) {
    throw error(409, "FILE_IN_QUARANTINE", "O arquivo ainda está em verificação.");
  }

  const validityMs =
    fileId === MOCK_FILE_IDS.SHORT_ACCESS ? MOCK_SHORT_ACCESS_MS : FILE_READ_ACCESS_MS;
  const url = uploadedContent.get(file.id)?.uri ?? previewImageUrl(file.previewKey);

  return { url, expiresAt: new Date(Date.now() + validityMs).toISOString() };
}

// `getFileUploadPolicy`
export async function getFileUploadPolicy() {
  await mockLatency();
  return MOCK_UPLOAD_POLICY;
}

function requireCreatePermission(context, purpose) {
  requirePermission(
    context,
    purpose === FILE_PURPOSES.CHAT_ATTACHMENT ? CHAT_ATTACHMENTS_CREATE : PERMISSIONS.FILES_CREATE,
  );
}

function uploadUrlFor(fileId, now = Date.now()) {
  return {
    uploadUrl: `${UPLOAD_URL_PREFIX}${fileId}`,
    uploadUrlExpiresAt: new Date(now + UPLOAD_URL_VALIDITY_MS).toISOString(),
  };
}

// `createFile`: permissão da finalidade antes da política, como no servidor.
export async function createFile(
  { name, contentType, sizeBytes, purpose = FILE_PURPOSES.GENERAL, folderId, uploadBatchId } = {},
  context,
) {
  await mockLatency();
  if (!Object.values(FILE_PURPOSES).includes(purpose)) throw validationError("purpose");
  // Identificador opcional do envio, gerado pelo aplicativo (SPEC-040, D5).
  if (uploadBatchId !== undefined && (typeof uploadBatchId !== "string" || !uploadBatchId)) {
    throw validationError("uploadBatchId");
  }
  requireCreatePermission(context, purpose);
  // Pasta de destino só na biblioteca, com acesso à pasta (SPEC-002, FR-021).
  if (folderId !== undefined) {
    const folder = mockFolders.find(folderId);
    if (purpose !== FILE_PURPOSES.GENERAL || !folder) throw validationError("folderId");
    if (!folderDecision(folder, context).allowed) throw folderAccessDenied();
  }

  if (name !== undefined && (typeof name !== "string" || !name.trim())) {
    throw validationError("name");
  }
  const limit = limitFor(MOCK_UPLOAD_POLICY, purpose, contentType);
  if (!limit) throw validationError("contentType");
  if (!Number.isInteger(sizeBytes) || sizeBytes < 1 || sizeBytes > limit.maxSizeBytes) {
    throw validationError("sizeBytes");
  }
  // O nome é obrigatório na biblioteca (SPEC-001, T4).
  if (purpose === FILE_PURPOSES.GENERAL && name === undefined) throw validationError("name");

  const now = Date.now();
  const file = Object.freeze({
    id: `file-envio-${now}-${files.length}`,
    name,
    contentType,
    purpose,
    status: FILE_STATUS.QUARANTINED,
    sizeBytes,
    uploadedById: context?.userId ?? MOCK_FILE_UPLOADERS[0].id,
    uploadedAt: new Date(now).toISOString(),
    ...(folderId !== undefined ? { folderId, accessMode: "folder" } : {}),
  });
  files = [file, ...files];
  if (uploadBatchId) uploadBatchIds.set(file.id, uploadBatchId);

  return { fileId: file.id, status: file.status, ...uploadUrlFor(file.id, now) };
}

// Tamanho do arquivo antes do `createFile`. No mock, vale o informado pelo
// seletor; sem ele, o próprio arquivo o informa, como na API.
export async function readFileSize({ uri, sizeBytes }) {
  if (Number.isFinite(sizeBytes)) return sizeBytes;
  return readLocalFileSize(uri);
}

/**
 * Envio do conteúdo pela URL assinada, com o andamento simulado em passos
 * (FR-008). Um nome com `falha-envio` cai depois de metade dos bytes. Só registra
 * a `uri` local, que o mock serve como leitura depois da liberação.
 */
export async function sendFileContent({ uploadUrl, uri, sizeBytes, onProgress, signal } = {}) {
  const fileId = String(uploadUrl ?? "").replace(UPLOAD_URL_PREFIX, "");
  const file = files.find((current) => current.id === fileId);
  if (!file) {
    await mockLatency();
    throw error(403, "FILE_UPLOAD_FAILED", "URL de envio inválida.");
  }

  const totalBytes = Number.isFinite(sizeBytes) && sizeBytes > 0 ? sizeBytes : 1;
  const fails = MOCK_FILE_UPLOAD_FAILURE_PATTERN.test(file.name ?? "");
  for (let step = 1; step <= MOCK_UPLOAD_PROGRESS_STEPS; step += 1) {
    await mockLatency();
    if (signal?.aborted) throw error(0, "UPLOAD_CANCELED", "Envio cancelado.");
    if (fails && step > MOCK_UPLOAD_PROGRESS_STEPS / 2) {
      throw error(0, "NETWORK_ERROR", "Não foi possível enviar o conteúdo.");
    }
    onProgress?.({
      sentBytes: Math.round((totalBytes * step) / MOCK_UPLOAD_PROGRESS_STEPS),
      totalBytes,
    });
  }

  uploadedContent.set(fileId, { uri, sentAt: Date.now(), receivedAt: null });
}

// `completeFileUpload`: só quem criou o registro; sem o conteúdo, 409.
export async function completeFileUpload(fileId, context) {
  await mockLatency();

  const current = files.find((file) => file.id === String(fileId ?? ""));
  if (!current) throw fileNotFound();
  requireCreatePermission(context, current.purpose);
  if (context?.userId && current.uploadedById !== context.userId) {
    throw error(403, "FORBIDDEN", "Você não tem permissão para esta ação.", {
      requiredPermission: PERMISSIONS.FILES_CREATE,
    });
  }

  const content = uploadedContent.get(current.id);
  if (current.status === FILE_STATUS.QUARANTINED && !content) {
    throw error(409, "FILE_CONTENT_NOT_RECEIVED", "O conteúdo do arquivo ainda não foi recebido.");
  }
  if (content && !content.receivedAt) {
    uploadedContent.set(current.id, { ...content, receivedAt: Date.now() });
  }

  return present(findFile(current.id));
}

// `renewFileUploadUrl`: nova URL para o mesmo registro, enquanto aguarda o conteúdo.
export async function renewFileUploadUrl(fileId, context) {
  await mockLatency();

  const current = files.find((file) => file.id === String(fileId ?? ""));
  if (!current) throw fileNotFound();
  requireCreatePermission(context, current.purpose);
  if (current.status !== FILE_STATUS.QUARANTINED || uploadedContent.get(current.id)?.receivedAt) {
    throw error(409, "FILE_UPLOAD_CLOSED", "O envio deste arquivo já foi encerrado.");
  }

  return { fileId: current.id, status: current.status, ...uploadUrlFor(current.id) };
}

// `getFileUploaderOptions`: quem enviou arquivos liberados da biblioteca, do envio
// mais recente para o mais antigo.
export async function getFileUploaderOptions({ page = 1, pageSize = 100 } = {}, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);

  const ids = [
    ...new Set(
      files
        .map(settleVerification)
        .filter((file) => file.status === FILE_STATUS.RELEASED && file.purpose === "general")
        .sort((first, second) => Date.parse(second.uploadedAt) - Date.parse(first.uploadedAt))
        .map((file) => file.uploadedById),
    ),
  ];
  const items = ids.map((id) => {
    const name = uploaderName(id);
    return name ? { id, name } : { id };
  });
  const totalPages = Math.max(1, Math.ceil(items.length / pageSize));
  const start = (Math.min(page, totalPages) - 1) * pageSize;

  return {
    items: items.slice(start, start + pageSize),
    pagination: { page: Math.min(page, totalPages), pageSize, totalItems: items.length, totalPages },
  };
}

// `getFileReadUrls`: só os liberados que a pessoa pode ler; os demais ficam de fora.
// A foto de perfil vai a qualquer pessoa autenticada (SPEC-001, FR-022); o mock não
// guarda o vínculo de perfil, e toda foto liberada conta como vigente.
function isReadableInBatch(file, context, canReadLibrary) {
  if (file.purpose === "general") return canReadLibrary;
  if (!context?.userId) return false;
  return file.purpose === "profilePhoto" || file.uploadedById === context.userId;
}

export async function getFileReadUrls(fileIds, context) {
  await mockLatency();
  if (!Array.isArray(fileIds) || fileIds.length < 1 || fileIds.length > 100) {
    throw validationError("fileIds");
  }

  const canReadLibrary = findPermissionsByRoles(context?.roles).includes(PERMISSIONS.FILES_READ);
  const expiresAt = new Date(Date.now() + FILE_READ_ACCESS_MS).toISOString();

  return [...new Set(fileIds)]
    .map((fileId) => findFile(fileId))
    .filter(
      (file) =>
        file &&
        file.status === FILE_STATUS.RELEASED &&
        isReadableInBatch(file, context, canReadLibrary),
    )
    .map((file) => ({
      fileId: file.id,
      url: uploadedContent.get(file.id)?.uri ?? previewImageUrl(file.previewKey),
      expiresAt,
    }));
}

// Arquivos "enviados" na execução atual: `fileId` -> URI local. Não há
// armazenamento nem quarentena; o mock de propriedades usa este registro para
// devolver a `photoUrl` de uma foto recém-enviada.
const uploadedFiles = new Map();

/** Mesmas recusas do `createFile` real: tipo e tamanho (ADR-015). */
// Sem tipo ou tamanho informados, o mock assume uma imagem pequena: a API real
// os lê do próprio arquivo.
export async function uploadImage({
  uri,
  contentType: informedType,
  sizeBytes: informedSize,
  purpose = FILE_PURPOSES.GENERAL,
}) {
  await mockLatency();

  const contentType = informedType || "image/jpeg";
  const sizeBytes = informedSize ?? 1;

  if (!Object.values(FILE_PURPOSES).includes(purpose)) throw validationError("purpose");
  if (!isAcceptedImageContentType(contentType)) {
    throw validationError("contentType");
  }

  if (!Number.isFinite(sizeBytes) || sizeBytes < 1 || sizeBytes > FILE_MAX_SIZE_BYTES) {
    throw validationError("sizeBytes");
  }

  const fileId = `file-upload-${uploadedFiles.size + 1}`;
  uploadedFiles.set(fileId, uri);

  return { fileId };
}

/** URI local de um arquivo enviado nesta execução, ou `null`. */
export function findMockUploadedFileUri(fileId) {
  return uploadedFiles.get(fileId) ?? null;
}

/**
 * SPEC-029: o anexo do Chat no mock do Serviço de Arquivos, como o Chat o
 * consulta pelo resumo interno (`getFileSummary`): `{ id, name, purpose,
 * contentType, sizeBytes, status, uploadedById }`, com a verificação simulada
 * já aplicada, ou `null`. `readUrl` traz o conteúdo enviado nesta execução, só
 * com o arquivo liberado.
 */
export function mockChatAttachmentFile(fileId) {
  const file = findFile(fileId);
  if (!file) return null;

  return {
    id: file.id,
    name: file.name,
    purpose: file.purpose,
    contentType: file.contentType,
    sizeBytes: file.sizeBytes,
    status: file.status,
    uploadedById: file.uploadedById,
    readUrl:
      file.status === FILE_STATUS.RELEASED
        ? (uploadedContent.get(file.id)?.uri ?? previewImageUrl(file.previewKey))
        : null,
  };
}
