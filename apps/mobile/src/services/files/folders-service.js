import { selectServiceImplementation } from "../service-mode";
import * as apiImplementation from "./folders-service.api";
import * as mockImplementation from "./folders-service.mock";

// Fachada das operações de pasta (SPEC-002). As telas importam sempre este
// módulo; a escolha entre API real e mock acontece aqui. O último argumento das
// operações é o contexto do usuário (`{ roles, userId }`), usado só pelo mock.
function implementation() {
  return selectServiceImplementation(apiImplementation, mockImplementation);
}

export const listFolders = (params, context) => implementation().listFolders(params, context);
export const createFolder = (input, context) => implementation().createFolder(input, context);
export const getFolder = (folderId, context) => implementation().getFolder(folderId, context);
export const renameFolder = (folderId, input, context) =>
  implementation().renameFolder(folderId, input, context);
export const deleteFolder = (folderId, context) => implementation().deleteFolder(folderId, context);

export const getFolderAccess = (folderId, context) =>
  implementation().getFolderAccess(folderId, context);
export const createFolderGrant = (folderId, grant, context) =>
  implementation().createFolderGrant(folderId, grant, context);
export const deleteFolderGrant = (folderId, grantId, context) =>
  implementation().deleteFolderGrant(folderId, grantId, context);
export const getFolderGrantOptions = (folderId, context) =>
  implementation().getFolderGrantOptions(folderId, context);

export const openFolderEmergencyAccess = (folderId, input, context) =>
  implementation().openFolderEmergencyAccess(folderId, input, context);
export const getFolderEmergencyAccess = (folderId, emergencyAccessId, context) =>
  implementation().getFolderEmergencyAccess(folderId, emergencyAccessId, context);

export const getFileAccess = (folderId, fileId, context) =>
  implementation().getFileAccess(folderId, fileId, context);
export const setFileAccessMode = (folderId, fileId, input, context) =>
  implementation().setFileAccessMode(folderId, fileId, input, context);
export const createFileGrant = (folderId, fileId, grant, context) =>
  implementation().createFileGrant(folderId, fileId, grant, context);
export const deleteFileGrant = (folderId, fileId, grantId, context) =>
  implementation().deleteFileGrant(folderId, fileId, grantId, context);
