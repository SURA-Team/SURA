// Mock de cliente das operações de pasta (SPEC-002, T005; ADR-021). Confere que o
// mock responde como o contrato de Arquivos: acesso por pasta, sem herança, os
// códigos novos de erro e os campos novos de `searchFiles` e `createFile`.
jest.mock("../../config/env", () => ({
  ...jest.requireActual("../../config/env"),
  getMockLatencyMs: () => 0,
}));

const { MOCK_FOLDER_IDS, MOCK_FOLDER_USERS } = require("../mocks/fixtures/folders-fixtures");
const { ROLES } = require("../permissions/roles");
const files = require("../files/files-service.mock");
const folders = require("../files/folders-service.mock");
const { resetFoldersMockState } = require("../files/folders-mock-state");

const FINANCE = { roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.FINANCE_MANAGER };
const HOTEL = { roles: [ROLES.MANAGER], userId: MOCK_FOLDER_USERS.HOTEL_MANAGER };
// Colaborador do RH com acesso só por concessão.
const HR = { roles: [ROLES.MANAGER], userId: MOCK_FOLDER_USERS.MEMBER };
const ADMIN = { roles: [ROLES.ADMIN], userId: MOCK_FOLDER_USERS.ADMIN };
const IDS = MOCK_FOLDER_IDS;

beforeEach(() => {
  resetFoldersMockState();
  files.resetFilesMock();
});

async function rejection(promise) {
  try {
    await promise;
  } catch (error) {
    return { status: error.status, code: error.code, details: error.details };
  }
  throw new Error("era esperada uma recusa");
}

const names = (page) => page.items.map((folder) => folder.name);

describe("listFolders", () => {
  test("responsável vê as pastas da unidade e pode criar", async () => {
    const page = await folders.listFolders({}, FINANCE);

    expect(names(page)).toEqual(["Contratos", "Fiscal", "Pasta vazia"]);
    expect(page.canCreateFolder).toBe(true);
    expect(page.items[0].ownerUnit).toEqual({
      propertyId: "property-sede",
      propertyName: "Sede Curitiba",
      sectorId: "sector-financeiro",
      sectorName: "Financeiro",
    });
  });

  test("subpasta concedida sem a pasta-mãe aparece na raiz, sem o caminho (ARQ 02.49)", async () => {
    const page = await folders.listFolders({}, HR);

    const invoices = page.items.find((folder) => folder.id === IDS.INVOICES_2026);
    expect(invoices.sharedWithoutParent).toBe(true);
    expect(invoices.parentId).toBeUndefined();
    expect(names(page)).not.toContain("Fiscal");
    expect(page.canCreateFolder).toBe(false);
  });

  test("o acesso não é herdado: a subpasta sem concessão não aparece", async () => {
    const page = await folders.listFolders({ parentId: IDS.CONTRACTS }, HR);

    expect(page.items).toEqual([]);
  });

  test("o admin vê só o nome das pastas da raiz, trancadas, sem o conteúdo (FR-024)", async () => {
    const page = await folders.listFolders({}, ADMIN);

    expect(names(page)).toContain("Contratos");
    expect(page.items.every((folder) => folder.contentLocked && !folder.parentId)).toBe(true);
    expect(page.canCreateFolder).toBe(false);
    for (const attempt of [
      folders.getFolder(IDS.CONTRACTS, ADMIN),
      folders.listFolders({ parentId: IDS.CONTRACTS }, ADMIN),
    ]) {
      expect((await rejection(attempt)).code).toBe("FOLDER_ACCESS_DENIED");
    }
  });

  test("quem não é admin não recebe pasta trancada", async () => {
    for (const context of [FINANCE, HOTEL, HR]) {
      const page = await folders.listFolders({}, context);

      expect(page.items.some((folder) => folder.contentLocked)).toBe(false);
    }
  });

  test("pasta-mãe sem acesso e inexistente", async () => {
    expect(await rejection(folders.listFolders({ parentId: IDS.FISCAL }, HR))).toEqual({
      status: 403,
      code: "FOLDER_ACCESS_DENIED",
      details: { reason: "folderAccess" },
    });
    expect((await rejection(folders.getFolder("nao-existe", HR))).code).toBe("FOLDER_NOT_FOUND");
  });
});

