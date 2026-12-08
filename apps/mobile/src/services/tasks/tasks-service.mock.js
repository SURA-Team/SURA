import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import { buildInitialChatMembers } from "../mocks/fixtures/chat-fixtures";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { PERMISSIONS } from "../permissions/permissions-service";
import {
  ASSIGNEE_OPTIONS_PAGE_SIZE,
  ASSIGNEE_SEARCH_MAX_LENGTH,
  ASSIGNEE_SEARCH_MIN_LENGTH,
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_ERROR_CODES,
  TASK_STATUS,
  TASK_TITLE_MAX_LENGTH,
  TASK_VALIDATION_REASONS as REASONS,
} from "./tasks-types";

// Mock de cliente do Serviço de Gerenciamento de Tarefas (SPEC-035, ADR-021),
// com o comportamento mínimo do contrato `gerenciamento-de-tarefas.openapi.yaml`:
// validação do `TaskInput`, lembrete derivado de quem cria ser o responsável,
// atraso calculado na leitura, repetição pela `Idempotency-Key` e quem vê a
// tarefa. Guarda tudo em memória: recarregar o aplicativo volta ao estado
// inicial.
//
// Colegas (história 2): os colaboradores das fixtures do Chat, com a
// propriedade da lotação. Só o colega ativo da mesma propriedade de quem cria
// pode ser o responsável; os demais respondem `assignee_not_eligible`, sem
// dizer qual é o caso. A foto não existe nas fixtures: os colegas saem sem
// `photoUrl`, e o avatar mostra as iniciais.
//
// `context` é `{ roles, userId }` de quem pergunta; na API, o servidor o obtém
// do token. As permissões vêm do papel, pelas fixtures de permissões.

const INPUT_FIELDS = new Set(["title", "description", "assigneeId", "dueDate", "dueTime", "source"]);
const SOURCE_FIELDS = new Set(["type", "conversationId", "messageId"]);
const IDEMPOTENCY_KEY_MAX_LENGTH = 255;
const IDENTIFIER_MAX_LENGTH = 64;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const TIME_PATTERN = /^([01][0-9]|2[0-3]):[0-5][0-9]$/;

let tasks;
let tasksByKey;
let sequence;
let members;
let scenario;

/** Variações da escolha do responsável: `"empty"` (nenhum colega) e `"error"`. */
export const TASKS_MOCK_SCENARIOS = Object.freeze({ EMPTY: "empty", ERROR: "error" });

/**
 * Liga uma variação de `listAssigneeOptions` até o próximo `resetTasksMock`:
 * `"empty"` devolve a lista vazia, e `"error"`, HTTP 503. `null` desliga.
 */
export function setTasksMockScenario(value) {
  scenario = value;
}

/** Volta ao estado inicial. Só para os testes automatizados. */
export function resetTasksMock() {
  tasks = new Map();
  tasksByKey = new Map();
  sequence = 0;
  members = new Map(buildInitialChatMembers().map((member) => [member.id, member]));
  scenario = null;
}

resetTasksMock();

// --- Erros -------------------------------------------------------------------

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function validationError(field, reason) {
  return error(400, TASK_ERROR_CODES.VALIDATION_ERROR, "Um ou mais campos são inválidos.", {
    field,
    ...(reason ? { reason } : {}),
  });
}

function notFound() {
  return error(404, TASK_ERROR_CODES.TASK_NOT_FOUND, "Tarefa não encontrada.");
}

function requireAccess(context, permission) {
  if (!context.userId) {
    throw error(401, "AUTH_ACCESS_TOKEN_FAILED", "Sessão inválida ou expirada.");
  }
  if (!findPermissionsByRoles(context.roles).includes(permission)) {
    throw error(403, TASK_ERROR_CODES.FORBIDDEN, "Você não tem permissão para esta ação.", {
      requiredPermission: permission,
    });
  }
}

// --- Validação do `TaskInput` -------------------------------------------------

function isIdentifier(value) {
  return typeof value === "string" && value.length >= 1 && value.length <= IDENTIFIER_MAX_LENGTH;
}

