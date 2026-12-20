import { CHAT_MESSAGE_PREVIEW_MAX_LENGTH } from "@/services/chat/chat-types";
import { MESSAGE_DELETION_BY, MESSAGE_KIND } from "@/services/chat/message-change-types";

// Modelo da edição e da exclusão de mensagens na tela (SPEC-031, T020 e T021;
// pesquisa, R1, R6 e R12). Fica fora de `message-model.js`, que a SPEC-032 e a
// SPEC-034 também mudam (plano, "Arquivos divididos com a SPEC-032 e a
// SPEC-034").
//
// O aplicativo não recalcula regra do servidor (constituição, princípio VIII):
// o prazo vem de `editableUntil` (N2; plano, decisão de 2026-12-14), quem
// modera vem de `viewer.canModerateMessages` (N6) e quem escreve, de
// `viewer.canPublish`. O servidor confere tudo de novo.

const KNOWN_KINDS = new Set(Object.values(MESSAGE_KIND));

/** `kind` que esta versão do aplicativo sabe mostrar. Sem `kind`, vale `text`. */
export function isKnownMessageKind(message) {
  return KNOWN_KINDS.has(message?.kind ?? MESSAGE_KIND.TEXT);
}

/** `author` ou `moderation` na mensagem excluída; `null` na que não foi. */
export function deletionByOf(message) {
  return message?.deletion?.by ?? null;
}

/** A mensagem editada e não excluída mostra "(editada)" (DEC-004 q3). */
export function isEditedMessage(message) {
  return Boolean(message?.editedAt) && !message?.deletion;
}

/** Aviso que toma o lugar do conteúdo no balão (CHAT 31.10; DEC-100 q2). */
export const MESSAGE_NOTICE = Object.freeze({
  DELETED_BY_AUTHOR: "deletedByAuthor",
  REMOVED_BY_MODERATION: "removedByModeration",
  UNSUPPORTED: "unsupported",
});

/** O aviso da mensagem, ou `null` quando ela mostra o próprio conteúdo. */
export function messageNoticeOf(message) {
  const by = deletionByOf(message);

  if (by === MESSAGE_DELETION_BY.MODERATION) return MESSAGE_NOTICE.REMOVED_BY_MODERATION;
  if (by) return MESSAGE_NOTICE.DELETED_BY_AUTHOR;
  if (!isKnownMessageKind(message)) return MESSAGE_NOTICE.UNSUPPORTED;

  return null;
}

/**
 * Milissegundos até `editableUntil`, nunca negativo; `0` sem o campo, que o
 * servidor só manda ao autor e só na mensagem não excluída.
 */
export function remainingEditMsOf(message, now = Date.now()) {
  const until = Date.parse(message?.editableUntil ?? "");

  return Number.isNaN(until) ? 0 : Math.max(0, until - now);
}

/**
 * Ações de mudança da mensagem: `{ edit, delete, remove, isOffline }`.
 *
 * - `edit` e `delete`: a própria mensagem, antes de `editableUntil` (CHAT
 *   31.01 e 31.02). Editar exige também `viewer.canPublish` (pesquisa, R4);
 *   excluir, não (N3).
 * - `remove`: a mensagem de outra pessoa, com `viewer.canModerateMessages`
 *   (CHAT 31.03 e 31.04). A própria mensagem segue sempre a regra do autor (N4).
 * - Nenhuma na mensagem excluída nem na de `kind` desconhecido (DEC-100 q2).
 * - Sem conexão, nenhuma pode ser usada (CHAT 31.11): as três ficam falsas, e
 *   `isOffline` diz que é só até a conexão voltar.
 *
 * @param {object} message `Message` do servidor.
 * @param {{ viewerId?: string, viewer?: object, isOffline?: boolean, now?: number }} options
 */
export function messageChangeActionsOf(message, { viewerId, viewer, isOffline = false, now = Date.now() } = {}) {
  const none = { edit: false, delete: false, remove: false, isOffline: Boolean(isOffline) };

  if (!message || message.deletion || !isKnownMessageKind(message)) return none;
  if (isOffline) return none;

  const isOwn = Boolean(viewerId) && message.author?.id === viewerId;
  if (isOwn) {
    const withinWindow = remainingEditMsOf(message, now) > 0;

    // SPEC-030 (T062): a figurinha não tem texto a editar; só se exclui.
    const editable = (message.kind ?? MESSAGE_KIND.TEXT) === MESSAGE_KIND.TEXT;

    return { ...none, edit: editable && withinWindow && viewer?.canPublish === true, delete: withinWindow };
  }

  return { ...none, remove: viewer?.canModerateMessages === true };
}

/**
 * A mensagem que chegou é mais velha que a da tela: a exclusão não se desfaz,
 * e a edição só avança (`editedAt`, pelo relógio do banco). Assim a resposta
 * ou a página lida antes de uma mudança não a desfaz.
 */
function isOlderThan(incoming, current) {
  if (current.deletion) return !incoming.deletion;
  if (incoming.deletion || !current.editedAt) return false;
  if (!incoming.editedAt) return true;

  return Date.parse(incoming.editedAt) < Date.parse(current.editedAt);
}

/**
 * Troca a mensagem de mesmo `id` pela que chegou (`message.updated`). Devolve
 * a mesma lista quando a mensagem não está nela: a que não está na tela vem
 * pela recuperação por `seq` ou pela próxima carga. A versão mais velha que a
 * da tela é ignorada.
 */
export function replaceMessageById(messages, message) {
  const index = messages.findIndex((item) => item.id === message?.id);
  if (index === -1 || isOlderThan(message, messages[index])) return messages;

  const next = [...messages];
  next[index] = message;

  return next;
}

/**
 * Tira a mensagem de `id` da lista: `deleteMessage` respondeu 404
 * `MESSAGE_NOT_FOUND` (pesquisa, R10). Devolve a mesma lista quando ela não
 * está.
 */
export function removeMessageById(messages, messageId) {
  const next = messages.filter((item) => item.id !== messageId);

  return next.length === messages.length ? messages : next;
}

/**
 * Troca as mensagens já mostradas pelas da página mais recente buscada de novo
 * ao reconectar ou voltar ao primeiro plano (pesquisa, R6): edições e
 * exclusões que a conexão não entregou. Não acrescenta mensagens.
 */
export function replaceKnownMessages(messages, items) {
  let next = messages;
  for (const item of items ?? []) next = replaceMessageById(next, item);

  return next;
}

/** `MessagePreview` a partir do `Message` do `message.updated`, como o servidor a monta. */
export function previewFromUpdatedMessage(message) {
  const preview = {
    id: message.id,
    seq: message.seq,
    authorId: message.author?.id,
    authorName: message.author?.name,
    kind: message.kind ?? MESSAGE_KIND.TEXT,
    createdAt: message.createdAt,
  };

  if (message.deletion) preview.deletion = message.deletion;
  else preview.body = Array.from(message.body ?? "").slice(0, CHAT_MESSAGE_PREVIEW_MAX_LENGTH).join("");

  return preview;
}

/**
 * Aplica à lista de conversas as mensagens alteradas (`updatedById`: `Map` do
 * id da mensagem para o `Message`), só onde a alterada ainda é a última
 * mensagem da conversa (`lastMessage.id`).
 */
export function applyUpdatedPreviews(items, updatedById) {
  if (!updatedById || updatedById.size === 0) return items;

  return items.map((item) => {
    const message = updatedById.get(item.lastMessage?.id);
    if (!message || message.conversationId !== item.id) return item;

    return { ...item, lastMessage: previewFromUpdatedMessage(message) };
  });
}
