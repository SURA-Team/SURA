// Cliente real das operações de pasta (SPEC-002, T047): cada operação chama a rota
// e o método do contrato de Arquivos, autenticada.
jest.mock("../http/client", () => ({ apiRequest: jest.fn(async () => ({})) }));

const { apiRequest } = require("../http/client");
const api = require("../files/folders-service.api");
const files = require("../files/files-service.api");

beforeEach(() => apiRequest.mockClear());

const lastCall = () => apiRequest.mock.calls[apiRequest.mock.calls.length - 1];

test.each([
  ["listFolders", () => api.listFolders({ parentId: "f 1", search: " notas ", page: 2 }), "/folders?parentId=f%201&search=notas&page=2", undefined],
  ["createFolder", () => api.createFolder({ name: "A", parentId: "p" }), "/folders", "POST"],
  ["getFolder", () => api.getFolder("f1"), "/folders/f1", undefined],
  ["renameFolder", () => api.renameFolder("f1", { name: "B" }), "/folders/f1", "PATCH"],
  ["deleteFolder", () => api.deleteFolder("f1"), "/folders/f1", "DELETE"],
  ["getFolderAccess", () => api.getFolderAccess("f1"), "/folders/f1/grants", undefined],
  ["createFolderGrant", () => api.createFolderGrant("f1", { type: "role", roleCode: "hr" }), "/folders/f1/grants", "POST"],
  ["deleteFolderGrant", () => api.deleteFolderGrant("f1", "g1"), "/folders/f1/grants/g1", "DELETE"],
  ["getFolderGrantOptions", () => api.getFolderGrantOptions("f1"), "/folders/f1/grant-options", undefined],
  ["openFolderEmergencyAccess", () => api.openFolderEmergencyAccess("f1", { reason: "x" }), "/folders/f1/emergency-accesses", "POST"],
  ["getFolderEmergencyAccess", () => api.getFolderEmergencyAccess("f1", "e1"), "/folders/f1/emergency-accesses/e1", undefined],
  ["getFileAccess", () => api.getFileAccess("f1", "a1"), "/folders/f1/files/a1/access", undefined],
  ["setFileAccessMode", () => api.setFileAccessMode("f1", "a1", { mode: "own" }), "/folders/f1/files/a1/access", "PUT"],
  ["createFileGrant", () => api.createFileGrant("f1", "a1", { type: "role", roleCode: "hr" }), "/folders/f1/files/a1/access/grants", "POST"],
  ["deleteFileGrant", () => api.deleteFileGrant("f1", "a1", "g1"), "/folders/f1/files/a1/access/grants/g1", "DELETE"],
])("%s chama a rota do contrato", async (_name, call, path, method) => {
  await call();

  const [calledPath, options] = lastCall();
  expect(calledPath).toBe(path);
  expect(options.method).toBe(method);
  expect(options.authenticated).toBe(true);
});

test("corpos de criar pasta e da emergência", async () => {
  await api.createFolder({ name: "A" });
  expect(lastCall()[1].body).toEqual({ name: "A", parentId: undefined });

  await api.openFolderEmergencyAccess("f1", { reason: "Motivo" });
  expect(lastCall()[1].body).toEqual({ reason: "Motivo" });
});

test("searchFiles manda folderId e withoutFolder; createFile manda folderId", async () => {
  await files.searchFiles({ folderId: "f1" });
  expect(lastCall()[0]).toBe("/files?folderId=f1");

  await files.searchFiles({ withoutFolder: true });
  expect(lastCall()[0]).toBe("/files?withoutFolder=true");

  await files.createFile({ name: "A", contentType: "application/pdf", sizeBytes: 1, folderId: "f1" });
  expect(lastCall()[1].body.folderId).toBe("f1");
});
