// Vocabulário do contrato `gerenciamento-de-tarefas.openapi.yaml` (SPEC-035,
// SPEC-036 e SPEC-039), compartilhado pela fachada, pela API e pelo mock.

export const TASK_STATUS = Object.freeze({
  TODO: "todo",
  IN_PROGRESS: "inProgress",
  DONE: "done",
});

/** Blocos de Minhas tarefas (`TaskBox`), que na tela são abas (DEC-052 q1). */
export const TASK_BOXES = Object.freeze({
  REMINDERS: "reminders",
  RECEIVED: "received",
  SENT: "sent",
});

/** Seções de um bloco (`section` de `listMyTasks`). */
export const TASK_SECTIONS = Object.freeze({ OPEN: "open", COMPLETED: "completed" });

/** Grupos do item aberto (`TaskDueGroup`). */
export const TASK_DUE_GROUPS = Object.freeze({
  OVERDUE: "overdue",
  TODAY: "today",
  UPCOMING: "upcoming",
  NO_DUE_DATE: "noDueDate",
});

// Limites do `TaskInput`.
export const TASK_TITLE_MAX_LENGTH = 200;
export const TASK_DESCRIPTION_MAX_LENGTH = 4000;
// Limite do motivo em `TaskReturnInput`.
export const TASK_RETURN_REASON_MAX_LENGTH = 500;

// Códigos de erro e razões de `details.reason` do contrato.
export const TASK_ERROR_CODES = Object.freeze({
  VALIDATION_ERROR: "VALIDATION_ERROR",
  TASK_NOT_FOUND: "TASK_NOT_FOUND",
  FORBIDDEN: "FORBIDDEN",
  SERVICE_UNAVAILABLE: "SERVICE_UNAVAILABLE",
  TASK_ACTION_NOT_ALLOWED: "TASK_ACTION_NOT_ALLOWED",
  PRECONDITION_FAILED: "PRECONDITION_FAILED",
  PRECONDITION_REQUIRED: "PRECONDITION_REQUIRED",
  // SPEC-038: quem tem a permissão e não é gestor de ninguém (ADR-061, item 4).
  TASK_TEAM_NOT_MANAGER: "TASK_TEAM_NOT_MANAGER",
});

export const TASK_VALIDATION_REASONS = Object.freeze({
  REQUIRED: "required",
  INVALID_FORMAT: "invalid_format",
  DUE_TIME_WITHOUT_DATE: "due_time_without_date",
  ASSIGNEE_NOT_ELIGIBLE: "assignee_not_eligible",
  EMPTY_UPDATE: "empty_update",
});

/** Página padrão de `listMyTasks` (contrato, `pageSize`). */
export const MY_TASKS_PAGE_SIZE = 50;
/** Página padrão de `listAssigneeOptions` (contrato, `pageSize`). */
export const ASSIGNEE_OPTIONS_PAGE_SIZE = 50;
/** Tamanho do parâmetro `search` de `listAssigneeOptions`. */
export const ASSIGNEE_SEARCH_MIN_LENGTH = 2;
export const ASSIGNEE_SEARCH_MAX_LENGTH = 100;
/** Página padrão de `listTeamMemberTasks` (SPEC-038), a mesma de `listMyTasks`. */
export const TEAM_MEMBER_TASKS_PAGE_SIZE = MY_TASKS_PAGE_SIZE;

// Busca (SPEC-039).

/** Alcance da busca (`scope`): `team` só para o gestor (SPEC-038). */
export const TASK_SEARCH_SCOPES = Object.freeze({ MINE: "mine", TEAM: "team" });

/** Status do filtro (`TaskSearchStatus`): os três e a devolvida. */
export const TASK_SEARCH_STATUS = Object.freeze({
  TODO: "todo",
  IN_PROGRESS: "inProgress",
  DONE: "done",
  RETURNED: "returned",
});

/** Opções rápidas do prazo (`TaskSearchDue`). */
export const TASK_SEARCH_DUE = Object.freeze({
  OVERDUE: "overdue",
  TODAY: "today",
  NEXT_7_DAYS: "next7Days",
  NO_DUE_DATE: "noDueDate",
});

/** Bloco do resultado (`TaskSearchBox`). */
export const TASK_SEARCH_BOXES = Object.freeze({ ...TASK_BOXES, TEAM: "team" });

/** Tamanho do texto `q` de `searchTasks` e do `search` de `listSearchAssignees`. */
export const TASK_SEARCH_MIN_LENGTH = 2;
export const TASK_SEARCH_MAX_LENGTH = 100;
/** Página de `searchTasks` e de `listSearchAssignees` (contrato, `pageSize`). */
export const TASK_SEARCH_PAGE_SIZE = 50;
