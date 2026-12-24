import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import { buildInitialChatMembers, MOCK_CHAT_ACCOUNT_IDS } from "../mocks/fixtures/chat-fixtures";
import { findPermissionsByRoles } from "../mocks/fixtures/permissions-fixtures";
import { MOCK_PROPERTIES } from "../mocks/fixtures/properties-fixtures";
import { buildInitialUsers } from "../mocks/fixtures/users-fixtures";
import { addMockNotification } from "../notifications/notifications-service.mock";
import {
  NOTIFICATION_MODULES,
  NOTIFICATION_SCREENS,
  NOTIFICATION_TYPES,
} from "../notifications/notification-types";
import { PERMISSIONS } from "../permissions/permissions-service";
import {
  ASSIGNEE_OPTIONS_PAGE_SIZE,
  ASSIGNEE_SEARCH_MAX_LENGTH,
  ASSIGNEE_SEARCH_MIN_LENGTH,
  MY_TASKS_PAGE_SIZE,
  TASK_BOXES,
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_DUE_GROUPS,
  TASK_ERROR_CODES,
  TASK_RETURN_REASON_MAX_LENGTH,
  TASK_SEARCH_BOXES,
  TASK_SEARCH_DUE,
  TASK_SEARCH_MAX_LENGTH,
  TASK_SEARCH_MIN_LENGTH,
  TASK_SEARCH_PAGE_SIZE,
  TASK_SEARCH_SCOPES,
  TASK_SEARCH_STATUS,
  TASK_SECTIONS,
  TASK_STATUS,
  TASK_TITLE_MAX_LENGTH,
  TASK_VALIDATION_REASONS as REASONS,
  TEAM_MEMBER_TASKS_PAGE_SIZE,
} from "./tasks-types";

// Mock de cliente do Serviço de Gerenciamento de Tarefas (SPEC-035 e SPEC-036,
// ADR-021), com o comportamento mínimo do contrato `gerenciamento-de-tarefas.openapi.yaml`:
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
// Minhas tarefas (SPEC-036): os blocos, os grupos, a ordem e as contagens de
// `listMyTasks`, a `version` de cada tarefa e as alterações, com 404 para quem
// não vê a tarefa, 409 para a ação que não cabe, 428 sem versão e 412 com a
// versão antiga. "Hoje" e o atraso são os do aparelho, só no mock.
//
// Painel da equipe (SPEC-038): `gestor@sura.test` responde pelos setores do
// Hotel de Manaus com gente nas fixtures e pela Recepção de outra propriedade,
// que mostra o filtro e a pessoa a quem ele não atribui (TAR 38.16);
// `gestor-setor@sura.test` responde só pelo Financeiro da Sede. A equipe são os
// usuários ativos das fixtures nessas unidades, e o gestor lê as tarefas
// atribuídas a eles, sem nenhuma ação que não seja de quem criou (409).
//
// Busca (SPEC-039): o texto sem acento e sem caixa, pelo começo das palavras, só
// no que quem pede vê, com os filtros e a ordem do servidor. Com `scope = team`,
// as tarefas atribuídas à equipe do gestor por outra pessoa, sem os lembretes
// dela; quem não é gestor recebe 403 `TASK_TEAM_NOT_MANAGER`.
//
// `context` é `{ roles, userId }` de quem pergunta; na API, o servidor o obtém
// do token. As permissões vêm do papel, pelas fixtures de permissões.
//
// Avisos (SPEC-037, história 2): criar para um colega, trocar o responsável,
// concluir, devolver e mudar o prazo põem o aviso na central do mock de
// Notificações, com as regras e os textos do servidor. Os avisos de prazo
// (história 1) não são simulados: dependem da rotina do servidor.

const INPUT_FIELDS = new Set(["title", "description", "assigneeId", "dueDate", "dueTime", "source"]);
const SOURCE_FIELDS = new Set(["type", "conversationId", "messageId"]);
const IDEMPOTENCY_KEY_MAX_LENGTH = 255;
const IDENTIFIER_MAX_LENGTH = 64;
const DATE_PATTERN = /^\d{4}-\d{2}-\d{2}$/;
const TIME_PATTERN = /^([01][0-9]|2[0-3]):[0-5][0-9]$/;
const UPDATE_FIELDS = new Set(["title", "description", "assigneeId", "dueDate", "dueTime"]);
const PAGE_SIZE_MAX = 100;
const COMPLETED_WINDOW_MS = 30 * 24 * 60 * 60 * 1000;
const DUE_GROUP_ORDER = Object.values(TASK_DUE_GROUPS);

let tasks;
let tasksByKey;
let sequence;
let noticeSequence = 0;
let members;
let scenario;

/**
 * Variações da escolha do responsável, do Painel da equipe e da busca: `"empty"`
 * (nenhum colega, equipe sem ninguém) e `"error"`.
 */
export const TASKS_MOCK_SCENARIOS = Object.freeze({ EMPTY: "empty", ERROR: "error" });