function isRealDate(value) {
  if (typeof value !== "string" || !DATE_PATTERN.test(value)) return false;
  const [year, month, day] = value.split("-").map(Number);
  const parsed = new Date(Date.UTC(year, month - 1, day));

  return (
    parsed.getUTCFullYear() === year &&
    parsed.getUTCMonth() === month - 1 &&
    parsed.getUTCDate() === day
  );
}

function normalizeTitle(title) {
  if (title === undefined) throw validationError("title", REASONS.REQUIRED);
  if (typeof title !== "string" || /[\r\n]/.test(title)) {
    throw validationError("title", REASONS.INVALID_FORMAT);
  }
  const trimmed = title.trim();
  if (!trimmed) throw validationError("title", REASONS.REQUIRED);
  if (trimmed.length > TASK_TITLE_MAX_LENGTH) {
    throw validationError("title", REASONS.INVALID_FORMAT);
  }

  return trimmed;
}

function normalizeSource(source) {
  const valid =
    source !== null &&
    typeof source === "object" &&
    Object.keys(source).every((name) => SOURCE_FIELDS.has(name)) &&
    source.type === "chatMessage" &&
    isIdentifier(source.conversationId) &&
    isIdentifier(source.messageId);
  if (!valid) throw validationError("source", REASONS.INVALID_FORMAT);

  return { type: source.type, conversationId: source.conversationId, messageId: source.messageId };
}

function validateInput(input, userId) {
  const unknown = Object.keys(input).find((name) => !INPUT_FIELDS.has(name));
  if (unknown) throw validationError(unknown);

  const title = normalizeTitle(input.title);
  const { description, assigneeId, dueDate, dueTime, source } = input;

  if (
    description !== undefined &&
    (typeof description !== "string" || description.length > TASK_DESCRIPTION_MAX_LENGTH)
  ) {
    throw validationError("description", REASONS.INVALID_FORMAT);
  }
  if (assigneeId !== undefined && !isIdentifier(assigneeId)) {
    throw validationError("assigneeId", REASONS.INVALID_FORMAT);
  }
  if (dueDate !== undefined && !isRealDate(dueDate)) {
    throw validationError("dueDate", REASONS.INVALID_FORMAT);
  }
  if (dueTime !== undefined && (typeof dueTime !== "string" || !TIME_PATTERN.test(dueTime))) {
    throw validationError("dueTime", REASONS.INVALID_FORMAT);
  }
  if (dueTime !== undefined && dueDate === undefined) {
    throw validationError("dueTime", REASONS.DUE_TIME_WITHOUT_DATE);
  }
  if (assigneeId !== undefined && assigneeId !== userId && !isEligible(assigneeId, userId)) {
    throw validationError("assigneeId", REASONS.ASSIGNEE_NOT_ELIGIBLE);
  }

  return {
    title,
    description: description || undefined,
    assigneeId: assigneeId ?? userId,
    dueDate,
    dueTime,
    source: source === undefined ? undefined : normalizeSource(source),
  };
}

// --- Colegas ------------------------------------------------------------------

/** Propriedade de quem está ativo e lotado; `null` para os demais. */
function activePropertyOf(userId) {
  const member = members.get(userId);

  return member?.status === "active" && member.propertyId ? member.propertyId : null;
}

/** Colega ativo da mesma propriedade de quem cria (FR-007). */
function isEligible(assigneeId, userId) {
  const property = activePropertyOf(userId);

  return property !== null && activePropertyOf(assigneeId) === property;
}

function normalizeSearchValue(value = "") {
  return String(value)
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .trim()
    .toLowerCase();
}

const collator = new Intl.Collator("pt-BR");

function readPositiveInteger(value, fallback, max) {
  if (value === undefined) return fallback;
  if (!Number.isInteger(value) || value < 1 || (max !== undefined && value > max)) return null;

  return value;
}

function presentOption(member) {
  const option = { id: member.id, name: member.name };
  if (member.jobTitle?.name) option.jobTitleName = member.jobTitle.name;

  return option;
}

// --- Apresentação ------------------------------------------------------------

function pad(value) {
  return String(value).padStart(2, "0");
}

