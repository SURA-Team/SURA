// Vocabulário do contrato `gerenciamento-de-tarefas.openapi.yaml` (SPEC-035),
// compartilhado pela fachada, pela API e pelo mock.

export const TASK_STATUS = Object.freeze({
  TODO: "todo",
  IN_PROGRESS: "inProgress",
  DONE: "done",
});

// Limites do `TaskInput`.
export const TASK_TITLE_MAX_LENGTH = 200;
export const TASK_DESCRIPTION_MAX_LENGTH = 4000;

// Códigos de erro e razões de `details.reason` do contrato.
export const TASK_ERROR_CODES = Object.freeze({
  VALIDATION_ERROR: "VALIDATION_ERROR",
  TASK_NOT_FOUND: "TASK_NOT_FOUND",
  FORBIDDEN: "FORBIDDEN",
  SERVICE_UNAVAILABLE: "SERVICE_UNAVAILABLE",
});

export const TASK_VALIDATION_REASONS = Object.freeze({
  REQUIRED: "required",
  INVALID_FORMAT: "invalid_format",
  DUE_TIME_WITHOUT_DATE: "due_time_without_date",
  ASSIGNEE_NOT_ELIGIBLE: "assignee_not_eligible",
});

/** Página padrão de `listAssigneeOptions` (contrato, `pageSize`). */
export const ASSIGNEE_OPTIONS_PAGE_SIZE = 50;
/** Tamanho do parâmetro `search` de `listAssigneeOptions`. */
export const ASSIGNEE_SEARCH_MIN_LENGTH = 2;
export const ASSIGNEE_SEARCH_MAX_LENGTH = 100;
