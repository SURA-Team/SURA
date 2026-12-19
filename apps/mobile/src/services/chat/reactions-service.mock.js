import { ApiRequestError } from "../http/errors";
import { mockLatency } from "../mocks/mock-latency";
import {
  CHAT_CURSOR_LIMIT,
  CHAT_ERROR_CODES,
  CHAT_MAX_PAGE_SIZE,
  REACTION_EMOJI_MAX_CODE_POINTS,
  REACTIONS_REALTIME_EVENT,
} from "./chat-types";
import * as chatMock from "./chat-service.mock";
import { MESSAGE_CHANGE_ERROR_CODES } from "./message-change-types";
import {
  buildMockRealtimeEvent,
  publishMockRealtimeEvent,
} from "./realtime/realtime-client.mock";

// Mock de cliente das reações (SPEC-030, T025; ADR-021), com o comportamento
// mínimo do contrato: uma reação por pessoa por mensagem, a troca, o mesmo
// emoji sem mudança, a retirada, a lista de quem reagiu com o total por emoji,
// o evento `message.reactionsUpdated` e as recusas 400, 404 e 409. Guarda tudo
// em memória.
//
// A conversa e a mensagem vêm das operações públicas do mock do Chat, como no
// mock das mensagens salvas (SPEC-034). Do lado de lá, o mock do Chat só chama
// `withMockReactions` ao montar `listConversationMessages`.
//
// Os testes chamam `resetReactionsMock` junto com `resetChatMock`.

// `messageId` -> Map(`userId` -> `{ emoji, reactedAt, conversationId }`).
let reactions;
let clock;

/** Volta ao estado inicial. Só para os testes automatizados. */
export function resetReactionsMock() {
  reactions = new Map();
  clock = 0;
}

resetReactionsMock();

// Hora estritamente crescente: duas reações seguidas não empatam.
function nowIso() {
  clock = Math.max(clock + 1, Date.now());

  return new Date(clock).toISOString();
}

function viewerIdOf(context) {
  return String(context?.userId ?? "");
}

function error(status, code, message, details) {
  return new ApiRequestError(message, { status, code, details });
}

function validationError(field) {
  return error(400, "VALIDATION_ERROR", "Um ou mais campos são inválidos.", { field });
}

function conversationNotFound() {
  return error(404, CHAT_ERROR_CODES.CONVERSATION_NOT_FOUND, "Conversa não encontrada.");
}

function messageNotFound() {
  return error(404, MESSAGE_CHANGE_ERROR_CODES.MESSAGE_NOT_FOUND, "Mensagem não encontrada.");
}

function actionNotAllowed() {
  return error(
    409,
    CHAT_ERROR_CODES.CONVERSATION_ACTION_NOT_ALLOWED,
    "Esta ação não está disponível nesta conversa.",
  );
}

/**
 * Validação mínima do emoji, repetida só no mock (pesquisa, R1): até 16 pontos
 * de código, sem letra, número sozinho, espaço nem controle. A regra completa
 * fica no servidor.
 */