/**
 * Liga uma variação de `listAssigneeOptions`, de `getTeamPanel` e de `searchTasks`
 * até o próximo `resetTasksMock`: `"empty"` devolve a lista de colegas ou a equipe
 * vazia, e `"error"`, HTTP 503 (TAR 39.11). `null` desliga.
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

function actionNotAllowed() {
  return error(
    409,
    TASK_ERROR_CODES.TASK_ACTION_NOT_ALLOWED,
    "Esta ação não está disponível para esta tarefa.",
  );
}

function requireVersion(version) {
  if (version === undefined || version === null) {
    throw error(
      428,
      TASK_ERROR_CODES.PRECONDITION_REQUIRED,
      "Informe a versão da tarefa no header If-Match.",
    );
  }
}

function requireCurrentVersion(task, version) {
  if (version !== task.version) {
    throw error(
      412,
      TASK_ERROR_CODES.PRECONDITION_FAILED,
      "A tarefa foi alterada por outra pessoa. Recarregue e tente novamente.",
    );
  }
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

function isoDate(date) {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

// Atraso no horário do aparelho, só no mock: no servidor, vale `TASKS_TIME_ZONE`.
function isOverdue(task, now = new Date()) {
  if (task.status === TASK_STATUS.DONE || !task.dueDate) return false;
  const today = isoDate(now);
  if (!task.dueTime) return today > task.dueDate;
  const minute = `${pad(now.getHours())}:${pad(now.getMinutes())}`;

  return `${today}T${minute}` > `${task.dueDate}T${task.dueTime}`;
}

/** Grupo do item aberto, pela regra da D11. */
function dueGroupOf(task, now) {
  if (!task.dueDate) return TASK_DUE_GROUPS.NO_DUE_DATE;
  if (isOverdue(task, now)) return TASK_DUE_GROUPS.OVERDUE;

  return task.dueDate === isoDate(now) ? TASK_DUE_GROUPS.TODAY : TASK_DUE_GROUPS.UPCOMING;
}

const isReturned = (task) => task.assigneeId === undefined;

/** `TaskPerson`: com o cargo só no detalhe (D23). A foto não existe nas fixtures. */
function personOf(userId, { withJobTitle = false } = {}) {
  const member = members.get(userId);
  if (!member) return undefined;
  const person = { id: member.id, name: member.name };
  if (withJobTitle && member.jobTitle?.name) person.jobTitleName = member.jobTitle.name;

  return person;
}

/** Copia para `view` os campos presentes: o ausente não aparece na resposta. */
function assignPresent(view, fields) {
  for (const [name, value] of Object.entries(fields)) {
    if (value !== undefined) view[name] = value;
  }

  return view;
}

function present(task) {
  const view = {
    id: task.id,
    title: task.title,
    status: task.status,
    reminder: task.createdById === task.assigneeId,
    returned: isReturned(task),
    createdById: task.createdById,
    overdue: isOverdue(task),
    createdAt: task.createdAt,
    version: task.version,
  };

  return assignPresent(view, {
    assigneeId: task.assigneeId,
    description: task.description,
    dueDate: task.dueDate,
    dueTime: task.dueTime,
    source: task.source,
    completedAt: task.completedAt,
    returnInfo: task.returnInfo && { ...task.returnInfo },
  });
}

/** `getTask`: a tarefa com as pessoas e os cargos (D10 e D23). */
function presentDetail(task) {
  const view = present(task);
  assignPresent(view, {
    createdBy: personOf(task.createdById, { withJobTitle: true }),
    assignee: personOf(task.assigneeId, { withJobTitle: true }),
  });
  if (view.returnInfo) {
    assignPresent(view.returnInfo, {
      returnedBy: personOf(view.returnInfo.returnedById, { withJobTitle: true }),
    });
  }

  return view;
}

/** `TaskListItem`: só a pessoa que o bloco mostra, com o nome (D10 e D22). */
function presentItem(task, box, now) {
  const view = {
    id: task.id,
    title: task.title,
    status: task.status,
    reminder: task.createdById === task.assigneeId,
    returned: isReturned(task),
    overdue: isOverdue(task, now),
    version: task.version,
  };
  const isSent = box === TASK_BOXES.SENT;

  return assignPresent(view, {
    dueDate: task.dueDate,
    dueTime: task.dueTime,
    dueGroup: task.status === TASK_STATUS.DONE ? undefined : dueGroupOf(task, now),
    completedAt: task.completedAt,
    createdBy: box === TASK_BOXES.RECEIVED ? personOf(task.createdById) : undefined,
    assignee: isSent ? personOf(task.assigneeId) : undefined,
    returnedBy: isSent ? personOf(task.returnInfo?.returnedById) : undefined,
  });
}

// --- Quem vê, blocos e ordem ----------------------------------------------------

/** Quem criou ou o responsável: quem tem papel na tarefa e ações nela. */
const hasRole = (task, userId) => [task.createdById, task.assigneeId].includes(userId);

/**
 * A tarefa que quem pede vê; as demais e a excluída não existem para ele. A
 * terceira via é a do gestor do responsável (SPEC-038, D5): ele lê a tarefa
 * atribuída a alguém da equipe, nunca o lembrete, e não ganha ação nenhuma.
 */
