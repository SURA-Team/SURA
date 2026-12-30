import * as Crypto from "expo-crypto";
import { ApiRequestError } from "@/services/http/errors";
import {
  TASK_DESCRIPTION_MAX_LENGTH,
  TASK_ERROR_CODES,
  TASK_TITLE_MAX_LENGTH,
  TASK_VALIDATION_REASONS,
} from "@/services/tasks/tasks-service";

// Modelo do formulário "Nova tarefa" (SPEC-035, história 1; frames TAR 35.01 a
// 35.09). O aplicativo só ajuda a preencher: quem decide é o servidor
// (constituição, princípio VIII), inclusive o atraso (`overdue`).
//
// O prazo é digitado com máscara, `DD/MM/AAAA` e `HH:MM` opcional (D15), e vira
// `dueDate` e `dueTime` do contrato. A chave do pedido (`Idempotency-Key`) é
// gerada ao abrir o formulário e mantida nas novas tentativas (D8): um toque
// duplo, ou uma nova tentativa depois de erro, não cria outra tarefa.

export { TASK_DESCRIPTION_MAX_LENGTH, TASK_TITLE_MAX_LENGTH };

/** Tipos de origem de `TaskSource` (D9). */
export const TASK_SOURCE_TYPES = Object.freeze({ CHAT_MESSAGE: "chatMessage" });

/** Erros de campo que a tela transforma em mensagem. */
export const TASK_FORM_ERRORS = Object.freeze({
  TITLE_REQUIRED: "title_required",
  TITLE_INVALID: "title_invalid",
  DATE_INVALID: "date_invalid",
  TIME_INVALID: "time_invalid",
  TIME_WITHOUT_DATE: "time_without_date",
  DESCRIPTION_INVALID: "description_invalid",
  ASSIGNEE_NOT_ELIGIBLE: "assignee_not_eligible",
});

/** Como a tela trata a falha de `createTask`. */
export const TASK_FAILURE = Object.freeze({
  OFFLINE: "offline",
  FORBIDDEN: "forbidden",
  VALIDATION: "validation",
  SESSION_ENDED: "session_ended",
  SERVER: "server",
});

/**
 * Estado inicial, com a chave do pedido gerada uma vez por formulário.
 * `assignee` é o colega escolhido (`AssigneeOption`), ou `null` para o lembrete.
 * `source` é a mensagem do Chat de origem (`TaskSource`), ou `null` (D9).
 *
 * Aberto a partir do Chat (história 3), `prefill` traz o texto da mensagem,
 * que vira o título e a descrição (`taskTextsFromMessage`), e a origem.
 */
export function createInitialTaskForm(newKey = () => Crypto.randomUUID(), prefill = {}) {
  const texts = prefill.text ? taskTextsFromMessage(prefill.text) : { title: "", description: "" };

  return {
    ...texts,
    assignee: prefill.assignee ?? null,
    dueDate: "",
    dueTime: "",
    source: prefill.source ?? null,
    idempotencyKey: newKey(),
  };
}

/**
 * Sem responsável: a tarefa devolvida, até quem criou escolher alguém (SPEC-036,
 * D5). É diferente de `null`, que é "Eu (lembrete)".
 */
export const UNASSIGNED = Object.freeze({ id: null });

export const isUnassigned = (assignee) => assignee?.id === null;

/** `YYYY-MM-DD` para `DD/MM/AAAA`; vazio sem prazo. */
function toFormDate(date) {
  return date ? date.split("-").reverse().join("/") : "";
}

function assigneeOfTask(task) {
  if (task.returned) return UNASSIGNED;
  if (task.reminder) return null;

  // Sem o Serviço de Usuários, a pessoa vem só com o identificador (D10).
  return task.assignee ?? { id: task.assigneeId };
}

/** Estado inicial da edição, a partir da `Task` (SPEC-036, história 3). */
export function createEditTaskForm(task) {
  return {
    title: task.title,
    description: task.description ?? "",
    assignee: assigneeOfTask(task),
    dueDate: toFormDate(task.dueDate),
    dueTime: task.dueTime ?? "",
    source: task.source ?? null,
  };
}

/** O título é de uma linha: a quebra de linha colada vira espaço. */
export function singleLineTitle(text) {
  return String(text ?? "").replace(/\r\n|\r|\n/g, " ");
}

/**
 * Texto da mensagem do Chat no formulário (cenário 3.3): o título recebe o
 * começo, em uma linha e com até `TASK_TITLE_MAX_LENGTH` caracteres, e a
 * descrição recebe o texto inteiro. Texto curto vai inteiro aos dois.
 */
export function taskTextsFromMessage(text) {
  const full = String(text ?? "");
  const title = singleLineTitle(full).trim().slice(0, TASK_TITLE_MAX_LENGTH).trimEnd();

  return { title, description: full };
}

