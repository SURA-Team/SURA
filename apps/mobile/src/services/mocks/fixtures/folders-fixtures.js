import { FILE_CONTENT_TYPES, FILE_STATUS } from "../../files/file-types";
import { ROLES } from "../../permissions/roles";
import { MOCK_ACCOUNTS } from "./auth-fixtures";

// Pastas do modo mock (SPEC-002), documentadas em `docs/mocks.md`. As contas são as
// do login do mock; o papel de cada uma nas pastas é este:
//
// - `rh@sura.test`: responsável do setor Financeiro da Sede Curitiba, com envio;
// - `gestor@sura.test`: responsável do Hotel Batel, sem `files.files.create`: gere o
//   acesso, mas não cria pasta (FR-003);
// - `gestor-setor@sura.test`: colaborador do RH da sede, com acesso por concessão;
// - `admin@sura.test`: sem acesso ao conteúdo, só pela emergência (ADR-054, item 8).

const accountId = (email) => MOCK_ACCOUNTS.find((account) => account.email === email).id;

export const MOCK_FOLDER_USERS = Object.freeze({
  ADMIN: accountId("admin@sura.test"),
  FINANCE_MANAGER: accountId("rh@sura.test"),
  HOTEL_MANAGER: accountId("gestor@sura.test"),
  MEMBER: accountId("gestor-setor@sura.test"),
});

export const MOCK_PROPERTIES = Object.freeze([
  Object.freeze({
    propertyId: "property-sede",
    propertyName: "Sede Curitiba",
    type: "headquarters",
    sectors: Object.freeze([
      Object.freeze({ sectorId: "sector-financeiro", sectorName: "Financeiro" }),
      Object.freeze({ sectorId: "sector-rh", sectorName: "RH" }),
    ]),
  }),
  Object.freeze({
    propertyId: "property-batel",
    propertyName: "Hotel Batel",
    type: "hotel",
    sectors: Object.freeze([]),
  }),
  Object.freeze({
    propertyId: "property-centro",
    propertyName: "Hotel Centro",
    type: "hotel",
    sectors: Object.freeze([]),
  }),
]);

export const MOCK_ROLE_DIRECTORY = Object.freeze([
  Object.freeze({ roleCode: ROLES.MANAGER, roleName: "Gestor" }),
  Object.freeze({ roleCode: ROLES.EMPLOYEE, roleName: "Colaborador" }),
  Object.freeze({ roleCode: ROLES.HR, roleName: "RH" }),
]);

// Unidades de que cada pessoa é responsável e o vínculo oficial dela.
export const MOCK_MANAGED_UNITS = Object.freeze({
  [MOCK_FOLDER_USERS.FINANCE_MANAGER]: Object.freeze([
    Object.freeze({ propertyId: "property-sede", sectorId: "sector-financeiro" }),
  ]),
  [MOCK_FOLDER_USERS.HOTEL_MANAGER]: Object.freeze([
    Object.freeze({ propertyId: "property-batel" }),
  ]),
});

export const MOCK_OFFICIAL_LINKS = Object.freeze({
  [MOCK_FOLDER_USERS.FINANCE_MANAGER]: { propertyId: "property-sede", sectorId: "sector-financeiro" },
  [MOCK_FOLDER_USERS.HOTEL_MANAGER]: { propertyId: "property-batel" },
  [MOCK_FOLDER_USERS.MEMBER]: { propertyId: "property-sede", sectorId: "sector-rh" },
});

export const MOCK_USER_NAMES = Object.freeze({
  [MOCK_FOLDER_USERS.ADMIN]: "Marina Souza",
  [MOCK_FOLDER_USERS.FINANCE_MANAGER]: "Carlos Lima",
  [MOCK_FOLDER_USERS.HOTEL_MANAGER]: "Ana Ribeiro",
  [MOCK_FOLDER_USERS.MEMBER]: "Fernanda Rocha",
});

export const MOCK_FOLDER_IDS = Object.freeze({
  ADMISSIONS: "folder-admissionais",
  CONTRACTS: "folder-contratos",
  CONTRACTS_2025: "folder-contratos-2025",
  CONTRACTS_2026: "folder-contratos-2026",
  PHOTOS: "folder-fotos",
  MANUALS: "folder-manuais",
  FISCAL: "folder-fiscal",
  INVOICES_2026: "folder-notas-2026",
  EMPTY: "folder-vazia",
});

