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
  buildInitialFiles,
} from "../mocks/fixtures/files-fixtures";
import { mockLatency } from "../mocks/mock-latency";
import { PERMISSIONS } from "../permissions/permissions-service";
import {
  FILE_MAX_BYTES,
  FILE_READ_ACCESS_MS,
  FILE_STATUS,
  isAcceptedContentType,
} from "./file-types";
import {
  FILE_MAX_SIZE_BYTES,
  isAcceptedImageContentType,
} from "./file-rules";
import { readLocalFileSize } from "./local-file";
import { localFileReadError } from "./local-file-error";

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
let files = buildInitialFiles();
// Conteúdo recebido de cada arquivo enviado nesta execução: a `uri` local que
// o mock serve como leitura e o instante em que chegou.
let uploadedContent = new Map();

/** Volta o mock ao estado das fixtures. Usado pelos testes. */
export function resetFilesMock() {
  files = buildInitialFiles();
  uploadedContent = new Map();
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

/** Conclui a verificação dos arquivos cujo prazo simulado já passou. */
function settleVerification(file) {
  const content = uploadedContent.get(file.id);
  if (file.status !== FILE_STATUS.QUARANTINED || !content) return file;

  // Ao menos 1 ms: mesmo sem latência, o envio volta em verificação.
  const verificationMs = Math.max(1, getMockLatencyMs() * VERIFICATION_LATENCY_FACTOR);
  if (Date.now() - content.receivedAt < verificationMs) return file;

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

/** Registro como o contrato o devolve, sem os campos internos do mock. */
function present(file) {
  const { previewKey, ...publicFields } = file;
  return publicFields;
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
  } = {},
  context,
) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);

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

      // Removidos e fotos de perfil nunca aparecem (contrato). Em verificação
      // também ficam de fora até a decisão pendente na TASK-ARQ-004.
      return (
        file.status === FILE_STATUS.RELEASED &&
        file.purpose !== "profilePhoto" &&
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
    items: matches.slice(start, start + pageSize).map(present),
    pagination: { page: safePage, pageSize, totalItems, totalPages },
  };
}

// `getFile`: responde em qualquer situação, inclusive `quarantined` e `removed`.
export async function getFile(fileId, context) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_READ);

  const file = findFile(fileId);
  if (!file) throw fileNotFound();

  return present(file);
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
  if (file.status === FILE_STATUS.QUARANTINED) {
    throw error(409, "FILE_IN_QUARANTINE", "O arquivo ainda está em verificação.");
  }

  const validityMs =
    fileId === MOCK_FILE_IDS.SHORT_ACCESS ? MOCK_SHORT_ACCESS_MS : FILE_READ_ACCESS_MS;
  const url = uploadedContent.get(file.id)?.uri ?? previewImageUrl(file.previewKey);

  return { url, expiresAt: new Date(Date.now() + validityMs).toISOString() };
}

// `createFile`
export async function createFile(
  { name, contentType, sizeBytes, purpose = "general" } = {},
  context,
) {
  await mockLatency();
  requirePermission(context, PERMISSIONS.FILES_CREATE);

  if (name !== undefined && (typeof name !== "string" || !name.trim())) {
    throw validationError("name");
  }
  if (purpose !== "general" && purpose !== "profilePhoto") {
    throw validationError("purpose");
  }
  if (!isAcceptedContentType(contentType)) throw validationError("contentType");
  if (!Number.isInteger(sizeBytes) || sizeBytes < 1 || sizeBytes > FILE_MAX_BYTES) {
    throw validationError("sizeBytes");
  }

  const now = Date.now();
  const file = Object.freeze({
    id: `file-envio-${now}-${files.length}`,
    name,
    contentType,
    purpose,
    status: FILE_STATUS.QUARANTINED,
    uploadedById: context?.userId ?? MOCK_FILE_UPLOADERS[0].id,
    uploadedAt: new Date(now).toISOString(),
  });
  files = [file, ...files];

  return {
    fileId: file.id,
    status: file.status,
    uploadUrl: `${UPLOAD_URL_PREFIX}${file.id}`,
    uploadUrlExpiresAt: new Date(now + UPLOAD_URL_VALIDITY_MS).toISOString(),
  };
}

// Tamanho do arquivo antes do `createFile`. No mock, vale o informado pelo
// seletor; sem ele, o próprio arquivo o informa, como na API.
export async function readFileContent({ uri, sizeBytes }) {
  const resolvedSize = Number.isFinite(sizeBytes)
    ? sizeBytes
    : await readLocalFileSize(uri);
  if (resolvedSize === null) throw localFileReadError();

  return { content: null, sizeBytes: resolvedSize };
}

// Envio do binário pela URL assinada. No mock, só registra a `uri` local.
export async function uploadFileContent({ uploadUrl, uri } = {}) {
  await mockLatency();

  const fileId = String(uploadUrl ?? "").replace(UPLOAD_URL_PREFIX, "");
  const file = files.find((current) => current.id === fileId);
  if (!file) throw error(403, "UPLOAD_FAILED", "URL de envio inválida.");

  if (MOCK_FILE_UPLOAD_FAILURE_PATTERN.test(file.name ?? "")) {
    throw error(0, "NETWORK_ERROR", "Não foi possível enviar o conteúdo.");
  }

  uploadedContent.set(fileId, { uri, receivedAt: Date.now() });
}

// Opções do filtro "Responsável pelo envio", que no mock vêm das fixtures.
export async function getFileUploaderOptions() {
  await mockLatency();
  return MOCK_FILE_UPLOADERS.map(({ id, name }) => ({ value: id, label: name }));
}

// Arquivos "enviados" na execução atual: `fileId` -> URI local. Não há
// armazenamento nem quarentena; o mock de propriedades usa este registro para
// devolver a `photoUrl` de uma foto recém-enviada.
const uploadedFiles = new Map();

/** Mesmas recusas do `createFile` real: tipo e tamanho (ADR-015). */
// Sem tipo ou tamanho informados, o mock assume uma imagem pequena: a API real
// os lê do próprio arquivo.
export async function uploadImage({ uri, contentType: informedType, sizeBytes: informedSize }) {
  await mockLatency();

  const contentType = informedType || "image/jpeg";
  const sizeBytes = informedSize ?? 1;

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