const SOURCE_ID_MAX_LENGTH = 64;

function sourceId(value) {
  // Parâmetro de rota repetido chega como lista: vale o primeiro.
  const id = Array.isArray(value) ? value[0] : value;

  return typeof id === "string" && id.length > 0 && id.length <= SOURCE_ID_MAX_LENGTH ? id : null;
}

/**
 * Origem da tarefa a partir dos parâmetros da rota (`conversationId` e
 * `messageId`); `null` quando falta um deles ou o formato não serve (D9).
 */
export function chatSourceOf({ conversationId, messageId } = {}) {
  const conversation = sourceId(conversationId);
  const message = sourceId(messageId);
  if (!conversation || !message) return null;

  return { type: TASK_SOURCE_TYPES.CHAT_MESSAGE, conversationId: conversation, messageId: message };
}

/**
 * A conversa em que o aviso "Fulano criou a tarefa X" sai (SPEC-030, T079): a da
 * mensagem de origem ou, pelo /tarefa, só `conversationId`. `null` fora do Chat.
 */
export function noticeConversationOf({ conversationId } = {}) {
  return sourceId(conversationId);
}

function digitsOf(text, max) {
  return String(text ?? "").replace(/\D/g, "").slice(0, max);
}

/** Máscara `DD/MM/AAAA` enquanto digita. */
export function maskDate(text) {
  const digits = digitsOf(text, 8);
  if (digits.length <= 2) return digits;
  if (digits.length <= 4) return `${digits.slice(0, 2)}/${digits.slice(2)}`;

  return `${digits.slice(0, 2)}/${digits.slice(2, 4)}/${digits.slice(4)}`;
}

/** Máscara `HH:MM` enquanto digita. */
export function maskTime(text) {
  const digits = digitsOf(text, 4);
  if (digits.length <= 2) return digits;

  return `${digits.slice(0, 2)}:${digits.slice(2)}`;
}

/** `DD/MM/AAAA` para `YYYY-MM-DD`; `null` para data incompleta ou inexistente. */
export function toContractDate(text) {
  const match = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(String(text ?? ""));
  if (!match) return null;
  const [, dd, mm, yyyy] = match;
  const day = Number(dd);
  const month = Number(mm);
  const year = Number(yyyy);
  const date = new Date(Date.UTC(year, month - 1, day));
  const exists =
    date.getUTCFullYear() === year && date.getUTCMonth() === month - 1 && date.getUTCDate() === day;

  return exists ? `${yyyy}-${mm}-${dd}` : null;
}

/** `HH:MM` válido de 00:00 a 23:59; `null` para hora incompleta ou inexistente. */
export function toContractTime(text) {
  return /^([01][0-9]|2[0-3]):[0-5][0-9]$/.test(String(text ?? "")) ? text : null;
}

/** Erros dos campos antes do envio; vazio quando o formulário pode ir ao servidor. */
export function validateTaskForm(form) {
  const errors = {};
  if (!form.title.trim()) errors.title = TASK_FORM_ERRORS.TITLE_REQUIRED;
  else if (form.title.trim().length > TASK_TITLE_MAX_LENGTH) {
    errors.title = TASK_FORM_ERRORS.TITLE_INVALID;
  }
  if (form.description.length > TASK_DESCRIPTION_MAX_LENGTH) {
    errors.description = TASK_FORM_ERRORS.DESCRIPTION_INVALID;
  }
  if (form.dueDate && !toContractDate(form.dueDate)) errors.dueDate = TASK_FORM_ERRORS.DATE_INVALID;
  if (form.dueTime && !toContractTime(form.dueTime)) {
    errors.dueTime = TASK_FORM_ERRORS.TIME_INVALID;
  } else if (form.dueTime && !form.dueDate) {
    errors.dueTime = TASK_FORM_ERRORS.TIME_WITHOUT_DATE;
  }

  return errors;
}

/** Corpo de `createTask` (`TaskInput`), sem campos vazios. */
export function buildTaskInput(form) {
  const input = { title: form.title.trim() };
  if (form.description.trim()) input.description = form.description;
  // Sem colega, o `assigneeId` não vai, e o servidor cria o lembrete (FR-004).
  if (form.assignee?.id) input.assigneeId = form.assignee.id;
  const dueDate = toContractDate(form.dueDate);
  if (dueDate) input.dueDate = dueDate;
  const dueTime = toContractTime(form.dueTime);
  if (dueDate && dueTime) input.dueTime = dueTime;
  // Só a referência à mensagem, sem o texto da conversa (D9).
  if (form.source) input.source = form.source;

  return input;
}