function visibleTask(taskId, userId) {
  const task = tasks.get(taskId);
  if (!task || task.deletedAt) throw notFound();
  if (hasRole(task, userId)) return task;
  const isReminder = task.createdById === task.assigneeId;
  if (task.assigneeId && !isReminder && isInTeamOf(userId, task.assigneeId)) return task;

  throw notFound();
}

/** A alteração de quem só lê, como o gestor, devolve 409 (SPEC-038, D5). */
function requireRole(task, userId) {
  if (!hasRole(task, userId)) throw actionNotAllowed();
}

function boxOf(task, userId) {
  if (task.assigneeId === userId) {
    return task.createdById === userId ? TASK_BOXES.REMINDERS : TASK_BOXES.RECEIVED;
  }

  return task.createdById === userId ? TASK_BOXES.SENT : null;
}

/** Prazo do item aberto para a ordem: sem hora, o fim do dia (FR-003). */
function dueKeyOf(task) {
  return task.dueDate ? `${task.dueDate}T${task.dueTime ?? "24:00"}` : "";
}

// `sort` é estável: no empate, vale a ordem de criação, a do `Map`.
function compareOpen(a, b, now) {
  const byGroup =
    DUE_GROUP_ORDER.indexOf(dueGroupOf(a, now)) - DUE_GROUP_ORDER.indexOf(dueGroupOf(b, now));

  return byGroup || dueKeyOf(a).localeCompare(dueKeyOf(b));
}

function paginate(all, requestedPage, size) {
  const totalItems = all.length;
  const totalPages = Math.ceil(totalItems / size);
  const page = totalPages > 0 ? Math.min(requestedPage, totalPages) : requestedPage;
  const start = (page - 1) * size;

  return {
    items: all.slice(start, start + size),
    pagination: { page, pageSize: size, totalItems, totalPages },
  };
}

/** Grava a alteração com a versão seguinte. */
function save(task, changes) {
  const next = { ...task, ...changes, version: task.version + 1 };
  tasks.set(task.id, next);

  return next;
}

// --- Avisos (SPEC-037) ----------------------------------------------------------

// Título, resumo com quem agiu e resumo sem ele, como no catálogo do Serviço de
// Notificações (TAR 37.10).
const NOTICE_TEXTS = Object.freeze({
  [NOTIFICATION_TYPES.TASK_ASSIGNED]: ["Nova tarefa", (name) => `${name} te enviou uma tarefa.`],
  [NOTIFICATION_TYPES.TASK_COMPLETED]: [
    "Tarefa concluída",
    (name) => `${name} concluiu uma tarefa que você enviou.`,
  ],
  [NOTIFICATION_TYPES.TASK_RETURNED]: [
    "Tarefa devolvida",
    (name) => `${name} devolveu uma tarefa que você enviou.`,
  ],
  [NOTIFICATION_TYPES.TASK_REASSIGNED]: [
    "Tarefa passada a outra pessoa",
    (name) => `${name} passou uma tarefa sua para outra pessoa.`,
  ],
  [NOTIFICATION_TYPES.TASK_DUE_DATE_CHANGED]: [
    "Prazo alterado",
    (name) => `${name} mudou o prazo de uma tarefa sua.`,
  ],
});

/** Põe o aviso na central de quem recebe; quem agiu não é avisado (FR-005). */
function notify(type, task, recipientId, actorId) {
  if (!recipientId || recipientId === actorId) return;
  const [title, summary] = NOTICE_TEXTS[type];
  const actor = personOf(actorId);
  noticeSequence += 1;
  addMockNotification(recipientId, {
    id: `aviso-tarefa-${noticeSequence}`,
    type,
    module: NOTIFICATION_MODULES.TASKS,
    title,
    summary: summary(actor?.name ?? "Um colega"),
    ...(actor ? { actor } : {}),
    occurredAt: new Date().toISOString(),
    itemId: task.id,
    target: { screen: NOTIFICATION_SCREENS.TASK_DETAIL, params: { taskId: task.id } },
  });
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
    version: 1,
  };
  tasks.set(task.id, task);
  tasksByKey.set(key, task.id);
  notify(NOTIFICATION_TYPES.TASK_ASSIGNED, task, task.assigneeId, context.userId);

  return present(task);
}

export async function getTask(taskId, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  return presentDetail(visibleTask(taskId, context.userId));
}

/** `listMyTasks`: uma página de um bloco, com as contagens do bloco inteiro (D3). */
export async function listMyTasks({ box, section, page, pageSize } = {}, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  if (!Object.values(TASK_BOXES).includes(box)) {
    throw validationError("box", box === undefined ? REASONS.REQUIRED : REASONS.INVALID_FORMAT);
  }

  return pageOfBox(context.userId, box, { section, page, pageSize });
}