describe("criar, renomear e excluir", () => {
  test("cria na raiz com a unidade do vínculo oficial", async () => {
    const folder = await folders.createFolder({ name: "  Notas  " }, FINANCE);

    expect(folder.name).toBe("Notas");
    expect(folder.ownerUnit.sectorName).toBe("Financeiro");
    expect(folder.viewerAccess.canManageAccess).toBe(true);
  });

  test("responsável sem files.files.create não cria (FR-003)", async () => {
    expect((await folders.listFolders({}, HOTEL)).canCreateFolder).toBe(false);
    expect((await rejection(folders.createFolder({ name: "X" }, HOTEL))).code).toBe("FORBIDDEN");
  });

  test("nome repetido no mesmo nível, sem diferenciar maiúsculas", async () => {
    expect(await rejection(folders.createFolder({ name: "CONTRATOS" }, FINANCE))).toEqual({
      status: 409,
      code: "FOLDER_NAME_ALREADY_EXISTS",
      details: { field: "name" },
    });
  });

  test("quem não é responsável não cria", async () => {
    expect((await rejection(folders.createFolder({ name: "X" }, { roles: [ROLES.HR], userId: MOCK_FOLDER_USERS.MEMBER }))).details).toEqual({
      reason: "unitManager",
    });
  });

  test("renomeia e recusa excluir pasta com conteúdo", async () => {
    const renamed = await folders.renameFolder(IDS.CONTRACTS, { name: "Contratos 2027" }, FINANCE);
    expect(renamed.name).toBe("Contratos 2027");

    expect(await rejection(folders.deleteFolder(IDS.CONTRACTS, FINANCE))).toEqual({
      status: 409,
      code: "FOLDER_NOT_EMPTY",
      details: { hasFiles: true, hasSubfolders: true },
    });
    await folders.deleteFolder(IDS.EMPTY, FINANCE);
    expect(names(await folders.listFolders({}, FINANCE))).not.toContain("Pasta vazia");
  });
});

describe("concessões", () => {
  test("conceder dá acesso e retirar tira", async () => {
    const grant = await folders.createFolderGrant(
      IDS.FISCAL,
      { type: "propertySector", propertyId: "property-sede", sectorId: "sector-rh" },
      FINANCE,
    );
    expect(grant.sectorName).toBe("RH");
    expect(await folders.getFolder(IDS.FISCAL, HR)).toMatchObject({ id: IDS.FISCAL });

    await folders.deleteFolderGrant(IDS.FISCAL, grant.id, FINANCE);
    expect((await rejection(folders.getFolder(IDS.FISCAL, HR))).code).toBe("FOLDER_ACCESS_DENIED");
  });

  test("perfil admin, repetida e individual sem motivo são recusadas", async () => {
    expect(
      (await rejection(folders.createFolderGrant(IDS.FISCAL, { type: "role", roleCode: "admin" }, FINANCE)))
        .details,
    ).toEqual({ field: "roleCode" });
    expect(
      (await rejection(folders.createFolderGrant(IDS.CONTRACTS, { type: "role", roleCode: ROLES.MANAGER }, FINANCE)))
        .code,
    ).toBe("ACCESS_GRANT_ALREADY_EXISTS");
    expect(
      (
        await rejection(
          folders.createFolderGrant(
            IDS.FISCAL,
            { type: "user", userId: MOCK_FOLDER_USERS.MEMBER, expiresAt: "2099-01-01T00:00:00Z" },
            FINANCE,
          ),
        )
      ).details,
    ).toEqual({ field: "reason" });
  });

  test("a individual vencida aparece como vencida", async () => {
    const access = await folders.getFolderAccess(IDS.CONTRACTS, FINANCE);

    expect(access.grants.find((grant) => grant.type === "user").expired).toBe(true);
    expect(access.canManageAccess).toBe(true);
  });

  test("quem não é responsável vê a lista sem gerir", async () => {
    const access = await folders.getFolderAccess(IDS.CONTRACTS, HR);

    expect(access.canManageAccess).toBe(false);
    expect((await rejection(folders.getFolderGrantOptions(IDS.CONTRACTS, HR))).details).toEqual({
      reason: "unitManager",
    });
  });

  test("opções sem o admin, ordenadas pelo nome", async () => {
    const options = await folders.getFolderGrantOptions(IDS.CONTRACTS, FINANCE);

    expect(options.roles.map((role) => role.roleCode)).not.toContain("admin");
    expect(options.properties.map((property) => property.propertyName)).toEqual([
      "Hotel Batel",
      "Hotel Centro",
      "Sede Curitiba",
    ]);
  });
});

