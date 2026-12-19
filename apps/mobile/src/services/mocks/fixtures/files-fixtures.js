import { FILE_CONTENT_TYPES, FILE_STATUS } from "../../files/file-types";
import { MOCK_ACCOUNTS } from "./auth-fixtures";

// Itens por página da lista de arquivos, como nos frames ARQ 01 da
// especificação de UX/UI de Arquivos. O contrato aceita até 100.
export const FILES_PAGE_SIZE = 6;

const DAY_MS = 24 * 60 * 60 * 1000;
const FIXTURE_NOW = Date.now();

function accountId(email) {
  return MOCK_ACCOUNTS.find((account) => account.email === email).id;
}

// Responsáveis pelo envio. O nome pertence ao Serviço de Usuários (ADR-001), e o
// Serviço de Arquivos o resolve a cada resposta (SPEC-001, FR-020).
export const MOCK_FILE_UPLOADERS = Object.freeze([
  Object.freeze({ id: accountId("admin@sura.test"), name: "Marina Souza" }),
  Object.freeze({ id: accountId("rh@sura.test"), name: "Carlos Lima" }),
  Object.freeze({ id: accountId("gestor@sura.test"), name: "Ana Ribeiro" }),
]);

// Cenários determinísticos, documentados em `docs/mocks.md`.
// Busca com este texto responde HTTP 503 (estado "Erro de carregamento").
export const MOCK_FILE_SEARCH_ERROR = "falha";
// Arquivo enviado com um destes trechos no nome.
export const MOCK_FILE_REJECTED_PATTERN = /recusad/i;
// O envio do conteúdo cai no meio, depois de metade dos bytes (FR-008).
export const MOCK_FILE_UPLOAD_FAILURE_PATTERN = /falha-envio/i;
// Passos do andamento simulado do envio do conteúdo (FR-008).
export const MOCK_UPLOAD_PROGRESS_STEPS = 4;
// Arquivos de cenário da pré-visualização.
export const MOCK_FILE_IDS = Object.freeze({
  QUARANTINED: "file-em-verificacao",
  REMOVED: "file-removido",
  LOAD_ERROR: "file-falha-carregamento",
  SHORT_ACCESS: "file-acesso-curto",
  PDF: "file-manual-do-colaborador",
  SPREADSHEET: "file-escala-de-dezembro",
});
// Validade do acesso do cenário de acesso curto, para ver o estado "Acesso
// expirado" sem esperar os 15 minutos do ADR-015.
export const MOCK_SHORT_ACCESS_MS = 30 * 1000;

const NAMES = [
  "Fachada Hotel Batel",
  "Recepção principal",
  "Planta do térreo",
  "Quarto standard",
  "Piscina e lazer",
  "Restaurante",
  "Sala de eventos",
  "Academia",
  "Suíte master",
  "Estacionamento",
  "Lobby noturno",
  "Café da manhã",
  "Vista da cobertura",
  "Corredor do 2º andar",
  "Spa",
  "Fachada Sede Curitiba",
  "Auditório",
  "Copa dos colaboradores",
];

const CONTENT_TYPES = [
  FILE_CONTENT_TYPES.JPEG,
  FILE_CONTENT_TYPES.PNG,
  FILE_CONTENT_TYPES.WEBP,
  FILE_CONTENT_TYPES.HEIC,
];

const PREVIEW_KEYS = [
  "hotel-1",
  "hotel-2",
  "hotel-3",
  "hotel-4",
  "hotel-5",
  "hotel-6",
  "headquarters-1",
  "headquarters-2",
  "headquarters-3",
  "headquarters-4",
];

// 2,4 MB, o tamanho de exemplo do contrato (`File.sizeBytes`, ARQ 01.23).
const DEFAULT_SIZE_BYTES = 2516582;

function buildFile(overrides) {
  return Object.freeze({
    purpose: "general",
    status: FILE_STATUS.RELEASED,
    sizeBytes: DEFAULT_SIZE_BYTES,
    ...overrides,
  });
}

/**
 * Base inicial do mock. `previewKey` é interno do mock: aponta a imagem local
 * servida como conteúdo, já que não há armazenamento.
 */
export function buildInitialFiles() {
  const regular = NAMES.map((name, index) =>
    buildFile({
      id: `file-${String(index + 1).padStart(3, "0")}`,
      name,
      contentType: CONTENT_TYPES[index % CONTENT_TYPES.length],
      uploadedById: MOCK_FILE_UPLOADERS[index % MOCK_FILE_UPLOADERS.length].id,
      uploadedAt: new Date(FIXTURE_NOW - (index + 1) * 3 * DAY_MS).toISOString(),
      previewKey: PREVIEW_KEYS[index % PREVIEW_KEYS.length],
    }),
  );

  // Documentos da biblioteca (ADR-053): o PDF tem pré-visualização, e a planilha,
  // não (ARQ 01.24 e 01.25).
  const documents = [
    buildFile({
      id: MOCK_FILE_IDS.PDF,
      name: "Manual do colaborador",
      contentType: FILE_CONTENT_TYPES.PDF,
      uploadedById: MOCK_FILE_UPLOADERS[2].id,
      uploadedAt: new Date(FIXTURE_NOW - 5 * DAY_MS).toISOString(),
      previewKey: "manual",
    }),
    buildFile({
      id: MOCK_FILE_IDS.SPREADSHEET,
      name: "Escala de dezembro",
      contentType: FILE_CONTENT_TYPES.XLSX,
      uploadedById: MOCK_FILE_UPLOADERS[0].id,
      uploadedAt: new Date(FIXTURE_NOW - 7 * DAY_MS).toISOString(),
    }),
  ];

  const scenarios = [
    buildFile({
      id: MOCK_FILE_IDS.SHORT_ACCESS,
      name: "Teste – acesso que expira em 30 s",
      contentType: FILE_CONTENT_TYPES.JPEG,
      uploadedById: MOCK_FILE_UPLOADERS[0].id,
      uploadedAt: new Date(FIXTURE_NOW - 2 * DAY_MS).toISOString(),
      previewKey: "hotel-2",
    }),
    buildFile({
      id: MOCK_FILE_IDS.LOAD_ERROR,
      name: "Teste – falha ao carregar",
      contentType: FILE_CONTENT_TYPES.PNG,
      uploadedById: MOCK_FILE_UPLOADERS[1].id,
      uploadedAt: new Date(FIXTURE_NOW - 1 * DAY_MS).toISOString(),
      previewKey: "hotel-3",
    }),
    // Fora da busca (removido, e em verificação enquanto a pendência da
    // TASK-ARQ-004 não for decidida); alcançáveis pelo endereço direto.
    buildFile({
      id: MOCK_FILE_IDS.QUARANTINED,
      name: "Foto da recepção",
      contentType: FILE_CONTENT_TYPES.JPEG,
      status: FILE_STATUS.QUARANTINED,
      uploadedById: MOCK_FILE_UPLOADERS[2].id,
      uploadedAt: new Date(FIXTURE_NOW).toISOString(),
      previewKey: "hotel-4",
    }),
    buildFile({
      id: MOCK_FILE_IDS.REMOVED,
      name: "Foto reprovada",
      contentType: FILE_CONTENT_TYPES.PNG,
      status: FILE_STATUS.REMOVED,
      uploadedById: MOCK_FILE_UPLOADERS[2].id,
      uploadedAt: new Date(FIXTURE_NOW - 4 * DAY_MS).toISOString(),
      previewKey: "hotel-5",
    }),
  ];

  return [...scenarios, ...documents, ...regular];
}