// Atraso no horário do aparelho, só no mock: no servidor, vale `TASKS_TIME_ZONE`.
function isOverdue(task, now = new Date()) {
  if (task.status === TASK_STATUS.DONE || !task.dueDate) return false;
  const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  if (!task.dueTime) return today > task.dueDate;
  const minute = `${pad(now.getHours())}:${pad(now.getMinutes())}`;

  return `${today}T${minute}` > `${task.dueDate}T${task.dueTime}`;
}

function present(task) {
  const view = {
    id: task.id,
    title: task.title,
    status: task.status,
    reminder: task.createdById === task.assigneeId,
    createdById: task.createdById,
    assigneeId: task.assigneeId,
    overdue: isOverdue(task),
    createdAt: task.createdAt,
  };
  for (const name of ["description", "dueDate", "dueTime", "source"]) {
    if (task[name] !== undefined) view[name] = task[name];
  }

  return view;
}

// --- Operações ----------------------------------------------------------------

export async function createTask(input = {}, idempotencyKey, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_CREATE);

  if (typeof idempotencyKey !== "string" || !idempotencyKey) {
    throw validationError("Idempotency-Key", REASONS.REQUIRED);
  }
  if (idempotencyKey.length > IDEMPOTENCY_KEY_MAX_LENGTH) {
    throw validationError("Idempotency-Key", REASONS.INVALID_FORMAT);
  }

  // A mesma chave da mesma pessoa devolve a tarefa já criada; o corpo é ignorado.
  const key = `${context.userId}\u0000${idempotencyKey}`;
  if (tasksByKey.has(key)) return present(tasks.get(tasksByKey.get(key)));

  const fields = validateInput(input, context.userId);
  sequence += 1;
  const task = {
    ...fields,
    id: `task-mock-${sequence}`,
    status: TASK_STATUS.TODO,
    createdById: context.userId,
    createdAt: new Date().toISOString(),
  };
  tasks.set(task.id, task);
  tasksByKey.set(key, task.id);

  return present(task);
}

export async function getTask(taskId, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  const task = tasks.get(taskId);
  if (!task || ![task.createdById, task.assigneeId].includes(context.userId)) throw notFound();

  return present(task);
}

/** `listAssigneeOptions`: colegas ativos da propriedade de quem pede, sem ele. */
export async function listAssigneeOptions({ search, page, pageSize } = {}, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_CREATE);

  const term = typeof search === "string" ? search.trim() : "";
  if (term && (term.length < ASSIGNEE_SEARCH_MIN_LENGTH || term.length > ASSIGNEE_SEARCH_MAX_LENGTH)) {
    throw validationError("search", REASONS.INVALID_FORMAT);
  }
  const requestedPage = readPositiveInteger(page, 1);
  if (requestedPage === null) throw validationError("page", REASONS.INVALID_FORMAT);
  const size = readPositiveInteger(pageSize, ASSIGNEE_OPTIONS_PAGE_SIZE, 100);
  if (size === null) throw validationError("pageSize", REASONS.INVALID_FORMAT);

  if (scenario === TASKS_MOCK_SCENARIOS.ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível.");
  }
  const property = scenario === TASKS_MOCK_SCENARIOS.EMPTY ? null : activePropertyOf(context.userId);
  const normalizedTerm = normalizeSearchValue(term);
  const colleagues = property
    ? [...members.values()]
        .filter((member) => member.id !== context.userId && activePropertyOf(member.id) === property)
        .filter((member) => !normalizedTerm || normalizeSearchValue(member.name).includes(normalizedTerm))
        .sort((a, b) => collator.compare(a.name, b.name) || a.id.localeCompare(b.id))
    : [];

  const totalItems = colleagues.length;
  const totalPages = Math.ceil(totalItems / size);
  const effectivePage = totalPages > 0 ? Math.min(requestedPage, totalPages) : requestedPage;
  const start = (effectivePage - 1) * size;

  return {
    items: colleagues.slice(start, start + size).map(presentOption),
    pagination: { page: effectivePage, pageSize: size, totalItems, totalPages },
  };
}