function readEmoji(emoji) {
  const text = typeof emoji === "string" ? emoji : "";
  const points = Array.from(text);

  if (points.length === 0 || points.length > REACTION_EMOJI_MAX_CODE_POINTS) throw validationError("emoji");
  if (points.some(isTextCharacter)) throw validationError("emoji");
  if (/^[0-9#*]+$/u.test(text)) throw validationError("emoji");

  return text;
}

/** Letra com caixa, espaço ou controle: não é emoji. */
function isTextCharacter(point) {
  const code = point.codePointAt(0);

  return point.toLowerCase() !== point.toUpperCase() || /\s/.test(point) || code < 0x20 || (code >= 0x7f && code < 0xa0);
}

// --- Leitura da conversa e da mensagem --------------------------------------------

/** A mensagem que quem pergunta lê na conversa; excluída ou invisível, 404 (D-030 N12). */
async function findReadableMessage(conversationId, messageId, context) {
  let afterSeq = 0;

  for (;;) {
    const page = await chatMock.listConversationMessages(
      conversationId,
      { afterSeq, limit: CHAT_MAX_PAGE_SIZE },
      context,
    );
    const found = page.items.find((item) => item.id === messageId);
    if (found?.deletion) throw messageNotFound();
    if (found) return found;
    if (!page.hasMore || page.items.length === 0) throw messageNotFound();

    afterSeq = page.items[page.items.length - 1].seq;
  }
}

/**
 * A conversa e a mensagem em que quem pergunta reage (N12): participação
 * vigente, conversa que aceita ação (vale para quem só lê o canal geral) e sem
 * a restrição de perfil restrito.
 */
async function readReactable(conversationId, messageId, context, { forAction }) {
  const conversation = await chatMock.getConversation(conversationId, context);
  if (conversation.viewer?.leftAt) throw conversationNotFound();
  if (forAction && (conversation.readOnly || conversation.viewer?.publishRestriction)) {
    throw actionNotAllowed();
  }
  const id = typeof messageId === "string" ? messageId.trim() : "";
  if (!id) throw messageNotFound();
  const message = await findReadableMessage(conversation.id, id, context);

  return { conversation, message };
}

// --- Contagem --------------------------------------------------------------------

/** `[{ emoji, count, firstReactedAt }]`, da maior contagem para a menor, depois pela primeira reação. */
function countsOf(messageId) {
  const byEmoji = new Map();

  for (const reaction of (reactions.get(messageId) ?? new Map()).values()) {
    const current = byEmoji.get(reaction.emoji);
    if (!current) {
      byEmoji.set(reaction.emoji, { emoji: reaction.emoji, count: 1, firstReactedAt: reaction.reactedAt });
    } else {
      current.count += 1;
      if (reaction.reactedAt < current.firstReactedAt) current.firstReactedAt = reaction.reactedAt;
    }
  }

  return [...byEmoji.values()].sort(
    (a, b) =>
      b.count - a.count ||
      a.firstReactedAt.localeCompare(b.firstReactedAt) ||
      a.emoji.localeCompare(b.emoji),
  );
}

/** `MessageReactionSummary[]` de quem pergunta. */
function summaryOf(messageId, viewerId) {
  const mine = reactions.get(messageId)?.get(viewerId)?.emoji ?? null;

  return countsOf(messageId).map(({ emoji, count }) => ({ emoji, count, reactedByMe: emoji === mine }));
}

/**
 * A mensagem com `reactions` de quem pergunta, como `listConversationMessages`
 * a devolve; sem reação, sem o campo. Usada pelo mock do Serviço de Chat.
 */
export function withMockReactions(message, viewerId) {
  if (message.deletion || !reactions.get(message.id)?.size) return message;

  return { ...message, reactions: summaryOf(message.id, viewerId) };
}

/** Entrega `message.reactionsUpdated` a quem participa hoje da conversa (pesquisa, R2). */
async function publishReactions(conversationId, messageId, actorUserId, emoji, context) {
  const page = await chatMock.listConversationParticipants(
    conversationId,
    { page: 1, pageSize: CHAT_MAX_PAGE_SIZE },
    context,
  );

  publishMockRealtimeEvent(
    page.items.map((item) => item.profile.id),
    buildMockRealtimeEvent(REACTIONS_REALTIME_EVENT.REACTIONS_UPDATED, {
      conversationId,
      messageId,
      reactions: countsOf(messageId).map(({ emoji: item, count }) => ({ emoji: item, count })),
      actor: { userId: actorUserId, emoji },
    }),
  );
}

// --- Operações -------------------------------------------------------------------

/** `setMessageReaction`: grava ou troca; o mesmo emoji de novo não muda nada nem gera evento. */
export async function setMessageReaction(conversationId, messageId, emoji, context = {}) {
  await mockLatency();
  const chosen = readEmoji(emoji);
  const { conversation, message } = await readReactable(conversationId, messageId, context, {
    forAction: true,
  });
  const viewerId = viewerIdOf(context);
  const byUser = reactions.get(message.id) ?? new Map();

  if (byUser.get(viewerId)?.emoji !== chosen) {
    byUser.set(viewerId, { emoji: chosen, reactedAt: nowIso(), conversationId: conversation.id });
    reactions.set(message.id, byUser);
    await publishReactions(conversation.id, message.id, viewerId, chosen, context);
  }

  const { reactions: _old, ...rest } = message;

  return withMockReactions(rest, viewerId);
}

/** `removeMessageReaction`: sem retorno; sem reação, nada muda e não há evento. */
export async function removeMessageReaction(conversationId, messageId, context = {}) {
  await mockLatency();
  const { conversation, message } = await readReactable(conversationId, messageId, context, {
    forAction: true,
  });
  const viewerId = viewerIdOf(context);
  const byUser = reactions.get(message.id);

  if (byUser?.delete(viewerId)) {
    await publishReactions(conversation.id, message.id, viewerId, null, context);
  }

  return null;
}

/** `listMessageReactions`: da reação mais recente para a mais antiga, por cursor. */
export async function listMessageReactions(
  conversationId,
  messageId,
  { emoji, cursor, limit } = {},
  context = {},
) {
  await mockLatency();
  const { message } = await readReactable(conversationId, messageId, context, { forAction: false });
  const size = limit === undefined ? CHAT_CURSOR_LIMIT : Number(limit);
  if (!Number.isInteger(size) || size < 1 || size > CHAT_MAX_PAGE_SIZE) throw validationError("limit");
  const offset = cursor ? Number.parseInt(String(cursor), 10) : 0;
  if (!Number.isInteger(offset) || offset < 0) throw validationError("cursor");

  const all = [...(reactions.get(message.id) ?? new Map()).entries()]
    .filter(([, reaction]) => !emoji || reaction.emoji === emoji)
    .sort(([idA, a], [idB, b]) => b.reactedAt.localeCompare(a.reactedAt) || idB.localeCompare(idA));
  const page = all.slice(offset, offset + size);

  return {
    summary: summaryOf(message.id, viewerIdOf(context)),
    items: page.map(([userId, reaction]) => ({
      emoji: reaction.emoji,
      user: chatMock.mockChatProfileOf(userId),
      reactedAt: reaction.reactedAt,
    })),
    nextCursor: offset + size < all.length ? String(offset + size) : null,
  };
}
