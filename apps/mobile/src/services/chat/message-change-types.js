// Vocabulário da edição e da exclusão de mensagens (SPEC-031), pelo Contrato
// OpenAPI de Chat 0.3.0 e pelo Contrato WebSocket do Chat 0.2.0. Fica fora de
// `chat-types.js`, que a SPEC-032 e a SPEC-034 também mudam (plano, "Arquivos
// divididos com a SPEC-032 e a SPEC-034").

/**
 * `MessageKind`. Esta versão do aplicativo conhece `text` e a figurinha
 * (`sticker`, SPEC-030); as outras specs do Chat acrescentam valores, e o tipo
 * desconhecido aparece como "mensagem não suportada nesta versão" (plano, T1;
 * DEC-100 q2).
 */
export const MESSAGE_KIND = Object.freeze({
  TEXT: "text",
  STICKER: "sticker",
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