/** A página de um bloco de `userId`, com as contagens, para `listMyTasks` e a equipe. */
function pageOfBox(userId, box, { section, page, pageSize }) {
  if (section !== undefined && !Object.values(TASK_SECTIONS).includes(section)) {
    throw validationError("section", REASONS.INVALID_FORMAT);
  }
  const requestedPage = readPositiveInteger(page, 1);
  if (requestedPage === null) throw validationError("page", REASONS.INVALID_FORMAT);
  const size = readPositiveInteger(pageSize, MY_TASKS_PAGE_SIZE, PAGE_SIZE_MAX);
  if (size === null) throw validationError("pageSize", REASONS.INVALID_FORMAT);

  const now = new Date();
  const inBox = [...tasks.values()].filter(
    (task) => !task.deletedAt && boxOf(task, userId) === box,
  );
  const open = inBox
    .filter((task) => task.status !== TASK_STATUS.DONE)
    .sort((a, b) => compareOpen(a, b, now));
  const completed = inBox
    .filter(
      (task) =>
        task.status === TASK_STATUS.DONE &&
        Date.parse(task.completedAt) >= now.getTime() - COMPLETED_WINDOW_MS,
    )
    .sort((a, b) => b.completedAt.localeCompare(a.completedAt));

  const counts = Object.fromEntries(DUE_GROUP_ORDER.map((group) => [group, 0]));
  for (const task of open) counts[dueGroupOf(task, now)] += 1;
  counts.completed = completed.length;

  const result = paginate(
    section === TASK_SECTIONS.COMPLETED ? completed : open,
    requestedPage,
    size,
  );

  return {
    items: result.items.map((task) => presentItem(task, box, now)),
    counts,
    pagination: result.pagination,
  };
}

/** Confere o corpo de `updateTask` e devolve só os campos enviados, normalizados. */
function validateChanges(changes) {
  const names = Object.keys(changes ?? {});
  const unknown = names.find((name) => !UPDATE_FIELDS.has(name));
  if (unknown) throw validationError(unknown);
  if (names.length === 0) throw validationError("body", REASONS.EMPTY_UPDATE);

  const fields = {};
  if (names.includes("title")) fields.title = normalizeTitle(changes.title);
  if (names.includes("description")) {
    const { description } = changes;
    if (
      description !== null &&
      (typeof description !== "string" || description.length > TASK_DESCRIPTION_MAX_LENGTH)
    ) {
      throw validationError("description", REASONS.INVALID_FORMAT);
    }
    fields.description = description || undefined;
  }
  if (names.includes("assigneeId")) {
    if (!isIdentifier(changes.assigneeId)) {
      throw validationError("assigneeId", REASONS.INVALID_FORMAT);
    }
    fields.assigneeId = changes.assigneeId;
  }
  if (names.includes("dueDate")) {
    if (changes.dueDate !== null && !isRealDate(changes.dueDate)) {
      throw validationError("dueDate", REASONS.INVALID_FORMAT);
    }
    fields.dueDate = changes.dueDate ?? undefined;
  }
  if (names.includes("dueTime")) {
    const { dueTime } = changes;
    if (dueTime !== null && (typeof dueTime !== "string" || !TIME_PATTERN.test(dueTime))) {
      throw validationError("dueTime", REASONS.INVALID_FORMAT);
    }
    fields.dueTime = dueTime ?? undefined;
  }

  return fields;
}

/** `updateTask`: edição e troca do responsável, só por quem criou (D6). */
export async function updateTask(taskId, changes, version, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_UPDATE);

  const fields = validateChanges(changes);
  const task = visibleTask(taskId, context.userId);
  requireRole(task, context.userId);
  if (task.createdById !== context.userId) throw actionNotAllowed();
  requireVersion(version);

  const next = { ...task, ...fields };
  if (!next.dueDate) {
    // Limpar o prazo limpa a hora; a hora enviada sem prazo é recusada.
    if (fields.dueTime) throw validationError("dueTime", REASONS.DUE_TIME_WITHOUT_DATE);
    next.dueTime = undefined;
  }
  if (next.assigneeId !== task.assigneeId) {
    if (next.assigneeId !== context.userId && !isEligible(next.assigneeId, context.userId)) {
      throw validationError("assigneeId", REASONS.ASSIGNEE_NOT_ELIGIBLE);
    }
    next.returnInfo = undefined;
  }
  // O pedido que não muda nada devolve a tarefa, mesmo com a versão antiga (D4).
  if ([...UPDATE_FIELDS].every((name) => next[name] === task[name])) return present(task);
  requireCurrentVersion(task, version);

  const saved = save(task, next);
  if (saved.assigneeId !== task.assigneeId) {
    notify(NOTIFICATION_TYPES.TASK_ASSIGNED, saved, saved.assigneeId, context.userId);
    notify(NOTIFICATION_TYPES.TASK_REASSIGNED, saved, task.assigneeId, context.userId);
  } else if (saved.dueDate !== task.dueDate || saved.dueTime !== task.dueTime) {
    notify(NOTIFICATION_TYPES.TASK_DUE_DATE_CHANGED, saved, saved.assigneeId, context.userId);
  }

  return present(saved);
}

