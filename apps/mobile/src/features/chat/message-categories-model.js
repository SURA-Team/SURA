import { CHAT_ERROR_CODES, SAVED_MESSAGES_ERROR_CODES } from "@/services/chat/chat-types";
import { viewerMarksOf } from "./saved-messages-model";

// Regras de apresentação das categorias pessoais (SPEC-034, história 3, T062),
// sem tela e sem texto. O servidor confere tudo de novo (constituição,
// princípio VIII): o limite de 20 vem em `maxCategories`, o nome repetido e a
// 21ª categoria vêm como recusa 409. Aqui ficam só a validação do formulário
// pelo contrato (`MessageCategoryInput`), a leitura das recusas e as trocas
// puras na lista de categorias e no `viewerMarks` da mensagem. Os textos ficam
// com as telas (T063 a T066), tirados dos frames na conferência com o Figma.

// --- Nome da categoria ------------------------------------------------------------

/**
 * Tamanho máximo do nome, em pontos de código Unicode, depois de tirar os
 * espaços das pontas (contrato `chat.openapi.yaml`, `MessageCategoryInput`).
 */
export const CATEGORY_NAME_MAX_LENGTH = 40;

/** Por que o nome digitado não pode ser enviado. */
export const CATEGORY_NAME_PROBLEM = Object.freeze({
  /** Vazio ou só espaços. */
  EMPTY: "empty",
  /** Mais de 40 caracteres. */
  TOO_LONG: "tooLong",
  /** Tem caractere de controle (como quebra de linha ou tabulação). */
  CONTROL_CHARACTER: "controlCharacter",
});

function isControlCharacter(char) {
  const code = char.codePointAt(0);

  return code <= 0x1f || (code >= 0x7f && code <= 0x9f);
}

// Espaços das pontas: brancos que não são caractere de controle (a tabulação e a
// quebra de linha ficam, para serem recusadas, como no servidor).
const EDGE_SPACES = /^(?:(?![\u0000-\u001F\u007F-\u009F])\s)+|(?:(?![\u0000-\u001F\u007F-\u009F])\s)+$/g;

function stripSpaces(name) {
  return name.replace(EDGE_SPACES, "");
}

/** Quantos caracteres o nome terá ao ser enviado: pontos de código, sem os espaços das pontas. */
export function categoryNameLength(name) {
  return typeof name === "string" ? Array.from(stripSpaces(name)).length : 0;
}

/**
 * Confere o nome digitado pelo contrato: `{ name, problem }`, com `name` sem os
 * espaços das pontas, como será enviado, e `problem` em `CATEGORY_NAME_PROBLEM`
 * ou `null`. O nome repetido só o servidor sabe (409
 * `MESSAGE_CATEGORY_NAME_TAKEN`).
 */
export function validateCategoryName(name) {
  // Só os espaços das pontas saem: a tabulação ou a quebra de linha numa ponta
  // é caractere de controle e é recusada, como no servidor.
  const trimmed = typeof name === "string" ? stripSpaces(name) : "";
  const length = Array.from(trimmed).length;

  let problem = null;
  if (typeof name !== "string" || name.trim() === "") problem = CATEGORY_NAME_PROBLEM.EMPTY;
  else if (length > CATEGORY_NAME_MAX_LENGTH) problem = CATEGORY_NAME_PROBLEM.TOO_LONG;
  else if (Array.from(trimmed).some(isControlCharacter)) {
    problem = CATEGORY_NAME_PROBLEM.CONTROL_CHARACTER;
  }

  return { name: trimmed, problem };
}

// --- Recusas ----------------------------------------------------------------------

/**
 * Por que uma operação de categoria não foi feita. As de servidor vêm do código
 * de erro (N11, D-034-3 e D-034-4); `OFFLINE` e `BUSY` são do aparelho.
 */
export const CATEGORY_REFUSAL = Object.freeze({
  /** Nome inválido pelo contrato; o `problem` diz qual (`CATEGORY_NAME_PROBLEM`). */
  INVALID_NAME: "invalidName",
  /** 409 `MESSAGE_CATEGORY_NAME_TAKEN` (CHAT 34.13, cenário 3.5). */
  NAME_TAKEN: "nameTaken",
  /** 409 `MESSAGE_CATEGORY_LIMIT_REACHED`: a 21ª categoria (cenário 3.6). */
  LIMIT_REACHED: "limitReached",
  /** 404 `MESSAGE_CATEGORY_NOT_FOUND`: a categoria não existe mais. */
  CATEGORY_NOT_FOUND: "categoryNotFound",
  /** 404 `CONVERSATION_NOT_FOUND`: quem saiu não categoriza (D-034-3). */
  CONVERSATION_NOT_FOUND: "conversationNotFound",
  /** 404 `MESSAGE_NOT_FOUND`: mensagem excluída ou inexistente (D-034-4). */
  MESSAGE_NOT_FOUND: "messageNotFound",
  /** Sem conexão: nada foi enviado, sem fila (CHAT 34.18, DEC-017 q4). */
  OFFLINE: "offline",
  /** A mesma operação ainda está em curso: o segundo toque é ignorado. */
  BUSY: "busy",
});

