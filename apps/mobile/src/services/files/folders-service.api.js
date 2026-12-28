import { apiRequest } from "../http/client";

// Operações de pasta do contrato de Arquivos (tag `Pastas`, SPEC-002). O contexto
// (`{ roles, userId }`) existe só para o mock: aqui o servidor obtém o usuário do
// access token e decide o acesso (ADR-054).

function toQueryString(params) {
  const query = Object.entries(params)
    .filter(([, value]) => value !== undefined && value !== null && value !== "")
    .map(([key, value]) => `${encodeURIComponent(key)}=${encodeURIComponent(String(value))}`)
    .join("&");

  return query ? `?${query}` : "";
}

const folderPath = (folderId) => `/folders/${encodeURIComponent(folderId)}`;
const fileAccessPath = (folderId, fileId) =>
  `${folderPath(folderId)}/files/${encodeURIComponent(fileId)}/access`;

// `listFolders`
export async function listFolders({ parentId, search, page, pageSize } = {}) {
  return apiRequest(
    `/folders${toQueryString({ parentId, search: search?.trim(), page, pageSize })}`,
    { authenticated: true },
  );
}

// `createFolder`
export async function createFolder({ name, parentId }) {
  return apiRequest("/folders", {
    method: "POST",
    authenticated: true,
    body: { name, parentId },
  });
}

// `getFolder`
export async function getFolder(folderId) {
  return apiRequest(folderPath(folderId), { authenticated: true });
}

// `renameFolder`
export async function renameFolder(folderId, { name }) {
  return apiRequest(folderPath(folderId), {
    method: "PATCH",
    authenticated: true,
    body: { name },
  });
}

// `deleteFolder`: 204 sem corpo.
export async function deleteFolder(folderId) {
  return apiRequest(folderPath(folderId), { method: "DELETE", authenticated: true });
}

// `getFolderAccess`
export async function getFolderAccess(folderId) {
  return apiRequest(`${folderPath(folderId)}/grants`, { authenticated: true });
}

// `createFolderGrant`
export async function createFolderGrant(folderId, grant) {
  return apiRequest(`${folderPath(folderId)}/grants`, {
    method: "POST",
    authenticated: true,
    body: grant,
  });
}

// `deleteFolderGrant`
export async function deleteFolderGrant(folderId, grantId) {
  return apiRequest(`${folderPath(folderId)}/grants/${encodeURIComponent(grantId)}`, {
    method: "DELETE",
    authenticated: true,
  });
}

// `getFolderGrantOptions`
export async function getFolderGrantOptions(folderId) {
  return apiRequest(`${folderPath(folderId)}/grant-options`, { authenticated: true });
}

// `openFolderEmergencyAccess`
export async function openFolderEmergencyAccess(folderId, { reason }) {
  return apiRequest(`${folderPath(folderId)}/emergency-accesses`, {
    method: "POST",
    authenticated: true,
    body: { reason },
  });
}

// `getFolderEmergencyAccess`
export async function getFolderEmergencyAccess(folderId, emergencyAccessId) {
  return apiRequest(
    `${folderPath(folderId)}/emergency-accesses/${encodeURIComponent(emergencyAccessId)}`,
    { authenticated: true },
  );
}

// `getFileAccess`
export async function getFileAccess(folderId, fileId) {
  return apiRequest(fileAccessPath(folderId, fileId), { authenticated: true });
}

// `setFileAccessMode`
export async function setFileAccessMode(folderId, fileId, { mode }) {
  return apiRequest(fileAccessPath(folderId, fileId), {
    method: "PUT",
    authenticated: true,
    body: { mode },
  });
}

// `createFileGrant`
export async function createFileGrant(folderId, fileId, grant) {
  return apiRequest(`${fileAccessPath(folderId, fileId)}/grants`, {
    method: "POST",
    authenticated: true,
    body: grant,
  });
}

// `deleteFileGrant`
export async function deleteFileGrant(folderId, fileId, grantId) {
  return apiRequest(`${fileAccessPath(folderId, fileId)}/grants/${encodeURIComponent(grantId)}`, {
    method: "DELETE",
    authenticated: true,
  });
}