/** Se quem pede pode levar a tarefa ao status, pela tabela da D7. */
function canChangeStatus(task, status, userId) {
  if (status === TASK_STATUS.DONE) return true;
  if (task.status === TASK_STATUS.DONE) return status === TASK_STATUS.TODO;

  return task.assigneeId === userId;
}

/** `changeTaskStatus`: andamento, conclusão e reabertura (D7). */
export async function changeTaskStatus(taskId, status, version, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_UPDATE);

  if (!Object.values(TASK_STATUS).includes(status)) {
    throw validationError("status", REASONS.INVALID_FORMAT);
  }
  const task = visibleTask(taskId, context.userId);
  requireRole(task, context.userId);
  // Toque duplo: o status que a tarefa já tem não muda nada, antes da versão (D4).
  if (task.status === status) return present(task);
  requireVersion(version);
  if (!canChangeStatus(task, status, context.userId)) throw actionNotAllowed();
  requireCurrentVersion(task, version);

  const saved = save(task, {
    status,
    completedAt: status === TASK_STATUS.DONE ? new Date().toISOString() : undefined,
  });
  // Só concluir avisa; andamento e reabertura, não (cenário 2.7).
  if (status === TASK_STATUS.DONE) {
    notify(NOTIFICATION_TYPES.TASK_COMPLETED, saved, saved.createdById, context.userId);
  }

  return present(saved);
}

/** `returnTask`: só o responsável, na tarefa aberta que outra pessoa criou (D5). */
export async function returnTask(taskId, reason, version, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_UPDATE);

  if (reason !== undefined && typeof reason !== "string") {
    throw validationError("reason", REASONS.INVALID_FORMAT);
  }
  const trimmed = reason?.trim();
  if (!trimmed) throw validationError("reason", REASONS.REQUIRED);
  if (trimmed.length > TASK_RETURN_REASON_MAX_LENGTH) {
    throw validationError("reason", REASONS.INVALID_FORMAT);
  }
  const task = visibleTask(taskId, context.userId);
  requireRole(task, context.userId);
  if (boxOf(task, context.userId) !== TASK_BOXES.RECEIVED || task.status === TASK_STATUS.DONE) {
    throw actionNotAllowed();
  }
  requireVersion(version);
  requireCurrentVersion(task, version);

  const saved = save(task, {
    assigneeId: undefined,
    status: TASK_STATUS.TODO,
    returnInfo: {
      returnedById: context.userId,
      returnedAt: new Date().toISOString(),
      reason: trimmed,
    },
  });
  // Sem o motivo no aviso (D2).
  notify(NOTIFICATION_TYPES.TASK_RETURNED, saved, saved.createdById, context.userId);
}

/** `deleteTask`: exclusão lógica, só do lembrete de quem pede (D9). */
export async function deleteTask(taskId, version, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_UPDATE);

  const task = visibleTask(taskId, context.userId);
  requireRole(task, context.userId);
  if (boxOf(task, context.userId) !== TASK_BOXES.REMINDERS) throw actionNotAllowed();
  requireVersion(version);
  requireCurrentVersion(task, version);

  save(task, { deletedAt: new Date().toISOString() });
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

  const result = paginate(colleagues, requestedPage, size);

  return { items: result.items.map(presentOption), pagination: result.pagination };
}

// --- Painel da equipe (SPEC-038) -------------------------------------------------

// Unidades de cada gestor de teste: [índice da propriedade, setor].
const MANAGED_UNITS = Object.freeze({
  [MOCK_CHAT_ACCOUNT_IDS.manager]: [
    [3, "Recepção"],
    [3, "Governança"],
    [3, "Copa"],
    [3, "Manutenção"],
    [7, "Recepção"],
  ],
  [MOCK_CHAT_ACCOUNT_IDS.sectorManager]: [[0, "Financeiro"]],
});

// Pessoas com vínculo oficial nas fixtures de usuários, com propriedade e setor.
const TEAM_PEOPLE = buildInitialUsers()
  .filter((user) => user.officialLink)
  .map((user) => ({
    id: user.id,
    name: user.name,
    active: user.status === "active",
    propertyId: user.officialLink.property.id,
    propertyName: user.officialLink.property.name,
    sectorId: user.officialLink.sector.id,
    sectorName: user.officialLink.sector.name,
    jobTitleName: user.officialLink.jobTitle?.name,
  }));

function teamNotManager() {
  return error(403, TASK_ERROR_CODES.TASK_TEAM_NOT_MANAGER, "Você não é gestor de uma equipe.", {});
}

/** `TeamUnit`s do gestor, pelo nome da propriedade e do setor, como Estrutura. */
function managedUnitsOf(userId) {
  const units = (MANAGED_UNITS[userId] ?? []).flatMap(([propertyIndex, sectorName]) => {
    const property = MOCK_PROPERTIES[propertyIndex];
    const sector = TEAM_PEOPLE.find(
      (person) => person.propertyId === property.id && person.sectorName === sectorName,
    );
    if (!sector) return [];

    return [
      {
        propertyId: property.id,
        propertyName: property.name,
        sectorId: sector.sectorId,
        sectorName,
      },
    ];
  });

  return units.sort(
    (a, b) =>
      collator.compare(a.propertyName, b.propertyName) || collator.compare(a.sectorName, b.sectorName),
  );
}