const REFUSAL_BY_CODE = Object.freeze({
  [SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_NAME_TAKEN]: CATEGORY_REFUSAL.NAME_TAKEN,
  [SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_LIMIT_REACHED]: CATEGORY_REFUSAL.LIMIT_REACHED,
  [SAVED_MESSAGES_ERROR_CODES.MESSAGE_CATEGORY_NOT_FOUND]: CATEGORY_REFUSAL.CATEGORY_NOT_FOUND,
  [CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND]: CATEGORY_REFUSAL.CONVERSATION_NOT_FOUND,
  [SAVED_MESSAGES_ERROR_CODES.MESSAGE_NOT_FOUND]: CATEGORY_REFUSAL.MESSAGE_NOT_FOUND,
});

/** A recusa conhecida (`CATEGORY_REFUSAL`) que o erro do serviço traz, ou `null`. */
export function categoryRefusalOf(error) {
  return REFUSAL_BY_CODE[error?.code] ?? null;
}

// --- Lista de categorias ------------------------------------------------------------

/** A lista com a categoria nova ao fim (da mais antiga para a mais nova, N10), sem repetir o `id`. */
export function withCategoryAdded(items, category) {
  const list = items ?? [];
  if (!category || list.some((item) => item.id === category.id)) return list;

  return [...list, category];
}

/** A lista com a categoria trocada pelo `id`, no mesmo lugar. Sem ela, a mesma lista. */
export function withCategoryReplaced(items, category) {
  const list = items ?? [];
  if (!category || !list.some((item) => item.id === category.id)) return list;

  return list.map((item) => (item.id === category.id ? category : item));
}

/** A lista sem a categoria. Sem ela, a mesma lista. */
export function withoutCategory(items, categoryId) {
  const list = items ?? [];
  if (!list.some((item) => item.id === categoryId)) return list;

  return list.filter((item) => item.id !== categoryId);
}

/**
 * Ajusta o `messagesCount` de cada categoria depois de trocar as categorias de
 * uma mensagem: +1 nas que entraram, -1 nas que saíram, nunca abaixo de zero.
 */
export function withMessagesCountAdjusted(items, previousIds, nextIds) {
  const before = new Set(previousIds ?? []);
  const after = new Set(nextIds ?? []);
  const list = items ?? [];
  let changed = false;

  const adjusted = list.map((item) => {
    const delta = Number(after.has(item.id)) - Number(before.has(item.id));
    if (delta === 0) return item;

    changed = true;
    return { ...item, messagesCount: Math.max(0, (item.messagesCount ?? 0) + delta) };
  });

  return changed ? adjusted : list;
}

// --- Categorias de uma mensagem (CHAT 34.15) ------------------------------------------

/** Os `id` das categorias em que a mensagem está, pelo `viewerMarks`. */
export function categoryIdsOf(message) {
  return viewerMarksOf(message).categories.map((category) => category.id);
}

/** A seleção com a categoria marcada ou desmarcada, mantendo a ordem dos que ficam. */
export function toggleCategoryId(selectedIds, categoryId) {
  const list = selectedIds ?? [];

  return list.includes(categoryId)
    ? list.filter((id) => id !== categoryId)
    : [...list, categoryId];
}

/** Se a seleção mudou em relação às categorias atuais, sem contar a ordem. */
export function hasCategorySelectionChanged(currentIds, selectedIds) {
  const current = new Set(currentIds ?? []);
  const selected = new Set(selectedIds ?? []);
  if (current.size !== selected.size) return true;

  return [...selected].some((id) => !current.has(id));
}

/**
 * As `MessageCategoryRef` (`{ id, name }`) das categorias escolhidas, na ordem
 * da lista (da mais antiga para a mais nova, como o servidor manda em
 * `viewerMarks`). `id` fora da lista fica de fora.
 */
export function categoryRefsFor(items, selectedIds) {
  const selected = new Set(selectedIds ?? []);

  return (items ?? [])
    .filter((item) => selected.has(item.id))
    .map((item) => ({ id: item.id, name: item.name }));
}

/** A mensagem com as categorias trocadas e a favorita mantida. */
export function withCategories(message, categories) {
  if (!message) return message;

  return {
    ...message,
    viewerMarks: { ...viewerMarksOf(message), categories: [...(categories ?? [])] },
  };
}

/**
 * A mensagem com o nome novo da categoria no `viewerMarks` (cenário 3.3). Sem a
 * categoria, a mesma mensagem.
 */
export function withCategoryRenamed(message, category) {
  const marks = viewerMarksOf(message);
  if (!category || !marks.categories.some((item) => item.id === category.id)) return message;

  return withCategories(
    message,
    marks.categories.map((item) =>
      item.id === category.id ? { id: category.id, name: category.name } : item,
    ),
  );
}

/** A mensagem sem a categoria no `viewerMarks` (cenário 3.4). Sem ela, a mesma mensagem. */
export function withoutCategoryMark(message, categoryId) {
  const marks = viewerMarksOf(message);
  if (!marks.categories.some((item) => item.id === categoryId)) return message;

  return withCategories(
    message,
    marks.categories.filter((item) => item.id !== categoryId),
  );
}