/**
 * Corpo de `updateTask` (`TaskUpdateInput`), só com o que mudou; vazio quando nada
 * mudou (SPEC-036, D6). `null` limpa a descrição, o prazo ou a hora; limpar o prazo
 * já limpa a hora.
 *
 * "Eu (lembrete)" manda o `id` de quem criou. A devolvida sem escolha nova não manda
 * `assigneeId`, para não virar lembrete sem querer.
 */
export function buildTaskChanges(task, form) {
  const changes = {};
  const title = form.title.trim();
  if (title !== task.title) changes.title = title;
  const description = form.description.trim() ? form.description : null;
  if (description !== (task.description ?? null)) changes.description = description;
  if (!isUnassigned(form.assignee)) {
    const assigneeId = form.assignee?.id ?? task.createdById;
    if (assigneeId !== task.assigneeId) changes.assigneeId = assigneeId;
  }
  const dueDate = toContractDate(form.dueDate);
  if (dueDate !== (task.dueDate ?? null)) changes.dueDate = dueDate;
  const dueTime = toContractTime(form.dueTime);
  if (dueDate && dueTime !== (task.dueTime ?? null)) changes.dueTime = dueTime;

  return changes;
}

/**
 * Nome do colega que vai ser avisado do novo prazo ao salvar (TAR 36.17), ou `null`.
 * Segue o aviso `tasks.dueDateChanged` do servidor (SPEC-037, D8): quem ganha a tarefa
 * na mesma edição recebe só o da atribuição, e o lembrete não avisa ninguém. Com o prazo
 * apagado ou ainda incompleto, não há prazo novo para anunciar.
 */
export function newDueNoticeNameOf(task, form) {
  if (!form.assignee?.name) return null;
  const dueErrors = validateTaskForm(form);
  if (dueErrors.dueDate || dueErrors.dueTime) return null;
  const changes = buildTaskChanges(task, form);
  if ("assigneeId" in changes) return null;
  const hasNewDue = Boolean(changes.dueDate) || "dueTime" in changes;

  return hasNewDue ? form.assignee.name : null;
}

function pad(value) {
  return String(value).padStart(2, "0");
}

/**
 * Prazo já vencido pelo relógio do aparelho (frame 35.04): só para avisar, sem
 * impedir de salvar. Sem hora, vence no fim do dia, como no servidor (D7).
 */
export function isPastDue(form, now = new Date()) {
  const dueDate = toContractDate(form.dueDate);
  if (!dueDate) return false;
  const today = `${now.getFullYear()}-${pad(now.getMonth() + 1)}-${pad(now.getDate())}`;
  const dueTime = toContractTime(form.dueTime);
  if (!dueTime) return dueDate < today;

  return `${dueDate}T${dueTime}` < `${today}T${pad(now.getHours())}:${pad(now.getMinutes())}`;
}

const VALIDATION_FIELD_ERRORS = Object.freeze({
  title: {
    [TASK_VALIDATION_REASONS.REQUIRED]: TASK_FORM_ERRORS.TITLE_REQUIRED,
    default: TASK_FORM_ERRORS.TITLE_INVALID,
  },
  description: { default: TASK_FORM_ERRORS.DESCRIPTION_INVALID },
  assigneeId: { default: TASK_FORM_ERRORS.ASSIGNEE_NOT_ELIGIBLE },
  dueDate: { default: TASK_FORM_ERRORS.DATE_INVALID },
  dueTime: {
    [TASK_VALIDATION_REASONS.DUE_TIME_WITHOUT_DATE]: TASK_FORM_ERRORS.TIME_WITHOUT_DATE,
    default: TASK_FORM_ERRORS.TIME_INVALID,
  },
});

/** Erro de campo a partir do 400 do servidor; `null` quando o campo não é do formulário. */
export function fieldErrorOf(error) {
  const { field, reason } = error?.details ?? {};
  const byReason = VALIDATION_FIELD_ERRORS[field];
  if (!byReason) return null;

  return { field, error: byReason[reason] ?? byReason.default };
}

/** Classifica a falha de `createTask`. */
export function taskFailureOf(error) {
  if (!(error instanceof ApiRequestError)) return TASK_FAILURE.SERVER;
  if (error.code === "SESSION_ENDED") return TASK_FAILURE.SESSION_ENDED;
  // Sem conexão só quando o pedido não saiu. O tempo esgotado pode ter chegado
  // ao servidor: vira erro com "Tentar novamente", e a mesma chave evita a
  // tarefa em dobro (D8).
  if (error.code === "NETWORK_ERROR") return TASK_FAILURE.OFFLINE;
  if (error.status === 403 && error.code === TASK_ERROR_CODES.FORBIDDEN) return TASK_FAILURE.FORBIDDEN;
  if (error.status === 400 && error.code === TASK_ERROR_CODES.VALIDATION_ERROR) {
    return TASK_FAILURE.VALIDATION;
  }

  return TASK_FAILURE.SERVER;
}