const inUnit = (person, unit) =>
  person.propertyId === unit.propertyId && person.sectorId === unit.sectorId;

/** Se `userId` é da equipe do gestor agora: ativo, numa das unidades dele e outra pessoa. */
function isInTeamOf(managerId, userId) {
  if (managerId === userId) return false;
  const person = TEAM_PEOPLE.find((candidate) => candidate.id === userId);

  return Boolean(person?.active && managedUnitsOf(managerId).some((unit) => inUnit(person, unit)));
}

/** A unidade do filtro, conferida contra as do gestor (FR-008). */
function chosenUnits(units, propertyId, sectorId) {
  for (const [field, value] of [
    ["propertyId", propertyId],
    ["sectorId", sectorId],
  ]) {
    if (value !== undefined && (typeof value !== "string" || !isIdentifier(value))) {
      throw validationError(field, REASONS.INVALID_FORMAT);
    }
  }
  if (propertyId === undefined && sectorId === undefined) return units;
  if (propertyId === undefined) throw validationError("propertyId", REASONS.REQUIRED);
  const chosen = units.filter(
    (unit) => unit.propertyId === propertyId && (sectorId === undefined || unit.sectorId === sectorId),
  );
  if (chosen.length === 0) {
    throw validationError(sectorId === undefined ? "propertyId" : "sectorId", REASONS.INVALID_FORMAT);
  }

  return chosen;
}

/** Concluída até o prazo: com hora, até o minuto; sem hora, até o fim do dia (D4). */
function concludedOnTime(task) {
  const completed = new Date(task.completedAt);
  const day = isoDate(completed);
  if (!task.dueTime) return day <= task.dueDate;

  return `${day}T${pad(completed.getHours())}:${pad(completed.getMinutes())}` <= `${task.dueDate}T${task.dueTime}`;
}

/** Atribuída a alguém da equipe por outra pessoa, e não excluída (data-model.md). */
const assignedToTeam = (task, ids) =>
  !task.deletedAt && ids.has(task.assigneeId) && task.createdById !== task.assigneeId;

/** `getTeamAccess`: se quem pede é gestor de alguma unidade. */
export async function getTeamAccess(context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  return { isManager: managedUnitsOf(context.userId).length > 0 };
}

/** `getTeamPanel`: indicadores, unidades e pessoas, pelo nome e sem ranking (FR-005). */
export async function getTeamPanel({ propertyId, sectorId } = {}, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  const units = managedUnitsOf(context.userId);
  if (units.length === 0) throw teamNotManager();
  const chosen = chosenUnits(units, propertyId, sectorId);
  if (scenario === TASKS_MOCK_SCENARIOS.ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível.");
  }

  const people =
    scenario === TASKS_MOCK_SCENARIOS.EMPTY
      ? []
      : TEAM_PEOPLE.filter(
          (person) =>
            person.active &&
            person.id !== context.userId &&
            chosen.some((unit) => inUnit(person, unit)),
        ).sort((a, b) => collator.compare(a.name, b.name) || a.id.localeCompare(b.id));
  const ids = new Set(people.map((person) => person.id));
  const now = new Date();
  const ofTeam = [...tasks.values()].filter((task) => assignedToTeam(task, ids));
  const open = ofTeam.filter((task) => task.status !== TASK_STATUS.DONE);
  const completed = ofTeam.filter(
    (task) =>
      task.status === TASK_STATUS.DONE &&
      Date.parse(task.completedAt) >= now.getTime() - COMPLETED_WINDOW_MS,
  );
  const withDue = completed.filter((task) => task.dueDate);
  const onTime = withDue.filter(concludedOnTime).length;
  const managerProperty = activePropertyOf(context.userId);

  return {
    indicators: {
      open: open.length,
      overdue: open.filter((task) => isOverdue(task, now)).length,
      completedLast30Days: completed.length,
      // Metade para cima, nulo sem nenhuma concluída com prazo (D4).
      onTimePercent:
        withDue.length === 0 ? null : Math.floor((onTime * 200 + withDue.length) / (withDue.length * 2)),
    },
    units,
    members: people.map((person) => {
      const mine = open.filter((task) => task.assigneeId === person.id);

      return assignPresent(
        {
          id: person.id,
          name: person.name,
          propertyName: person.propertyName,
          openCount: mine.length,
          overdueCount: mine.filter((task) => isOverdue(task, now)).length,
          canAssign: managerProperty !== null && person.propertyId === managerProperty,
        },
        { jobTitleName: person.jobTitleName },
      );
    }),
    generatedAt: now.toISOString(),
  };
}

/** `listTeamMemberTasks`: o bloco "Recebidas" da pessoa, só para leitura (D5). */
export async function listTeamMemberTasks(userId, { section, page, pageSize } = {}, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  if (managedUnitsOf(context.userId).length === 0) throw teamNotManager();
  if (!isInTeamOf(context.userId, userId)) throw notFound();

  return pageOfBox(userId, TASK_BOXES.RECEIVED, {
    section,
    page,
    pageSize: pageSize ?? TEAM_MEMBER_TASKS_PAGE_SIZE,
  });
}