const SEDE_FIN = Object.freeze({ propertyId: "property-sede", sectorId: "sector-financeiro" });
const SEDE_RH = Object.freeze({ propertyId: "property-sede", sectorId: "sector-rh" });
const BATEL = Object.freeze({ propertyId: "property-batel" });
const CREATED_AT = "2026-11-02T12:00:00Z";

function folder(id, name, ownerUnit, parentId) {
  return Object.freeze({
    id,
    name,
    ownerUnit,
    parentId,
    createdById: MOCK_FOLDER_USERS.FINANCE_MANAGER,
    createdAt: CREATED_AT,
    updatedAt: CREATED_AT,
  });
}

export function buildInitialFolders() {
  const ids = MOCK_FOLDER_IDS;
  return [
    folder(ids.ADMISSIONS, "Documentos admissionais", SEDE_RH),
    folder(ids.CONTRACTS, "Contratos", SEDE_FIN),
    folder(ids.CONTRACTS_2025, "2025", SEDE_FIN, ids.CONTRACTS),
    folder(ids.CONTRACTS_2026, "2026", SEDE_FIN, ids.CONTRACTS),
    folder(ids.PHOTOS, "Fotos das propriedades", BATEL),
    folder(ids.MANUALS, "Manuais e procedimentos", BATEL),
    // Os gestores acessam só a subpasta, sem a pasta-mãe (ARQ 02.49).
    folder(ids.FISCAL, "Fiscal", SEDE_FIN),
    folder(ids.INVOICES_2026, "Notas fiscais 2026", SEDE_FIN, ids.FISCAL),
    folder(ids.EMPTY, "Pasta vazia", SEDE_FIN),
  ];
}

function grant(id, folderId, fields) {
  return {
    id,
    folderId,
    grantedById: MOCK_FOLDER_USERS.FINANCE_MANAGER,
    grantedAt: CREATED_AT,
    ...fields,
  };
}

export function buildInitialGrants() {
  const ids = MOCK_FOLDER_IDS;
  return [
    grant("grant-1", ids.ADMISSIONS, { type: "role", roleCode: ROLES.MANAGER }),
    grant("grant-2", ids.CONTRACTS, { type: "role", roleCode: ROLES.MANAGER }),
    grant("grant-3", ids.CONTRACTS, { type: "property", propertyId: "property-batel" }),
    grant("grant-4", ids.CONTRACTS, {
      type: "user",
      userId: MOCK_FOLDER_USERS.MEMBER,
      reason: "Auditoria externa do contrato",
      expiresAt: "2026-11-30T23:59:59Z",
    }),
    grant("grant-5", ids.MANUALS, { type: "role", roleCode: ROLES.MANAGER }),
    grant("grant-6", ids.INVOICES_2026, { type: "role", roleCode: ROLES.MANAGER }),
  ];
}

// Arquivos de pasta acrescentados à base de arquivos do mock.
const FOLDER_FILE_TIME = Date.parse("2026-10-02T12:00:00Z");

export function buildFolderFiles() {
  const ids = MOCK_FOLDER_IDS;
  const entries = [
    ["file-contrato-batel", "Contrato Hotel Batel", ids.CONTRACTS],
    ["file-aditivo", "Aditivo lavanderia", ids.CONTRACTS],
    ["file-contrato-2025", "Contrato limpeza 2025", ids.CONTRACTS_2025],
    ["file-admissao", "Ficha de admissão", ids.ADMISSIONS],
    ["file-manual", "Manual da recepção", ids.MANUALS],
    ["file-nota-jan", "Nota fiscal janeiro", ids.INVOICES_2026],
  ];
  return entries.map(([id, name, folderId], index) =>
    Object.freeze({
      id,
      name,
      folderId,
      accessMode: "folder",
      contentType: FILE_CONTENT_TYPES.PDF,
      purpose: "general",
      status: FILE_STATUS.RELEASED,
      uploadedById: MOCK_FOLDER_USERS.FINANCE_MANAGER,
      uploadedAt: new Date(FOLDER_FILE_TIME - index * 86400000).toISOString(),
      previewKey: "hotel-1",
    }),
  );
}