describe("emergência e acesso do arquivo", () => {
  test("o admin abre a emergência uma vez e passa a acessar", async () => {
    expect((await rejection(folders.openFolderEmergencyAccess(IDS.FISCAL, { reason: "x" }, HR))).details)
      .toEqual({ reason: "adminOnly" });

    const access = await folders.openFolderEmergencyAccess(IDS.FISCAL, { reason: "Corrompido" }, ADMIN);
    expect(access.active).toBe(true);
    expect((await folders.getFolder(IDS.FISCAL, ADMIN)).viewerAccess.emergencyAccess.id).toBe(access.id);
    expect(
      (await rejection(folders.openFolderEmergencyAccess(IDS.FISCAL, { reason: "De novo" }, ADMIN)))
        .details,
    ).toEqual({ emergencyAccessId: access.id });
  });

  test("a emergência alcança as subpastas, e não a pasta-mãe nem as outras", async () => {
    const access = await folders.openFolderEmergencyAccess(IDS.CONTRACTS, { reason: "Manutenção" }, ADMIN);
    expect((await folders.getFolder(IDS.CONTRACTS_2026, ADMIN)).viewerAccess.emergencyAccess.id).toBe(access.id);
    expect((await rejection(folders.getFolder(IDS.FISCAL, ADMIN))).code).toBe("FOLDER_ACCESS_DENIED");

    await folders.openFolderEmergencyAccess(IDS.INVOICES_2026, { reason: "Manutenção" }, ADMIN);
    expect((await rejection(folders.getFolder(IDS.FISCAL, ADMIN))).code).toBe("FOLDER_ACCESS_DENIED");
  });

  test("acesso próprio copia as concessões vigentes e voltar retira", async () => {
    const own = await folders.setFileAccessMode(IDS.CONTRACTS, "file-aditivo", { mode: "own" }, FINANCE);
    expect(own.mode).toBe("own");
    expect(own.grants.map((grant) => grant.type).sort()).toEqual(["property", "role"]);

    const back = await folders.setFileAccessMode(IDS.CONTRACTS, "file-aditivo", { mode: "folder" }, FINANCE);
    expect(back).toMatchObject({ mode: "folder", grants: [] });
  });
});

describe("searchFiles e createFile com pasta", () => {
  test("arquivo de pasta só aparece para quem acessa a pasta", async () => {
    const ids = async (params, context) =>
      (await files.searchFiles({ pageSize: 100, ...params }, context)).items.map((file) => file.id);

    expect(await ids({ folderId: IDS.CONTRACTS }, FINANCE)).toEqual(
      expect.arrayContaining(["file-contrato-batel", "file-aditivo"]),
    );
    expect(await ids({}, ADMIN)).not.toContain("file-contrato-batel");
    expect(await ids({ withoutFolder: true }, FINANCE)).not.toContain("file-aditivo");
    expect((await rejection(files.getFile("file-admissao", FINANCE))).code).toBe("FOLDER_ACCESS_DENIED");
    expect((await rejection(files.searchFiles({ folderId: IDS.FISCAL }, HR))).code).toBe(
      "FOLDER_ACCESS_DENIED",
    );
  });

  test("o envio na pasta grava nela e pede a finalidade geral", async () => {
    const created = await files.createFile(
      { name: "Doc", contentType: "application/pdf", sizeBytes: 10, folderId: IDS.CONTRACTS },
      FINANCE,
    );
    expect(files.findMockFile(created.fileId).folderId).toBe(IDS.CONTRACTS);

    expect(
      (
        await rejection(
          files.createFile(
            { name: "Foto", contentType: "image/jpeg", sizeBytes: 10, purpose: "propertyPhoto", folderId: IDS.CONTRACTS },
            FINANCE,
          ),
        )
      ).details,
    ).toEqual({ field: "folderId" });
  });
});