/**
 * `getTaskSummary` (SPEC-030, T073): a operação interna que o Serviço de Chat chama
 * com o token de serviço; o aparelho nunca a chama. Existe só para o mock do Chat
 * conferir a tarefa do aviso. Excluída, inexistente ou lembrete, que só quem criou pode
 * ver (ADR-047, item 4): `null` (HTTP 404 na API).
 */
export function mockTaskSummaryOf(taskId) {
  const task = tasks.get(String(taskId ?? ""));
  if (!task || task.deletedAt || task.createdById === task.assigneeId) return null;

  return {
    id: task.id,
    title: task.title,
    createdById: task.createdById,
    createdAt: task.createdAt,
    ...(task.source ? { source: { ...task.source } } : {}),
  };
}

// --- Busca (SPEC-039) ----------------------------------------------------------

const SEARCH_STATUS_MAX_ITEMS = 4;

/** Palavras do texto sem acento e sem caixa, com os símbolos como espaço (D2). */
function searchWordsOf(value = "") {
  return normalizeSearchValue(value)
    .replace(/[^\p{L}\p{N}]+/gu, " ")
    .split(" ")
    .filter(Boolean);
}

function readScope(scope) {
  if (scope === undefined || scope === TASK_SEARCH_SCOPES.MINE) return TASK_SEARCH_SCOPES.MINE;
  if (scope === TASK_SEARCH_SCOPES.TEAM) return TASK_SEARCH_SCOPES.TEAM;
  throw validationError("scope", REASONS.INVALID_FORMAT);
}

/** O alcance da busca (D3): o que a pessoa vê ou, em `team`, as tarefas da equipe dela. */
function tasksInReach(scope, userId) {
  if (scope !== TASK_SEARCH_SCOPES.TEAM) return visibleTasks(userId);
  if (managedUnitsOf(userId).length === 0) throw teamNotManager();
  const team = new Set(
    TEAM_PEOPLE.filter((person) => isInTeamOf(userId, person.id)).map((person) => person.id),
  );

  return [...tasks.values()].filter((task) => assignedToTeam(task, team));
}

function readPage(page, pageSize) {
  const requestedPage = readPositiveInteger(page, 1);
  if (requestedPage === null) throw validationError("page", REASONS.INVALID_FORMAT);
  const size = readPositiveInteger(pageSize, TASK_SEARCH_PAGE_SIZE, PAGE_SIZE_MAX);
  if (size === null) throw validationError("pageSize", REASONS.INVALID_FORMAT);

  return { requestedPage, size };
}

/** Confere os parâmetros de `searchTasks` na ordem do servidor. */
function validateSearch({ q, status = [], assigneeId, due, dueFrom, dueTo }) {
  // Em caracteres, como o servidor: um emoji conta um.
  if (
    q !== undefined &&
    (typeof q !== "string" ||
      [...q].length < TASK_SEARCH_MIN_LENGTH ||
      [...q].length > TASK_SEARCH_MAX_LENGTH)
  ) {
    throw validationError("q", REASONS.INVALID_FORMAT);
  }
  const statuses = Array.isArray(status) ? status : [status];
  if (
    statuses.length > SEARCH_STATUS_MAX_ITEMS ||
    statuses.some((value) => !Object.values(TASK_SEARCH_STATUS).includes(value)) ||
    new Set(statuses).size !== statuses.length
  ) {
    throw validationError("status", REASONS.INVALID_FORMAT);
  }
  if (assigneeId !== undefined && !isIdentifier(assigneeId)) {
    throw validationError("assigneeId", REASONS.INVALID_FORMAT);
  }
  if (due !== undefined && !Object.values(TASK_SEARCH_DUE).includes(due)) {
    throw validationError("due", REASONS.INVALID_FORMAT);
  }
  if (dueFrom !== undefined && !isRealDate(dueFrom)) {
    throw validationError("dueFrom", REASONS.INVALID_FORMAT);
  }
  if (dueTo !== undefined && !isRealDate(dueTo)) {
    throw validationError("dueTo", REASONS.INVALID_FORMAT);
  }
  if (due !== undefined && (dueFrom !== undefined || dueTo !== undefined)) {
    throw validationError("due", REASONS.INVALID_FORMAT);
  }
  if (dueFrom !== undefined && dueTo !== undefined && dueTo < dueFrom) {
    throw validationError("dueTo", REASONS.INVALID_FORMAT);
  }
  const hasFilter =
    statuses.length > 0 ||
    [assigneeId, due, dueFrom, dueTo].some((value) => value !== undefined);
  if (q === undefined && !hasFilter) throw validationError("q", REASONS.REQUIRED);

  return { terms: q === undefined ? null : [...new Set(searchWordsOf(q))], statuses };
}

/** O que quem pede vê pela regra de `getTask`: sem a excluída. */
function visibleTasks(userId) {
  return [...tasks.values()].filter(
    (task) => !task.deletedAt && [task.createdById, task.assigneeId].includes(userId),
  );
}

