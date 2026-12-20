// Vocabulário da edição e da exclusão de mensagens (SPEC-031), pelo Contrato
// OpenAPI de Chat 0.3.0 e pelo Contrato WebSocket do Chat 0.2.0. Fica fora de
// `chat-types.js`, que a SPEC-032 e a SPEC-034 também mudam (plano, "Arquivos
// divididos com a SPEC-032 e a SPEC-034").

/**
 * `MessageKind`. Esta versão do aplicativo conhece `text`, a figurinha
 * (`sticker`, SPEC-030) e os anexos (`image`, `document` e `audio`, SPEC-029);
 * as outras specs do Chat acrescentam valores, e o tipo desconhecido aparece
 * como "mensagem não suportada nesta versão" (plano, T1; DEC-100 q2).
 */
export const MESSAGE_KIND = Object.freeze({
  TEXT: "text",
  STICKER: "sticker",
  IMAGE: "image",
  DOCUMENT: "document",
  AUDIO: "audio",
});

/**
 * `kind` do aviso "Fulano criou a tarefa X" (SPEC-030, T076), gravado só por
 * `publishTaskNotice`. Fica fora de `MESSAGE_KIND` de propósito: a bolha do aviso
 * espera a UX/UI (T079), e até lá a conversa o mostra como `kind` desconhecido.
 */
export const TASK_CREATED_KIND = "taskCreated";

/** `MessageReference.data.state` (SPEC-030, N10): a mensagem de origem de uma tarefa. */
export const MESSAGE_REFERENCE_STATE = Object.freeze({
  AVAILABLE: "available",
  DELETED: "deleted",
  REMOVED: "removed",
});

/** `MessageDeletion.by`: apagada pelo autor ou removida pela moderação (DEC-004 q2 e q4). */
export const MESSAGE_DELETION_BY = Object.freeze({
  AUTHOR: "author",
  MODERATION: "moderation",
});

/** Códigos de erro de `editMessage` e `deleteMessage` (pesquisa, R10). */
export const MESSAGE_CHANGE_ERROR_CODES = Object.freeze({
  // HTTP 404: mensagem inexistente, de outra conversa, anterior à entrada ou,
  // na edição, já excluída (D-031-1).
  MESSAGE_NOT_FOUND: "MESSAGE_NOT_FOUND",
  // HTTP 409: o autor pediu depois de `editableUntil` (DEC-004 q1; CHAT 31.07).
  MESSAGE_WINDOW_EXPIRED: "MESSAGE_WINDOW_EXPIRED",
});

/** Evento do Contrato WebSocket do Chat 0.2.0 desta spec (`EventEnvelope.type`). */
export const MESSAGE_CHANGE_REALTIME_EVENT = Object.freeze({
  MESSAGE_UPDATED: "message.updated",
});