function addDays(isoDay, days) {
  const [year, month, day] = isoDay.split("-").map(Number);

  return isoDate(new Date(year, month - 1, day + days));
}

function matchesDue(task, due, now) {
  const today = isoDate(now);
  if (due === TASK_SEARCH_DUE.OVERDUE) return isOverdue(task, now);
  if (due === TASK_SEARCH_DUE.TODAY) return task.dueDate === today;
  if (due === TASK_SEARCH_DUE.NEXT_7_DAYS) {
    return Boolean(task.dueDate) && task.dueDate >= today && task.dueDate <= addDays(today, 7);
  }

  return !task.dueDate;
}

function compareSearch(a, b) {
  const aDone = a.status === TASK_STATUS.DONE;
  const bDone = b.status === TASK_STATUS.DONE;
  if (aDone !== bDone) return aDone ? 1 : -1;
  if (aDone) return b.completedAt.localeCompare(a.completedAt);
  // Sem prazo, no fim; sem hora, o fim do dia.
  const key = (task) => (task.dueDate ? `${task.dueDate}T${task.dueTime ?? "24:00"}` : "\uffff");

  return key(a).localeCompare(key(b));
}

/** `TaskSearchItem`: o bloco e as duas pessoas, com o nome (D8). */
function presentSearchItem(task, scope, userId, now) {
  const view = {
    id: task.id,
    title: task.title,
    status: task.status,
    reminder: task.createdById === task.assigneeId,
    returned: isReturned(task),
    overdue: isOverdue(task, now),
    version: task.version,
    box: scope === TASK_SEARCH_SCOPES.TEAM ? TASK_SEARCH_BOXES.TEAM : boxOf(task, userId),
  };

  return assignPresent(view, {
    dueDate: task.dueDate,
    dueTime: task.dueTime,
    completedAt: task.completedAt,
    createdBy: personOf(task.createdById),
    assignee: personOf(task.assigneeId),
  });
}

/** `searchTasks`: busca por texto e filtros no que quem pede vê, ou na equipe dele. */
export async function searchTasks(params = {}, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  const scope = readScope(params.scope);
  const { terms, statuses } = validateSearch(params);
  const { requestedPage, size } = readPage(params.page, params.pageSize);
  if (scenario === TASKS_MOCK_SCENARIOS.ERROR) {
    throw error(503, "SERVICE_UNAVAILABLE", "Serviço temporariamente indisponível.");
  }

  const now = new Date();
  const found = tasksInReach(scope, context.userId)
    .filter((task) => {
      if (terms !== null) {
        const words = searchWordsOf(`${task.title} ${task.description ?? ""}`);
        if (!terms.length || !terms.every((term) => words.some((word) => word.startsWith(term)))) {
          return false;
        }
      }
      if (
        statuses.length &&
        !statuses.some((value) =>
          value === TASK_SEARCH_STATUS.RETURNED
            ? isReturned(task)
            : // A devolvida é opção própria: "A fazer" não a traz.
              task.status === value && !(value === TASK_STATUS.TODO && isReturned(task)),
        )
      ) {
        return false;
      }
      if (params.assigneeId !== undefined && task.assigneeId !== params.assigneeId) return false;
      if (params.due !== undefined && !matchesDue(task, params.due, now)) return false;
      if (params.dueFrom !== undefined && !(task.dueDate && task.dueDate >= params.dueFrom)) {
        return false;
      }

      return params.dueTo === undefined || Boolean(task.dueDate && task.dueDate <= params.dueTo);
    })
    .sort(compareSearch);

  const result = paginate(found, requestedPage, size);

  return {
    items: result.items.map((task) => presentSearchItem(task, scope, context.userId, now)),
    pagination: result.pagination,
  };
}

/** `listSearchAssignees`: quem é responsável do que a busca alcança, pelo nome (D7). */
export async function listSearchAssignees({ scope: requestedScope, search, page, pageSize } = {}, context = {}) {
  await mockLatency();
  requireAccess(context, PERMISSIONS.TASKS_READ);

  const scope = readScope(requestedScope);
  if (
    search !== undefined &&
    search !== "" &&
    (typeof search !== "string" ||
      [...search].length < TASK_SEARCH_MIN_LENGTH ||
      [...search].length > TASK_SEARCH_MAX_LENGTH)
  ) {
    throw validationError("search", REASONS.INVALID_FORMAT);
  }
  const { requestedPage, size } = readPage(page, pageSize);

  const term = normalizeSearchValue(search ?? "");
  const ids = new Set(
    tasksInReach(scope, context.userId)
      .map((task) => task.assigneeId)
      .filter(Boolean),
  );
  const people = [...ids]
    .map((id) => members.get(id))
    .filter((member) => member?.name && (!term || normalizeSearchValue(member.name).includes(term)))
    .sort((a, b) => collator.compare(a.name, b.name) || a.id.localeCompare(b.id));

  const result = paginate(people, requestedPage, size);

  return {
    items: result.items.map(presentOption),
    pagination: result.pagination,
  };
}
